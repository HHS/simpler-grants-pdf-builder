"""Human-only review, technical finding decisions and local design acceptance."""

from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from bs4 import BeautifulSoup
from constance.test import override_config
from django.db import OperationalError
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from nofos import design_pilot_review as review
from nofos import design_pilot_tools as tools
from nofos.design_candidate import DesignRequestError
from nofos.models import (
    DesignPilotAcceptance,
    DesignPilotCandidate,
    DesignPilotReviewDecision,
    Nofo,
)
from nofos.tests_nofos import test_design_pilot_host as fixtures


class CandidateReviewTests(TestCase):
    setUp = fixtures.ConnectedDesignPilotTests.setUp
    upload = fixtures.ConnectedDesignPilotTests.upload
    candidate = fixtures.ConnectedDesignPilotTests.candidate
    command = fixtures.ConnectedDesignPilotTests.command

    def warning(self):
        run = self.candidate()
        run.warnings = ["Review synthetic conversion detail."]
        DesignPilotCandidate.objects.filter(pk=run.pk).update(warnings=run.warnings)
        return run

    def acknowledgment(self, run, finding_id="import-warning-0"):
        report = review.report(run)
        item = next(f for f in report["findings"] if f["id"] == finding_id)
        return dict(
            expected_revision=report["revision"],
            evidence_revision=report["evidence_revision"],
            finding_id=item["id"],
            finding_digest=item["digest"],
            reason="Compared this synthetic detail with the source.",
        )

    @override_config(WORD_IMPORT_STRICT_MODE=False)
    def test_real_docx_warning_can_be_reviewed_and_acknowledged(self):
        # An unmapped paragraph style produces a real Mammoth warning. Do not
        # mock conversion or inject warnings into the candidate database.
        stream = BytesIO()
        with ZipFile(BytesIO(self.source)) as source, ZipFile(stream, "w") as output:
            for item in source.infolist():
                data = source.read(item.filename)
                if item.filename == "word/styles.xml":
                    data = data.replace(
                        b"</w:styles>",
                        b'<w:style w:type="paragraph" w:styleId="SyntheticReviewWarning"><w:name w:val="Synthetic review warning"/></w:style></w:styles>',
                    )
                elif item.filename == "word/document.xml":
                    data = data.replace(
                        b"<w:p><w:r><w:t>Synthetic program information.",
                        b'<w:p><w:pPr><w:pStyle w:val="SyntheticReviewWarning"/></w:pPr><w:r><w:t>Synthetic program information.',
                    )
                output.writestr(item, data)
        self.source = stream.getvalue()
        response = self.client.post(
            reverse("design_pilot:index"),
            {"synthetic": "yes", "source": self.upload()},
        )
        self.assertEqual(response.status_code, 302)
        run = DesignPilotCandidate.objects.get()
        self.assertEqual(bytes(run.source_bytes), self.source)
        self.assertIn("Synthetic program information.", run.conversion_html)
        warning = (
            "Unrecognised paragraph style: Synthetic review warning "
            "(Style ID: SyntheticReviewWarning)"
        )
        self.assertIn(warning, run.warnings)
        key, _ = tools.issue_access(self.user, run.pk)
        response = Client().get(
            reverse("design_pilot:tool_read", args=[run.pk]),
            HTTP_AUTHORIZATION=f"Bearer {key}",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["warnings"], run.warnings)
        before = review.report(run)
        self.assertGreater(before["open_warnings"], 0)
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertContains(response, warning)
        self.assertContains(response, "Acknowledge warning")
        payload = self.acknowledgment(run)
        self.assertEqual(
            self.client.post(
                reverse("design_pilot:acknowledge", args=[run.pk]), payload
            ).status_code,
            302,
        )
        decision = DesignPilotReviewDecision.objects.get()
        self.assertEqual(decision.actor, self.user)
        self.assertEqual(decision.reason, payload["reason"])
        self.assertIsNotNone(decision.created)
        after = review.report(run)
        self.assertEqual(after["open_warnings"], before["open_warnings"] - 1)
        self.assertEqual(after["blockers"], before["blockers"])

    def test_stale_form_preserves_reason_and_requires_explicit_fresh_submission(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        payload["reason"] = 'Compared <source> & confirmed "synthetic detail".'
        updated = fixtures.host.update_candidate(self.user, run.pk, self.command(run))
        response = self.client.post(
            reverse("design_pilot:acknowledge", args=[run.pk]), payload
        )
        self.assertEqual(response.status_code, 409)
        self.assertFalse(DesignPilotReviewDecision.objects.exists())
        soup = BeautifulSoup(response.content, "html.parser")
        form = soup.find("textarea", id="ack-import-warning-0").find_parent("form")
        self.assertEqual(form.textarea.text, payload["reason"])
        self.assertNotContains(response, payload["reason"], status_code=409)
        fresh = {
            node["name"]: node.get("value", "") for node in form.select("input[name]")
        }
        fresh["reason"] = form.textarea.text
        self.assertEqual(fresh["expected_revision"], review.report(updated)["revision"])
        self.assertNotEqual(fresh["expected_revision"], payload["expected_revision"])
        self.assertEqual(self.client.post(form["action"], fresh).status_code, 302)
        self.assertEqual(
            DesignPilotReviewDecision.objects.get().reason, payload["reason"]
        )

    def test_changed_warning_preserves_draft_separately_without_reusing_it(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        DesignPilotCandidate.objects.filter(pk=run.pk).update(
            warnings=["Different warning"]
        )
        response = self.client.post(
            reverse("design_pilot:acknowledge", args=[run.pk]), payload
        )
        self.assertEqual(response.status_code, 409)
        self.assertFalse(DesignPilotReviewDecision.objects.exists())
        soup = BeautifulSoup(response.content, "html.parser")
        self.assertEqual(
            soup.find(id="unsaved-acknowledgment-reason").text, payload["reason"]
        )
        self.assertEqual(soup.find(id="ack-import-warning-0").text, "")

    def test_render_or_database_failure_retains_escaped_reason_for_copying(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        payload["reason"] = "<script>Draft explanation, not executable code.</script>"
        for failure in (
            DesignRequestError("Synthetic render failure"),
            OperationalError("busy"),
        ):
            with self.subTest(failure=type(failure).__name__), patch.object(
                fixtures.host, "review_artifact", side_effect=failure
            ):
                response = self.client.post(
                    reverse("design_pilot:acknowledge", args=[run.pk]), payload
                )
            self.assertEqual(response.status_code, 409)
            self.assertFalse(DesignPilotReviewDecision.objects.exists())
            soup = BeautifulSoup(response.content, "html.parser")
            self.assertEqual(
                soup.find(id="unsaved-acknowledgment-reason").text, payload["reason"]
            )
            self.assertNotContains(response, payload["reason"], status_code=409)

    def test_no_diagnostic_findings_does_not_claim_acceptance_ready(self):
        run = self.candidate()
        with patch.object(review, "find_broken_links", return_value=[]), patch.object(
            review, "find_endnote_issues", return_value=[]
        ), patch.object(
            review, "find_incorrectly_nested_heading_levels", return_value=[]
        ), patch.object(
            review, "find_same_or_higher_heading_levels_consecutive", return_value=[]
        ):
            report = review.report(run)
        by_id = {f["id"]: f for f in report["findings"]}
        self.assertEqual(by_id["baseline"]["status"], "pass")
        self.assertEqual(by_id["links"]["status"], "pass")
        self.assertEqual(by_id["source-import"]["status"], "not_assessed")
        self.assertEqual(by_id["assets-links"]["severity"], "blocking")
        self.assertEqual(by_id["pdf"]["severity"], "info")
        self.assertEqual(by_id["pdf"]["status"], "unsupported")
        self.assertFalse(report["acceptance_available"])
        self.assertGreaterEqual(report["blockers"], 2)
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertContains(response, "Ready for review")
        self.assertContains(response, "not a production NOFO")
        self.assertContains(response, "Design acceptance is not available")
        self.assertContains(response, "PDF unavailable")
        self.assertContains(response, "No presentation changes have been saved")

    def test_acknowledgment_records_human_time_reason_and_retry_is_immutable(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        url = reverse("design_pilot:acknowledge", args=[run.pk])
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        decision = DesignPilotReviewDecision.objects.get()
        self.assertEqual(decision.actor, self.user)
        self.assertEqual(decision.reason, payload["reason"])
        self.assertIsNotNone(decision.created)
        payload["reason"] = "A retry must not rewrite history."
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        decision.refresh_from_db()
        self.assertNotEqual(decision.reason, payload["reason"])
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertContains(response, "Acknowledged by owner@example.com")
        self.assertContains(response, decision.reason)
        self.assertEqual(review.report(run)["open_warnings"], 0)
        self.assertGreaterEqual(review.report(run)["blockers"], 2)

    def test_acknowledgment_never_clears_blocker_or_capability_limit(self):
        run = self.warning()
        for key in ("source-import", "assets-links", "baseline", "pdf"):
            with self.assertRaises(DesignRequestError):
                review.acknowledge(self.user, run.pk, self.acknowledgment(run, key))
        self.assertFalse(DesignPilotReviewDecision.objects.exists())

    def acceptance(self, run):
        report = review.report(run)
        return {
            "expected_revision": report["revision"],
            "evidence_revision": report["evidence_revision"],
            "confirm": "accept",
        }

    def acceptance_candidate(self):
        source = (
            Path(__file__).resolve().parents[1] / "fixtures/design_pilot/tables.docx"
        ).read_bytes()
        # The committed stress fixture has consecutive headings flagged by the
        # existing pilot policy. Use a clean Word variant, not a mocked pass.
        stream = BytesIO()
        with ZipFile(BytesIO(source)) as original, ZipFile(stream, "w") as output:
            for item in original.infolist():
                data = original.read(item.filename)
                if item.filename == "word/document.xml":
                    heading = (
                        b'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>'
                        b"<w:r><w:t>Application checklist</w:t></w:r></w:p>"
                    )
                    self.assertIn(heading, data)
                    data = data.replace(
                        heading,
                        b"<w:p><w:r><w:t>Application checklist</w:t></w:r></w:p>",
                    )
                output.writestr(item, data)
        self.source = stream.getvalue()
        return self.candidate()

    def verify_comparisons(self, run):
        for key in ("source-import", "assets-links"):
            payload = self.acknowledgment(run, key)
            payload["reason"] = (
                "Compared the known source contents with this local candidate."
            )
            url = reverse("design_pilot:verify_finding", args=[run.pk])
            self.assertEqual(self.client.post(url, payload).status_code, 302)

    def test_accepts_ready_synthetic_candidate_without_opening_html_or_pdf(self):
        run = self.acceptance_candidate()
        url = reverse("design_pilot:accept", args=[run.pk])
        self.assertEqual(self.client.post(url, self.acceptance(run)).status_code, 409)
        self.verify_comparisons(run)
        current = review.report(run)
        self.assertTrue(
            current["acceptance_available"],
            [
                (f["id"], f["evidence"])
                for f in current["findings"]
                if f["severity"] == "blocking" and not f["decision"]
            ],
        )
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertContains(response, "Ready for acceptance")
        self.assertContains(response, "Accept design as complete")
        self.assertContains(response, "PDF unavailable")
        payload = self.acceptance(run)
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        receipt = DesignPilotAcceptance.objects.get()
        self.assertEqual(receipt.actor, self.user)
        self.assertEqual(receipt.revision, payload["expected_revision"])
        self.assertEqual(receipt.evidence_revision, payload["evidence_revision"])
        self.assertIsNotNone(receipt.created)
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        self.assertEqual(DesignPilotAcceptance.objects.count(), 1)
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertContains(response, "Accepted by owner@example.com")
        self.assertNotContains(response, "p.m.. This records")
        self.assertNotContains(response, "Accept design as complete")
        self.assertEqual(Nofo.objects.count(), 1)

    def test_edit_invalidates_acceptance_and_technical_evidence(self):
        run = self.acceptance_candidate()
        self.verify_comparisons(run)
        payload = self.acceptance(run)
        review.accept(self.user, run.pk, payload)
        updated = fixtures.host.update_candidate(self.user, run.pk, self.command(run))
        current = review.report(updated)
        self.assertIsNone(current["acceptance"])
        self.assertTrue(current["prior_acceptance"])
        self.assertFalse(current["acceptance_available"])
        self.assertEqual(DesignPilotAcceptance.objects.count(), 1)
        url = reverse("design_pilot:accept", args=[run.pk])
        response = self.client.post(url, payload)
        self.assertContains(
            response, "candidate or its checks changed", status_code=409
        )

    def test_only_the_two_manual_comparisons_can_be_recorded(self):
        run = self.warning()
        payload = self.acknowledgment(run, "import-warning-0")
        with self.assertRaises(DesignRequestError):
            review.verify_finding(self.user, run.pk, payload)
        self.verify_comparisons(run)
        self.assertEqual(review.report(run)["open_warnings"], 1)
        self.assertFalse(review.report(run)["acceptance_available"])
        with self.assertRaises(DesignRequestError):
            review.accept(self.user, run.pk, self.acceptance(run))
        with patch.object(review, "find_broken_links", side_effect=ValueError):
            bad = self.acknowledgment(run, "links")
            with self.assertRaises(DesignRequestError):
                review.verify_finding(self.user, run.pk, bad)
            self.assertGreater(review.report(run)["blockers"], 0)

    def test_changed_findings_hide_prior_acceptance_even_with_same_render_revision(
        self,
    ):
        run = self.acceptance_candidate()
        self.verify_comparisons(run)
        payload = self.acceptance(run)
        review.accept(self.user, run.pk, payload)
        DesignPilotCandidate.objects.filter(pk=run.pk).update(
            warnings=["A new source warning needs human review."]
        )
        run.refresh_from_db()
        current = review.report(run)
        self.assertEqual(current["revision"], payload["expected_revision"])
        self.assertNotEqual(current["evidence_revision"], payload["evidence_revision"])
        self.assertIsNone(current["acceptance"])
        self.assertTrue(current["prior_acceptance"])
        with self.assertRaises(DesignRequestError):
            review.accept(self.user, run.pk, payload)

    def test_acceptance_owner_csrf_post_and_profile_gates(self):
        run = self.acceptance_candidate()
        self.verify_comparisons(run)
        payload = self.acceptance(run)
        url = reverse("design_pilot:accept", args=[run.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(url, payload).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, payload).status_code, 404)
        self.client.force_login(self.user)
        with override_settings(DESIGN_PILOT_ENABLED=False):
            self.assertEqual(self.client.post(url, payload).status_code, 404)
        with self.assertRaises(DesignRequestError):
            review.accept(self.user, run.pk, {**payload, "actor": self.other.pk})
        self.assertFalse(DesignPilotAcceptance.objects.exists())

    def test_stale_design_or_render_inputs_invalidate_warning_form(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        review.acknowledge(self.user, run.pk, payload)
        updated = fixtures.host.update_candidate(self.user, run.pk, self.command(run))
        self.assertEqual(review.report(updated)["open_warnings"], 1)
        with self.assertRaises(DesignRequestError):
            review.acknowledge(self.user, run.pk, payload)
        fresh = self.acknowledgment(updated)
        with patch.object(
            fixtures.host, "_render_inputs", return_value="changed-assets"
        ):
            with self.assertRaises(DesignRequestError):
                review.acknowledge(self.user, run.pk, fresh)
        self.assertEqual(DesignPilotReviewDecision.objects.count(), 1)

    def test_changed_warning_evidence_stales_even_with_same_html(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        DesignPilotCandidate.objects.filter(pk=run.pk).update(
            warnings=["Different warning"]
        )
        with self.assertRaises(DesignRequestError):
            review.acknowledge(self.user, run.pk, payload)
        self.assertFalse(DesignPilotReviewDecision.objects.exists())

    def test_existing_diagnostic_target_and_failure_are_not_silenced(self):
        run = self.candidate()
        subsection = run.nofo.sections.first().subsections.first()
        issue = {"subsection": subsection, "error": "Synthetic skipped heading"}
        with patch.object(
            review, "find_incorrectly_nested_heading_levels", return_value=[issue]
        ):
            report = review.report(run)
        finding = next(f for f in report["findings"] if f["evidence"] == issue["error"])
        self.assertEqual(finding["section_id"], str(subsection.section_id))
        self.assertEqual(finding["severity"], "blocking")
        with patch.object(
            review, "find_broken_links", side_effect=KeyError("unsupported")
        ):
            report = review.report(run)
        self.assertEqual(
            next(f for f in report["findings"] if f["id"] == "links")["status"],
            "not_assessed",
        )

    def test_html_failure_and_outside_content_changes_fail_closed(self):
        run = self.warning()
        url = reverse("design_pilot:review", args=[run.pk])
        with patch.object(
            fixtures.host,
            "_safe_document",
            side_effect=DesignRequestError("Synthetic render failure"),
        ):
            response = self.client.get(url)
        self.assertContains(response, "Synthetic render failure", status_code=409)
        payload = self.acknowledgment(run)
        run.nofo.title = "Outside content change"
        run.nofo.save(update_fields=["title"])
        self.assertEqual(self.client.get(url).status_code, 409)
        with self.assertRaises(DesignRequestError):
            review.acknowledge(self.user, run.pk, payload)

    def test_owner_group_csrf_post_and_profile_gates(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        url = reverse("design_pilot:acknowledge", args=[run.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(url, payload).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, payload).status_code, 404)
        self.client.force_login(self.user)
        self.user.group = "hrsa"
        self.user.save(update_fields=["group"])
        self.assertEqual(self.client.post(url, payload).status_code, 404)
        with override_settings(DESIGN_PILOT_ENABLED=False):
            self.assertEqual(self.client.post(url, payload).status_code, 404)
        self.assertFalse(DesignPilotReviewDecision.objects.exists())

    def test_invalid_or_forged_fields_and_escaped_untrusted_text(self):
        run = self.warning()
        payload = self.acknowledgment(run)
        for change in (
            {"actor": str(self.other.pk)},
            {"reason": ""},
            {"reason": "x" * 501},
            {"finding_digest": "forged"},
            {"finding_id": "unknown"},
            {"reason": 12},
        ):
            with self.assertRaises(DesignRequestError):
                review.acknowledge(self.user, run.pk, {**payload, **change})
        payload["reason"] = "<script>synthetic-not-code</script>"
        review.acknowledge(self.user, run.pk, payload)
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertNotContains(response, payload["reason"])
        self.assertContains(response, "&lt;script&gt;synthetic-not-code&lt;/script&gt;")

    def test_repeated_fields_bounded_body_and_no_pdf_or_network(self):
        run = self.warning()
        url = reverse("design_pilot:acknowledge", args=[run.pk])
        self.assertEqual(
            self.client.post(url, {"reason": ["one", "two"]}).status_code, 400
        )
        self.assertEqual(self.client.post(url, {"reason": "x" * 4097}).status_code, 400)
        with patch(
            "socket.create_connection", side_effect=AssertionError("No network")
        ), patch(
            "nofos.pdf_service.docraptor.DocApi.create_doc",
            side_effect=AssertionError("No PDF"),
        ):
            response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(DesignPilotReviewDecision.objects.exists())

    def test_candidate_token_alone_cannot_make_a_human_decision(self):
        run = self.warning()
        from nofos import design_pilot_tools

        token, _ = design_pilot_tools.issue_access(self.user, run.pk)
        client = Client()
        response = client.post(
            reverse("design_pilot:acknowledge", args=[run.pk]),
            self.acknowledgment(run),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(
            response.status_code, 302
        )  # No session: sign-in, not token authority.
        self.assertFalse(DesignPilotReviewDecision.objects.exists())
