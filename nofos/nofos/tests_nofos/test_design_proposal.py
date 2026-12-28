"""Rehearse complete synthetic FY27 design via the candidate tools."""

import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bs4 import BeautifulSoup
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from users.models import BloomUser

from nofos import design_pilot_host as host
from nofos import design_pilot_tools as tools
from nofos.design_candidate import DesignRequestError
from nofos.design_proposal import TARGETS, TEXT_COVER, preflight
from nofos.design_replay import decode, export_candidate
from nofos.design_table_border import retain_rule
from nofos.models import DesignPilotAcceptance, Subsection
from nofos.subsection_conflicts import version_token

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/design_pilot/full_fy27.docx"


@override_settings(DESIGN_PILOT_ENABLED=True, DEBUG=False, DOCRAPTOR_API_KEY="")
class DesignProposalTests(TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(DESIGN_PILOT_ROOT=directory))
        self.user = BloomUser.objects.create_user(
            email="proposal-owner@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.run, self.section, self.heading, self.callout = self.import_fixture(
            self.user
        )
        self.token, _ = tools.issue_access(self.user, self.run.pk)
        self.agent = Client(enforce_csrf_checks=True)
        self.base = self.call("read").json()["revision"]
        self.command = {
            "version": 1,
            "expected_revision": self.base,
            "changes": [
                {
                    "operation": "set_theme",
                    "value": "portrait-cdc-white",
                    "reason": "Use the light CDC portrait theme.",
                },
                {
                    "operation": "set_cover",
                    "value": TEXT_COVER,
                    "reason": "No cover image.",
                },
                {
                    "operation": "set_table_width",
                    "section_id": str(self.section.pk),
                    "value": True,
                    "reason": "Give the table more room.",
                },
                {
                    "operation": "set_page_break",
                    "subsection_id": str(self.heading.pk),
                    "value": True,
                    "reason": "Start funding details on a new page.",
                },
                {
                    "operation": "set_callout_style",
                    "subsection_id": str(self.callout.pk),
                    "value": "note",
                    "reason": "Use the note style for the existing caveat.",
                },
            ],
        }

    def import_fixture(self, user):
        run = host.import_candidate(
            user,
            SimpleUploadedFile(
                FIXTURE.name, FIXTURE.read_bytes(), content_type=host.WORD_TYPE
            ),
        )
        current = host.snapshot(run)
        section = run.nofo.sections.get(order=1)
        heading = section.subsections.get(name="Funding details")
        # Controlled initial state: the committed Word fixture does not contain
        # a headingless body box. Seed one before freezing both QA baselines.
        callout = Subsection.objects.create(
            section=section,
            order=section.subsections.order_by("order").last().order + 1,
            name="",
            tag="",
            callout_box=True,
            html_id="synthetic-applicant-note",
            body="Note for applicants: This is an invented exercise.",
        )
        run.nofo.refresh_from_db()
        snapshot = replace(current, content_json=host.content_snapshot(run.nofo))
        run.content_json, run.revision = snapshot.content_json, snapshot.revision
        run.save(update_fields=["content_json", "revision"])
        return run, section, heading, callout

    def call(self, action, content=None, **kwargs):
        url = reverse(f"design_pilot:tool_{action}", args=[self.run.pk])
        headers = {"HTTP_AUTHORIZATION": "Bearer " + self.token, **kwargs}
        if content is None:
            return self.agent.get(url, **headers)
        return self.agent.post(
            url, json.dumps(content), content_type="application/json", **headers
        )

    def preview(self, command=None):
        response = self.call("preflight", command or self.command)
        self.assertEqual(response.status_code, 200, response.content[:200])
        return response.json()

    def test_unavailable_proposals_do_not_advertise_operations(self):
        with patch.object(
            host, "require_unsealed", side_effect=DesignRequestError("sealed")
        ):
            capabilities = self.call("capabilities").json()
        self.assertFalse(capabilities["proposal"]["supported"])
        self.assertEqual(capabilities["proposal_operations"], {})

    def test_full_fixture_agent_preview_apply_and_editor_parity(self):
        capabilities = self.call("capabilities").json()
        self.assertEqual(capabilities["proposal_operations"], TARGETS)
        self.assertEqual(
            capabilities["proposal_operations"]["set_page_break"], "subsection_id"
        )
        catalog = capabilities["proposal"]
        self.assertIn(
            str(self.heading.pk),
            [t["subsection_id"] for t in catalog["page_break_targets"]],
        )
        self.assertIn(
            str(self.callout.pk),
            [t["subsection_id"] for t in catalog["callout_targets"]],
        )
        before_content = self.run.content_json
        quota = self.run.tool_requests
        # The pure phase is checked with network calls forbidden as well.
        with patch(
            "socket.socket.connect",
            side_effect=AssertionError("No network during preflight"),
        ):
            preview = self.preview()
        self.run.refresh_from_db()
        self.assertGreater(self.run.tool_requests, quota)
        self.assertEqual(host.review_artifact(self.run)[0], self.base)
        self.assertEqual(self.run.content_json, before_content)
        self.assertEqual(self.run.sequence, 0)
        self.assertEqual(
            {r["operation"] for r in preview["changes"]},
            {"set_theme", "set_table_width", "set_page_break", "set_callout_style"},
        )
        response = self.call(
            "apply",
            {"proposal": self.command, "preview_digest": preview["preview_digest"]},
        )
        self.assertEqual(response.status_code, 200, response.content[:200])
        self.run.refresh_from_db()
        revision, html = host.review_artifact(self.run)
        self.assertEqual(html, preview["html"])
        self.assertEqual(response.json()["revision"], revision)
        self.assertNotEqual(revision, self.base)
        self.assertEqual(self.run.content_json, before_content)
        self.assertFalse(DesignPilotAcceptance.objects.exists())

        editor_user = BloomUser.objects.create_user(
            email="normal-editor@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        manual, section, heading, callout = self.import_fixture(editor_user)
        editor = Client()
        editor.force_login(editor_user)
        manual.nofo.short_name = "Synthetic FY27 manual comparison"
        manual.nofo.save(update_fields=["short_name"])
        theme = editor.post(
            reverse("nofos:nofo_edit_theme_options", args=[manual.nofo_id]),
            {
                "theme": "portrait-cdc-white",
                "cover": TEXT_COVER,
                "icon_style": manual.nofo.icon_style,
            },
        )
        self.assertEqual(theme.status_code, 302)
        self.assertEqual(
            editor.post(
                reverse(
                    "nofos:section_toggle_tables", args=[manual.nofo_id, section.pk]
                )
            ).status_code,
            200,
        )
        for sub, changed in [
            (heading, {"html_class": "page-break-before"}),
            (callout, {"callout_style": "note"}),
        ]:
            data = {
                "name": sub.name,
                "tag": sub.tag,
                "body": sub.body,
                "html_class": sub.html_class,
                "edit_version": version_token(sub),
                **changed,
            }
            saved = editor.post(
                reverse(
                    "nofos:subsection_edit", args=[manual.nofo_id, section.pk, sub.pk]
                ),
                data,
            )
            self.assertEqual(saved.status_code, 302)
            sub.refresh_from_db()
        self.section.refresh_from_db()
        self.heading.refresh_from_db()
        self.callout.refresh_from_db()
        section.refresh_from_db()
        manual.nofo.refresh_from_db()
        self.assertEqual(manual.nofo.theme, self.run.nofo.theme)
        self.assertEqual(manual.nofo.cover, self.run.nofo.cover)
        self.assertEqual(section.html_class, self.section.html_class)
        self.assertEqual(heading.html_class, self.heading.html_class)
        self.assertEqual(callout.callout_style, self.callout.callout_style)
        self.assertEqual(callout.body, self.callout.body)
        changes = decode(export_candidate(self.user, self.run.pk, revision))["changes"]
        operations = {change["operation"]: change["value"] for change in changes}
        self.assertEqual(operations["set_theme"], self.run.nofo.theme)
        self.assertEqual(operations["set_callout_style"], "note")
        for selector in (
            "section.section--tables-full-width table",
            ".note-callout",
            ".page-break-before",
        ):
            agent = BeautifulSoup(html, "html.parser").select(selector)
            normal = BeautifulSoup(
                host._safe_document(manual.nofo), "html.parser"
            ).select(selector)
            self.assertTrue(agent, selector)
            self.assertEqual(
                [e.get_text(" ", strip=True) for e in agent],
                [e.get_text(" ", strip=True) for e in normal],
            )

    def test_stale_or_mixed_invalid_proposal_saves_nothing(self):
        preview = self.preview()
        mixed = {
            **self.command,
            "changes": [
                *self.command["changes"],
                {
                    "operation": "set_callout_style",
                    "subsection_id": str(self.heading.pk),
                    "value": "note",
                    "reason": "Do not turn a heading into a note.",
                },
            ],
        }
        self.assertEqual(self.call("preflight", mixed).status_code, 409)
        self.assertEqual(
            self.call(
                "apply",
                {"proposal": mixed, "preview_digest": preview["preview_digest"]},
            ).status_code,
            409,
        )
        self.assertEqual(
            self.call(
                "apply", {"proposal": self.command, "preview_digest": "0" * 64}
            ).status_code,
            409,
        )
        self.run.refresh_from_db()
        self.assertEqual(host.review_artifact(self.run)[0], self.base)
        self.assertEqual(self.run.sequence, 0)
        self.assertEqual(
            self.call(
                "apply",
                {"proposal": self.command, "preview_digest": preview["preview_digest"]},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.call(
                "apply",
                {"proposal": self.command, "preview_digest": preview["preview_digest"]},
            ).status_code,
            409,
        )

    def test_render_divergence_rolls_back_all_changes(self):
        preview = self.preview()
        render = host._safe_document

        def changed_after_save(nofo, **kwargs):
            html = render(nofo, **kwargs)
            if nofo.sections.get(
                pk=self.section.pk
            ).html_class == host.WIDTH_CLASS and not getattr(
                nofo, "_prefetched_objects_cache", {}
            ):
                return html + "<!-- unintended persisted result -->"
            return html

        with patch.object(host, "_safe_document", side_effect=changed_after_save):
            response = self.call(
                "apply",
                {"proposal": self.command, "preview_digest": preview["preview_digest"]},
            )
        self.assertEqual(response.status_code, 409)
        self.run.refresh_from_db()
        self.assertEqual(self.run.sequence, 0)
        self.assertEqual(host.review_artifact(self.run)[0], self.base)

    def test_preview_fails_closed_on_an_attempted_database_write(self):
        def attempted_write(_nofo, **kwargs):
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE nofos_nofo SET short_name = %s", ["should not save"]
                )

        with patch.object(
            host, "_safe_document", side_effect=attempted_write
        ), self.assertRaisesMessage(DesignRequestError, "without a database write"):
            preflight(self.user, self.run.pk, self.command)
        self.run.nofo.refresh_from_db()
        self.assertNotEqual(self.run.nofo.short_name, "should not save")

    def test_preflight_does_not_return_html_if_access_is_revoked(self):
        build = tools.design_proposal.preflight

        def preflight_then_revoke(*args):
            preview = build(*args)
            tools.revoke_access(self.user, self.run.pk)
            return preview

        with patch.object(
            tools.design_proposal, "preflight", side_effect=preflight_then_revoke
        ):
            response = self.call("preflight", self.command)
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("html", response.json())

    def border_command(self, **changes):
        return {
            "version": 1,
            "expected_revision": self.base,
            "changes": [
                {
                    "operation": "set_table_top_border",
                    "section_id": str(self.section.pk),
                    "value": {"width_px": 4, "color": "#AE263E"},
                    "reason": "Improve the synthetic funding table boundary.",
                    **changes,
                }
            ],
        }

    def test_stylesheet_is_scoped_and_owner_can_remove_it(self):
        command = {
            "version": 1,
            "expected_revision": self.base,
            "changes": [
                {
                    "operation": "set_layout_stylesheet",
                    "value": [
                        {
                            "root": f"section--{self.section.html_id}",
                            "target": "td",
                            "declarations": {"white-space": "nowrap"},
                        }
                    ],
                    "reason": "Keep the synthetic table values on one line.",
                }
            ],
        }
        css = f"#section--{self.section.html_id} td {{ white-space: nowrap; }}"
        preview = self.preview(command)
        self.assertIn(css, preview["html"])
        self.assertEqual(
            self.call(
                "apply",
                {"proposal": command, "preview_digest": preview["preview_digest"]},
            ).status_code,
            200,
        )
        self.run.refresh_from_db()
        revision, _ = host.review_artifact(self.run)
        self.assertEqual(self.run.nofo.inline_css, css)
        url = reverse("design_pilot:operation", args=[self.run.pk])
        self.client.force_login(self.user)
        review_url = reverse("design_pilot:review", args=[self.run.pk])
        review = self.client.get(review_url)
        self.assertContains(review, "Remove layout stylesheet")
        self.assertContains(review, "Download design settings")
        self.assertNotContains(review, "Seal and download accepted design")
        download = self.client.post(
            reverse("design_pilot:design_file", args=[self.run.pk]),
            {"expected_revision": revision},
        )
        self.assertEqual(download.status_code, 200)
        self.assertEqual(
            decode(download.content)["changes"][-1]["operation"],
            "set_layout_stylesheet",
        )
        self.assertEqual(self.client.get("/nofos/design-handoff/").status_code, 404)
        self.assertEqual(
            self.client.post(
                url,
                {
                    "operation": "remove_layout_stylesheet",
                    "expected_revision": self.base,
                },
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.post(
                url,
                {
                    "operation": "remove_layout_stylesheet",
                    "expected_revision": revision,
                },
            ).status_code,
            302,
        )
        self.run.refresh_from_db()
        self.assertIsNone(self.run.nofo.inline_css)
        self.assertNotIn(css, host.review_artifact(self.run)[1])

    def test_stylesheet_rejects_unknown_roots_missing_targets_and_unbounded_values(
        self,
    ):
        rule = {
            "root": f"section--{self.section.html_id}",
            "target": "td",
            "declarations": {"white-space": "nowrap"},
        }
        for patch in (
            {"root": "section--not-in-this-document"},
            {"target": ".toc--subsection-name"},
            {"declarations": {"padding-inline-start": -3}},
            {"declarations": {"display": "none"}},
            {"declarations": {"background": "url(https://example.invalid)"}},
        ):
            with self.subTest(patch=patch):
                command = {
                    "version": 1,
                    "expected_revision": self.base,
                    "changes": [
                        {
                            "operation": "set_layout_stylesheet",
                            "value": [{**rule, **patch}],
                            "reason": "Check the document styling boundary.",
                        }
                    ],
                }
                self.assertEqual(self.call("preflight", command).status_code, 409)
        self.run.refresh_from_db()
        self.assertIsNone(self.run.nofo.inline_css)
        self.assertEqual(host.review_artifact(self.run)[0], self.base)

    def test_table_border_is_scoped_and_review_owner_can_remove_it(self):
        command = self.border_command()
        css = f".section--{self.section.html_id} table {{ border-top: 4px solid #ae263e; }}"
        baseline = self.run.content_json
        preview = self.preview(command)
        self.run.refresh_from_db()
        self.assertIsNone(self.run.nofo.inline_css)
        self.assertEqual(host.review_artifact(self.run)[0], self.base)
        soup = BeautifulSoup(preview["html"], "html.parser")
        styles = soup.find_all("style")
        self.assertEqual([node.string for node in styles], [css])
        self.assertEqual(len(soup.select(f"#section--{self.section.html_id} table")), 1)
        self.assertGreater(len(soup.select("section.section table")), 1)
        applied = self.call(
            "apply", {"proposal": command, "preview_digest": preview["preview_digest"]}
        )
        self.assertEqual(applied.status_code, 200, applied.content[:180])
        self.run.refresh_from_db()
        revision, saved_html = host.review_artifact(self.run)
        self.assertEqual(saved_html, preview["html"])
        self.assertEqual(self.run.content_json, baseline)
        self.assertEqual(
            decode(export_candidate(self.user, self.run.pk, revision))["changes"][-1],
            {
                "operation": "set_layout_stylesheet",
                "value": [
                    {
                        "root": f"section--{self.section.html_id}",
                        "target": "table",
                        "declarations": {
                            "border-top-width": 4,
                            "border-top-style": "solid",
                            "border-top-color": "#ae263e",
                        },
                    }
                ],
            },
        )
        form = {
            "operation": "remove_table_top_border",
            "expected_revision": revision,
            "section_id": str(self.section.pk),
        }
        operation_url = reverse("design_pilot:operation", args=[self.run.pk])
        self.assertEqual(self.client.post(operation_url, form).status_code, 302)
        self.client.force_login(self.user)
        self.assertContains(
            self.client.get(reverse("design_pilot:review", args=[self.run.pk])), css
        )
        self.assertEqual(
            self.client.post(
                operation_url, {**form, "expected_revision": self.base}
            ).status_code,
            409,
        )
        self.assertEqual(self.client.post(operation_url, form).status_code, 302)
        self.run.refresh_from_db()
        self.assertIsNone(self.run.nofo.inline_css)
        self.assertEqual(self.run.content_json, baseline)
        self.assertNotIn(css, host.review_artifact(self.run)[1])

    def test_border_preflight_rejects_unknown_sections_and_unsupported_values(self):
        no_table = self.run.nofo.sections.get(order=2)
        for command in [
            self.border_command(section_id="unknown"),
            self.border_command(section_id=str(no_table.pk)),
            self.border_command(value={"width_px": True, "color": "#ae263e"}),
            self.border_command(value={"width_px": 5, "color": "#ae263e"}),
            self.border_command(value={"width_px": 4, "color": "red"}),
            self.border_command(
                value={"width_px": 4, "color": "#ae263e", "rule": "unreviewed"}
            ),
        ]:
            self.assertEqual(self.call("preflight", command).status_code, 409)
        self.run.refresh_from_db()
        self.assertEqual(self.run.sequence, 0)
        self.assertIsNone(self.run.nofo.inline_css)

    def test_border_renderer_rejects_a_second_element_with_the_target_class(self):
        soup = BeautifulSoup(
            "<html><head></head><body>"
            '<section id="section--funding" class="section--funding"><table></table></section>'
            '<section id="section--other" class="section--funding"><table></table></section>'
            "</body></html>",
            "html.parser",
        )
        with self.assertRaisesMessage(DesignRequestError, "one rendered section"):
            retain_rule(
                soup, ".section--funding table { border-top: 1px solid #ae263e; }"
            )
        self.assertIsNone(soup.style)
