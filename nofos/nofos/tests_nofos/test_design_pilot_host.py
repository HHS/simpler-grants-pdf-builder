"""Connected synthetic host contracts, including unchanged existing Builder paths."""

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from bs4 import BeautifulSoup
from constance.test import override_config
from django.conf import settings
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.http import Http404
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from users.models import BloomUser

from nofos import design_link
from nofos import design_pilot_host as host
from nofos import design_proposal, design_replay, import_preparation
from nofos.design_candidate import DesignRequestError
from nofos.models import DesignPilotCandidate, Nofo
from nofos.tests_nofos.test_editable_introduction import fy27_docx
from nofos.tests_nofos.test_leading_word_title import paragraph, title_docx
from nofos.word_readability import word_html


class LocalProfileConfigurationTests(SimpleTestCase):
    def launcher_module(self, name="design_nofo"):
        path = Path(__file__).resolve().parents[3] / "scripts" / f"{name}.py"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_launcher_stop_uses_linux_proc_command_line_without_ps(self):
        launcher = self.launcher_module()
        root = Path("/tmp/nofo-design-test")
        data = {"pid": 42, "nonce": "test-nonce"}
        command = b"\0".join(
            [
                b"/usr/bin/python",
                str(launcher.SCRIPT).encode(),
                b"_serve",
                str(root).encode(),
                data["nonce"].encode(),
                b"",
            ]
        )
        with (
            patch.object(launcher.Path, "read_bytes", return_value=command),
            patch.object(launcher.os, "kill") as kill,
            patch.object(launcher.subprocess, "run") as ps,
        ):
            launcher.stop_run(data, root)
        kill.assert_called_once_with(data["pid"], launcher.signal.SIGTERM)
        ps.assert_not_called()

    def test_launcher_stop_preserves_ps_marker_for_paths_with_spaces(self):
        launcher = self.launcher_module()
        root = Path("/tmp/nofo design's test")
        data = {"pid": 42, "nonce": "test-nonce"}
        marker = f"{launcher.SCRIPT} _serve {root} {data['nonce']} "
        with (
            patch.object(launcher.Path, "read_bytes", side_effect=FileNotFoundError),
            patch.object(
                launcher.subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], 0, stdout=marker),
            ),
            patch.object(launcher.os, "kill") as kill,
        ):
            launcher.stop_run(data, root)
        kill.assert_called_once_with(data["pid"], launcher.signal.SIGTERM)

    def test_launcher_only_suggests_preflight_for_supported_proposals(self):
        launcher = self.launcher_module()
        for supported in (False, True):
            operations = {"set_theme": None} if supported else {}
            catalog = {
                "proposal": {"supported": supported},
                "proposal_operations": operations,
            }
            with (
                self.subTest(supported=supported),
                tempfile.TemporaryDirectory() as root,
            ):
                argv = [
                    "design_nofo.py",
                    "capabilities",
                    "--run",
                    root,
                    "--out",
                    f"{root}/catalog.json",
                ]
                with (
                    patch.object(sys, "argv", argv),
                    patch.object(launcher, "state_for", return_value={}),
                    patch.object(
                        launcher, "request", return_value=json.dumps(catalog).encode()
                    ),
                    patch.object(launcher, "output") as output,
                ):
                    launcher.main()
                fields = output.call_args.kwargs
                self.assertEqual(fields["proposal_operations"], operations)
                self.assertEqual("preflight" in fields["help"], supported)

    def test_proof_embeds_only_checkout_assets(self):
        renderer = self.launcher_module("design_print")
        with tempfile.TemporaryDirectory() as root:
            static = Path(root) / "static"
            static.mkdir()
            (static / "test.css").write_text("p {background:url(icon.png)}")
            (static / "icon.png").write_bytes(b"icon")
            (Path(root) / "private.png").write_bytes(b"private")
            with (
                patch.object(renderer, "STATIC", static.resolve()),
                patch.dict(renderer.os.environ, {"NOFO_DESIGN_FONTS": ""}),
            ):
                data = renderer.prepare(
                    '<link rel="stylesheet" href="/static/test.css"><img src="/static/../private.png">'
                )
                self.assertIn(b"data:image/png;base64,aWNvbg==", data)
                self.assertNotIn(b"cHJpdmF0ZQ==", data)
                self.assertIsNone(renderer.asset("../private.png", static))
                for target in (
                    "test.css",
                    "../private.css",
                    "https://example.org/x.css",
                ):
                    (static / "test.css").write_text(f'@import url("{target}");')
                    with self.assertRaises(ValueError):
                        renderer.stylesheet(static / "test.css")

    def test_offline_themes_include_inherited_fonts(self):
        renderer = self.launcher_module("design_print")
        for theme in ("fda", "oash"):
            css = renderer.stylesheet(renderer.STATIC / f"theme-opdiv-{theme}.css")
            self.assertNotIn("@import", css)
            self.assertIn("Source Sans Pro Web", css)
            self.assertIn("base64,", css)

    def test_local_proof_uses_scoped_html_and_offline_renderer(self):
        launcher = self.launcher_module()
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "proof.pdf"
            args = [
                "design_nofo.py",
                "proof",
                "--python",
                sys.executable,
                "--run",
                root,
                "--out",
                str(out),
                "--revision",
                "a" * 64,
            ]
            pdf = b"%PDF-1.7\n%%EOF\n"
            with (
                patch.object(sys, "argv", args),
                patch.object(launcher, "state_for", return_value={}),
                patch.dict(launcher.os.environ, {"NOFO_DESIGN_PRINCE": sys.executable}),
                patch.object(
                    launcher, "find_builder_python", return_value=sys.executable
                ) as find_python,
                patch.object(
                    launcher, "request", return_value=b"<p>Draft</p>"
                ) as request,
                patch.object(
                    launcher.subprocess,
                    "run",
                    side_effect=[
                        subprocess.CompletedProcess([], 0, b"prepared"),
                        subprocess.CompletedProcess([], 0, pdf, b""),
                    ],
                ) as run,
                patch.object(launcher, "output") as output,
            ):
                launcher.main()
                self.assertEqual(output.call_args_list[0].kwargs["renderer"], "prince")
                find_python.assert_called_once_with(Path(sys.executable))
                request.assert_called_once_with({}, "html?revision=" + "a" * 64)
                self.assertEqual(out.read_bytes(), pdf)
                cmd = run.call_args.args[0]
                self.assertIn("--no-network", cmd)
                self.assertIn("--no-local-files", cmd)
                self.assertNotIn("--javascript", cmd)
                self.assertEqual(run.call_args.kwargs["input"], b"prepared")
                with self.assertRaises(launcher.Done):
                    launcher.main()
                self.assertEqual(out.read_bytes(), pdf)

    def test_local_proof_checks_output_from_any_renderer(self):
        launcher = self.launcher_module()
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "proof.pdf"
            args = [
                "design_nofo.py",
                "proof",
                "--run",
                root,
                "--out",
                str(out),
                "--revision",
                "a" * 64,
            ]
            with (
                patch.object(sys, "argv", args),
                patch.object(launcher, "state_for", return_value={}),
                patch.object(launcher, "request", return_value=b"<p>Draft</p>"),
                patch.object(
                    launcher, "find_builder_python", return_value=sys.executable
                ),
                patch.object(
                    launcher.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0, b"prepared"),
                ),
                patch.object(launcher, "configured_renderer") as configured,
                patch.object(launcher, "output") as output,
            ):
                render = configured.return_value
                render.return_value = b"%PDF-1.7", {"renderer": "test"}
                with self.assertRaisesMessage(launcher.Done, "Incomplete"):
                    launcher.main()
                render.assert_called_once_with(b"prepared")
                self.assertFalse(out.exists())
                render.return_value = b"%PDF-1.7\n%%EOF", {"renderer": "test"}
                launcher.main()
                self.assertEqual(output.call_args_list[0].kwargs["renderer"], "test")
                self.assertEqual(out.read_bytes(), render.return_value[0])

    def test_local_proof_rejects_mismatched_proposals_before_render(self):
        launcher = self.launcher_module()
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "proof.pdf"
            proposal = Path(root) / "changes.json"
            proposal.write_text(json.dumps({"expected_revision": "b" * 64}))
            args = [
                "design_nofo.py",
                "proof",
                "--run",
                root,
                "--out",
                str(out),
                "--revision",
                "a" * 64,
                "--proposal",
                str(proposal),
            ]
            with (
                patch.object(sys, "argv", args),
                patch.object(launcher, "state_for", return_value={}),
                patch.dict(launcher.os.environ, {"NOFO_DESIGN_PRINCE": sys.executable}),
                patch.object(launcher, "request") as request,
                self.assertRaisesMessage(launcher.Done, "revision mismatch"),
            ):
                launcher.main()
            request.assert_not_called()
            self.assertFalse(out.exists())
            with (
                patch.object(sys, "argv", args),
                patch.object(launcher, "state_for", return_value={}),
                patch.dict(launcher.os.environ, {"NOFO_DESIGN_PRINCE": ""}),
                self.assertRaisesMessage(launcher.Done, "not configured"),
            ):
                launcher.main()
            self.assertFalse(out.exists())

    def test_launcher_discovery_shows_current_start_command(self):
        repo = Path(__file__).resolve().parents[3]
        result = subprocess.run(
            [sys.executable, "scripts/design_nofo.py"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        self.assertIn(
            "python3 scripts/design_nofo.py start --source <file.docx>",
            result.stdout,
        )
        self.assertNotIn("local_builder.py", result.stdout)

    def test_launcher_checks_word_size_before_setup(self):
        launcher = self.launcher_module()
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "test.docx"
            with source.open("wb") as stream:
                stream.truncate(host.WORD_UPLOAD_BYTES + 1)
            with self.assertRaises(launcher.Done) as error:
                launcher.start(launcher.argparse.Namespace(source=source))
            self.assertIn("15 MiB", error.exception.message)

    def run_profile(self, root, **environment):
        return subprocess.run(
            [sys.executable, "-c", "import django; django.setup()"],
            cwd=settings.BASE_DIR,
            env={
                "PATH": "/usr/bin:/bin",
                "DJANGO_SETTINGS_MODULE": "bloom_nofos.design_pilot_settings",
                "DESIGN_PILOT_ROOT": str(root),
                **environment,
            },
            capture_output=True,
            timeout=30,
        )

    def test_clean_private_profile_starts_and_rejects_ambient_credentials(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.run_profile(root).returncode, 0)
            rejected = self.run_profile(root, AWS_ACCESS_KEY_ID="invented-test-only")
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn(b"clean environment", rejected.stderr)

    def test_public_root_and_linked_database_are_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            path.chmod(0o755)
            self.assertNotEqual(self.run_profile(root).returncode, 0)
            path.chmod(0o700)
            (path / "candidate.sqlite3").symlink_to(path / "outside.sqlite3")
            self.assertNotEqual(self.run_profile(root).returncode, 0)


class ConnectedDesignPilotTests(TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.profile = override_settings(
            DESIGN_PILOT_ENABLED=True,
            DESIGN_PILOT_ROOT=self.directory.name,
            DEBUG=False,
            DOCRAPTOR_API_KEY="",
        )
        self.profile.enable()
        self.addCleanup(self.profile.disable)
        self.inputs = patch.object(
            host, "_render_inputs", return_value="synthetic-render-v1"
        )
        self.inputs.start()
        self.addCleanup(self.inputs.stop)
        self.user = BloomUser.objects.create_user(
            email="owner@example.com", password="synthetic", group="bloom"
        )
        self.other = BloomUser.objects.create_user(
            email="other@example.com", password="synthetic", group="bloom"
        )
        self.client.force_login(self.user)
        stream = BytesIO()
        with ZipFile(BytesIO(fy27_docx())) as original, ZipFile(stream, "w") as archive:
            for item in original.infolist():
                data = original.read(item.filename)
                if item.filename == "word/document.xml":
                    data = data.replace(
                        b"Distinctive source text",
                        b"Notice of funding opportunity. Assistance listing: 93.123. HHS. Distinctive source text",
                    )
                archive.writestr(item, data)
        self.source = stream.getvalue()

    def upload(self):
        return SimpleUploadedFile(
            "synthetic.docx", self.source, content_type=host.WORD_TYPE
        )

    def candidate(self):
        return host.import_candidate(self.user, self.upload())

    def command(self, run):
        return {
            "candidate_id": str(run.pk),
            "expected_revision": host.review_artifact(run)[0],
            "operation": "set_table_width",
            "section_id": str(run.nofo.sections.first().pk),
            "value": True,
            "reason": "Make the synthetic table easier to read.",
        }

    def test_real_import_retry_and_revision_bound_html(self):
        run = self.candidate()
        self.assertEqual(bytes(run.source_bytes), self.source)
        self.assertEqual(self.candidate().pk, run.pk)
        self.assertEqual(Nofo.objects.count(), 1)
        revision, html = host.review_artifact(run)
        self.assertIn("Distinctive source text", html)
        self.assertNotIn("<script", html)
        response = self.client.get(
            reverse("design_pilot:document", args=[run.pk]), {"revision": revision}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("sandbox", response["Content-Security-Policy"])
        self.assertEqual(
            self.client.get(reverse("design_pilot:review", args=[run.pk])).status_code,
            200,
        )

    def test_design_without_opportunity_number_keeps_local_fallback(self):
        with patch(
            "nofos.nofo.suggest_nofo_opportunity_number", return_value="NOFO #999"
        ):
            run = self.candidate()
        self.assertEqual(run.nofo.short_name, "Local design candidate")

    def test_automatic_page_breaks_match_ordinary_word_import(self):
        self.user.force_password_reset = False
        self.user.save(update_fields=["force_password_reset"])
        source = title_docx(
            paragraph("Opportunity name: Synthetic page break comparison")
            + paragraph("Opportunity number: SYNTHETIC-PAGE-BREAKS")
            + paragraph("OpDiv: CDC")
            + paragraph("Step 1: Review the Opportunity", "Heading1")
            + paragraph("Eligibility", "Heading2")
            + paragraph("Public libraries may apply.")
            + paragraph("Program description", "Heading2")
            + paragraph("The invented program supports public workshops.")
            + paragraph("Application checklist", "Heading2")
            + paragraph("This heading is in Step 1, not Step 5.")
            + paragraph("Step 5: Submit Your Application", "Heading1")
            + paragraph("Application checklist", "Heading2")
            + paragraph("Upload the sample narrative.")
            + paragraph("Submission timing", "Heading2")
            + paragraph("Keep the sample submission receipt.")
        ).read()

        def upload():
            return SimpleUploadedFile(
                "page-breaks.docx", source, content_type=host.WORD_TYPE
            )

        standard = self.client.post(
            reverse("nofos:nofo_import"), {"nofo-import": upload()}
        )
        self.assertEqual(standard.status_code, 302)
        ordinary = Nofo.objects.get()
        self.assertEqual(ordinary.short_name, "")
        candidate = self.client.post(
            reverse("design_pilot:index"), {"synthetic": "yes", "source": upload()}
        )
        self.assertEqual(candidate.status_code, 302)
        run = DesignPilotCandidate.objects.get()

        def automatic_breaks(nofo):
            return [
                (section.name, subsection.name)
                for section in nofo.sections.order_by("order")
                for subsection in section.subsections.order_by("order")
                if "page-break-before" in subsection.html_class.split()
            ]

        expected = [
            ("Step 1: Review the Opportunity", "Eligibility"),
            ("Step 1: Review the Opportunity", "Program description"),
            ("Step 5: Submit Your Application", "Application checklist"),
        ]
        self.assertEqual(automatic_breaks(ordinary), expected)
        self.assertEqual(automatic_breaks(run.nofo), expected)
        self.assertEqual(run.sequence, 0)
        revision, _ = host.review_artifact(run)
        html = self.client.get(
            reverse("design_pilot:document", args=[run.pk]), {"revision": revision}
        )
        self.assertEqual(html.status_code, 200)
        headings = BeautifulSoup(html.content, "html.parser").select(
            "section.section [id].page-break-before"
        )
        self.assertEqual(
            [heading.get_text(strip=True) for heading in headings],
            [name for _, name in expected],
        )

    def test_fy27_word_candidate_matches_ordinary_draft_content(self):
        self.user.force_password_reset = False
        self.user.save(update_fields=["force_password_reset"])
        self.source = (
            Path(__file__).resolve().parents[1] / "fixtures/design_pilot/full_fy27.docx"
        ).read_bytes()
        response = self.client.post(
            reverse("nofos:nofo_import"), {"nofo-import": self.upload()}
        )
        self.assertEqual(response.status_code, 302)
        ordinary = Nofo.objects.get()
        candidate = self.candidate().nofo

        def content(nofo):
            return [
                (
                    section.name,
                    section.html_id,
                    section.html_class,
                    section.role,
                    list(
                        section.subsections.order_by("order").values_list(
                            "name",
                            "html_id",
                            "tag",
                            "body",
                            "html_class",
                            "callout_box",
                            "callout_style",
                        )
                    ),
                )
                for section in nofo.sections.order_by("order")
            ]

        self.assertTrue(
            ordinary.sections.filter(
                subsections__name="Important: public information"
            ).exists()
        )
        self.assertEqual(content(candidate), content(ordinary))
        for field in (
            "title",
            "number",
            "opdiv",
            "agency",
            "subagency",
            "subagency2",
            "tagline",
            "author",
            "application_deadline",
            "theme",
            "introductory_page_family",
            "introductory_content_mode",
        ):
            with self.subTest(field=field):
                self.assertEqual(getattr(candidate, field), getattr(ordinary, field))

    def test_design_settings_replay_on_ordinary_word_import(self):
        self.user.force_password_reset = False
        self.user.save(update_fields=["force_password_reset"])
        self.source = (
            Path(__file__).resolve().parents[1] / "fixtures/design_pilot/full_fy27.docx"
        ).read_bytes()
        run = self.candidate()
        section = run.nofo.sections.get(html_id="step-5-submit-your-application")
        root = f"section--{section.html_id}"
        command = {
            "version": 1,
            "expected_revision": host.review_artifact(run)[0],
            "changes": [
                {
                    "operation": "set_table_width",
                    "section_id": str(section.pk),
                    "value": True,
                    "reason": "Room for checklist.",
                },
                {
                    "operation": "set_layout_stylesheet",
                    "reason": "Space for checklist.",
                    "value": [
                        {
                            "root": root,
                            "target": "table",
                            "declarations": {"margin-block-end": 8},
                        }
                    ],
                },
            ],
        }
        preview = design_proposal.preflight(self.user, run.pk, command)
        saved = design_proposal.apply(self.user, run.pk, command, preview.receipt)
        payload = design_replay.export_candidate(
            self.user, saved.pk, host.review_artifact(saved)[0]
        )
        self.assertNotIn(str(section.pk).encode(), payload)
        self.assertNotIn(b"inline_css", payload)
        self.assertNotIn(b"body", payload)
        settings = design_replay.decode(payload)
        digest = hashlib.sha256(self.source).hexdigest()
        imported = host.snapshot(saved).read()["content"]
        fingerprint = design_replay.fingerprint(imported)
        imported["sections"][0]["future_section_flag"] = True
        sub = next(
            section["subsections"][0]
            for section in imported["sections"]
            if section["subsections"]
        )
        sub["future_subsection_flag"] = True
        self.assertEqual(design_replay.fingerprint(imported), fingerprint)
        sub["body"] += "\nChanged applicant text."
        self.assertNotEqual(design_replay.fingerprint(imported), fingerprint)

        def ordinary_import():
            response = self.client.post(
                reverse("nofos:nofo_import"), {"nofo-import": self.upload()}
            )
            self.assertEqual(response.status_code, 302)
            return Nofo.objects.exclude(pk=run.nofo_id).get()

        for changed, expected in [
            ({**settings, "source_sha256": "0" * 64}, "original Word"),
            ({**settings, "import_sha256": "0" * 64}, "imports differently"),
            (
                {
                    **settings,
                    "changes": [
                        {
                            "operation": "set_table_width",
                            "target": "missing",
                            "value": True,
                        }
                    ],
                },
                "matched uniquely",
            ),
            (
                {
                    **settings,
                    "changes": [
                        {
                            "operation": "set_layout_stylesheet",
                            "value": "table { color: red }",
                        }
                    ],
                },
                "bounded layout rules",
            ),
        ]:
            with (
                self.subTest(expected=expected),
                self.assertRaisesRegex(DesignRequestError, expected),
                transaction.atomic(),
            ):
                design_replay.apply_to_import(
                    self.user, ordinary_import(), digest, changed
                )
            self.assertEqual(Nofo.objects.count(), 1)

        with (
            self.assertRaisesRegex(DesignRequestError, "imports differently"),
            transaction.atomic(),
        ):
            draft = ordinary_import()
            draft.before_you_begin = (
                "era" if draft.before_you_begin != "era" else "full"
            )
            draft.save(update_fields=["before_you_begin"])
            design_replay.apply_to_import(self.user, draft, digest, settings)

        with transaction.atomic():
            draft = ordinary_import()
            draft.cover = "nofo--cover-page--medium"
            draft.save(update_fields=["cover"])
            bodies = list(
                draft.sections.order_by("order").values_list(
                    "subsections__body", flat=True
                )
            )
            design_replay.apply_to_import(self.user, draft, digest, settings)
        draft.refresh_from_db()
        self.assertEqual(draft.status, "draft")
        self.assertEqual(draft.cover, "nofo--cover-page--text")
        self.assertIn("margin-block-end: 8px;", draft.inline_css)
        self.assertIn(
            host.WIDTH_CLASS, draft.sections.get(html_id=section.html_id).html_class
        )
        self.assertEqual(
            bodies,
            list(
                draft.sections.order_by("order").values_list(
                    "subsections__body", flat=True
                )
            ),
        )

    def test_export_refuses_missing_border_section_cleanly(self):
        snapshot = host.snapshot(self.candidate())
        presentation = snapshot.read()["presentation"]
        presentation["table_top_border"] = {
            "section_id": "missing",
            "settings": {"width_px": 1, "color": "#000000"},
        }
        with self.assertRaisesRegex(
            DesignRequestError, "section is missing or ambiguous"
        ):
            design_replay.encode(
                replace(snapshot, presentation_json=json.dumps(presentation))
            )

    def test_import_form_accepts_design_settings_only_for_enabled_operators(self):
        self.user.force_password_reset = False
        self.user.save(update_fields=["force_password_reset"])
        self.source = (
            Path(__file__).resolve().parents[1] / "fixtures/design_pilot/full_fy27.docx"
        ).read_bytes()
        run = self.candidate()
        section = run.nofo.sections.get(html_id="step-5-submit-your-application")
        command = {
            "version": 1,
            "expected_revision": host.review_artifact(run)[0],
            "changes": [
                {
                    "operation": "set_table_width",
                    "section_id": str(section.pk),
                    "value": True,
                    "reason": "Give the checklist more room.",
                }
            ],
        }
        preflight = design_proposal.preflight(self.user, run.pk, command)
        saved = design_proposal.apply(self.user, run.pk, command, preflight.receipt)
        with self.settings(GITHUB_SHA="a" * 40):
            download = self.client.post(
                reverse("design_pilot:design_file", args=[run.pk]),
                {"expected_revision": host.review_artifact(saved)[0]},
            )
        self.assertEqual(download.status_code, 200)
        settings_file = download.content
        self.assertEqual(design_replay.decode(settings_file)["source_build"], "a" * 12)
        url = reverse("nofos:nofo_import")

        def submit(settings=settings_file):
            return self.client.post(
                url,
                {
                    "nofo-import": self.upload(),
                    "nofo-design": SimpleUploadedFile("settings.json", settings),
                },
            )

        with override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True):
            self.assertNotContains(self.client.get(url), "Design settings (optional)")
            self.assertEqual(submit().status_code, 403)

        self.user.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        with override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=False):
            self.assertNotContains(self.client.get(url), "Design settings (optional)")
            self.assertEqual(submit().status_code, 403)
            self.assertEqual(Nofo.objects.count(), 1)

        with override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True):
            self.assertContains(self.client.get(url), "Design settings (optional)")
            invalid = design_replay.decode(settings_file)
            invalid["import_sha256"] = "0" * 64
            with self.settings(GITHUB_SHA="b" * 40):
                response = submit(json.dumps(invalid).encode())
            self.assertContains(response, "No draft was created", status_code=422)
            self.assertContains(
                response,
                "Design build: aaaaaaaaaaaa. Receiving Builder: bbbbbbbbbbbb.",
                status_code=422,
            )
            self.assertContains(
                response, "Word import options and group defaults", status_code=422
            )
            self.assertEqual(Nofo.objects.count(), 1)
            with patch(
                "nofos.import_preparation.create_nofo_audit_event",
                side_effect=RuntimeError,
            ):
                self.assertEqual(submit().status_code, 500)
            self.assertEqual(Nofo.objects.count(), 1)
            response = self.client.post(
                url,
                {
                    "nofo-import": self.upload(),
                    "nofo-design": SimpleUploadedFile("settings.json", settings_file),
                },
                follow=True,
            )
            draft = Nofo.objects.exclude(pk=run.nofo_id).get()
            self.assertRedirects(response, reverse("nofos:nofo_edit", args=[draft.pk]))
            self.assertContains(response, "Check the title and opportunity number.")
            self.assertEqual(draft.status, "draft")
            self.assertEqual(draft.number, "SYNTHETIC-FY27-FULL-01")
            self.assertEqual(draft.short_name, draft.number)
            self.assertEqual(draft.title, run.nofo.title)
            self.assertNotEqual(draft.title, draft.short_name)
            self.assertEqual(run.nofo.short_name, draft.number)
            self.assertIn(
                host.WIDTH_CLASS, draft.sections.get(html_id=section.html_id).html_class
            )
            self.assertEqual(draft.group, self.user.group)

        with override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=False):
            plain = self.client.post(url, {"nofo-import": self.upload()})
            self.assertEqual(plain.status_code, 302)
            self.assertTrue(plain.url.endswith("/import/title"))

    def import_with_link(self, *, tamper=False):
        self.user.force_password_reset = False
        self.user.save(update_fields=["force_password_reset"])
        self.user.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        path = (
            Path(__file__).resolve().parents[1]
            / "fixtures/design_pilot/full_fy27_review.docx"
        )
        stream = BytesIO()
        with ZipFile(path) as original, ZipFile(stream, "w") as archive:
            for item in original.infolist():
                data = original.read(item)
                if item.filename == "word/document.xml":
                    data = data.replace(
                        b'w:anchor="sample_schedule"', b'w:anchor="old_schedule"'
                    )
                archive.writestr(item, data)
        self.source = stream.getvalue()
        run = self.candidate()
        (problem,) = design_link.find_broken_links(run.nofo)
        target = run.nofo.sections.get(name__icontains="Appendix A").subsections.get(
            name="Milestone schedule"
        )
        suggestion = [
            problem["subsection"].html_id,
            problem["link_href"],
            "#" + target.html_id,
        ]
        payload = design_replay.export_candidate(
            self.user, run.pk, host.review_artifact(run)[0], link_suggestion=suggestion
        )
        if tamper:
            settings_file = json.loads(payload)
            settings_file["link_suggestion"][2] = "#other-document"
            payload = json.dumps(settings_file).encode()
        response = self.client.post(
            reverse("nofos:nofo_import"),
            {
                "nofo-import": self.upload(),
                "nofo-design": SimpleUploadedFile("design.json", payload),
            },
            follow=True,
        )
        if tamper:
            return response
        self.assertContains(response, "Review a suggested link repair")
        self.assertContains(response, problem["link_text"])
        self.assertContains(response, suggestion[2])
        draft = Nofo.objects.exclude(pk=run.nofo_id).get()
        (broken,) = design_link.find_broken_links(draft)
        self.assertNotEqual(broken["subsection"].pk, problem["subsection"].pk)
        self.assertEqual(broken["link_href"], "#old_schedule")
        self.review = {
            "review": self.client.session["design_link"]["nonce"],
            "decision": "repair",
        }
        self.edit = reverse("nofos:nofo_edit", args=[draft.pk])
        self.run = run
        return draft, broken["subsection"], suggestion

    @override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True)
    def test_tampered_link_does_not_leave_a_partial_draft(self):
        response = self.import_with_link(tamper=True)
        self.assertContains(response, "without the suggestion", status_code=422)
        self.assertEqual(Nofo.objects.count(), 1)
        self.assertNotIn("design_link", self.client.session)

    @override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True)
    def test_link_confirmation_changes_one_destination_and_rechecks(self):
        draft, sub, suggestion = self.import_with_link()
        original = sub.body
        other = reverse("nofos:nofo_edit", args=[self.run.nofo_id])
        self.assertEqual(self.client.post(other, self.review).status_code, 403)
        with override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=False):
            self.assertEqual(self.client.post(self.edit, self.review).status_code, 403)
        self.assertEqual(
            self.client.post(self.edit, {"review": self.review["review"]}).status_code,
            400,
        )
        sub.refresh_from_db()
        self.assertEqual(original, sub.body)
        with self.assertLogs("django.request", level="INFO") as events:
            response = self.client.post(self.edit, self.review, follow=True)
        self.assertIn("Internal link repair recheck passed", str(events.output))
        self.assertNotIn("#old_schedule", str(events.output))
        self.assertContains(response, "Link updated and rechecked")
        self.assertNotContains(response, "Review a suggested link repair")
        sub.refresh_from_db()
        self.assertEqual(
            sub.body, original.replace("#old_schedule", "<" + suggestion[2] + ">")
        )
        self.assertFalse(design_link.find_broken_links(draft))
        self.assertTrue(design_link.find_broken_links(self.run.nofo))
        self.assertEqual(self.client.post(self.edit, self.review).status_code, 403)

    @override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True)
    def test_link_skip_and_unsafe_proposals(self):
        draft, sub, suggestion = self.import_with_link()
        self.client.post(self.edit, {**self.review, "decision": "skip"})
        self.assertTrue(design_link.find_broken_links(draft))
        self.assertEqual(self.client.post(self.edit, self.review).status_code, 403)
        sub.name = "Milestone schedule"
        sub.save()
        with self.assertRaises(DesignRequestError):
            design_link.review(draft, suggestion)
        sub.name = "Application checklist"
        for invalid in [
            None,
            {"body": "replace"},
            suggestion + ["more"],
            [*suggestion[:2], "https://example.com"],
            [suggestion[0], "#endnote-1", suggestion[2]],
        ]:
            with self.assertRaises(DesignRequestError):
                design_link.review(draft, invalid)
        sub.body += sub.body
        sub.save()
        with self.assertRaises(DesignRequestError):
            design_link.review(draft, suggestion)

    @override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True)
    def test_link_review_rejects_misleading_labels_and_note_contexts(self):
        draft, sub, suggestion = self.import_with_link()
        link = "[Milestone schedule](#old_schedule)"
        for body in (
            "[See Funding, not Milestone schedule](#old_schedule)",
            "[Milestone schedule or another section](#old_schedule)",
            f"See note[^1].\n\n[^1]: {link}",
            f'<div id="endnote-manual-1" markdown="1">{link}</div>',
            f'<div id="footnote-1" markdown="1">{link}</div>',
        ):
            with self.subTest(body=body):
                sub.body = body
                sub.save(update_fields=["body"])
                self.assertTrue(design_link.find_broken_links(draft))
                with self.assertRaises(DesignRequestError):
                    design_link.review(draft, suggestion)

    @override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True)
    def test_stale_or_ambiguous_link_cannot_be_confirmed(self):
        draft, sub, suggestion = self.import_with_link()
        sub.body += " Newer wording."
        sub.save()
        self.client.post(self.edit, self.review)
        sub.refresh_from_db()
        self.assertIn("Newer wording.", sub.body)
        self.assertIn("#old_schedule", sub.body)
        self.assertNotIn("design_link", self.client.session)

    @override_config(HHS_NOFO_DESIGN_REPLAY_ENABLED=True)
    def test_failed_link_recheck_rolls_back(self):
        draft, sub, _ = self.import_with_link()
        problems = design_link.find_broken_links(draft)
        with patch.object(
            design_link, "find_broken_links", return_value=problems
        ) as check:
            self.client.post(self.edit, self.review)
        self.assertEqual(check.call_count, 2)
        sub.refresh_from_db()
        self.assertIn("#old_schedule", sub.body)

    def test_duplicate_upload_rejects_invalid_candidate_without_replacing_it(self):
        run = self.candidate()
        updated = host.update_candidate(self.user, run.pk, self.command(run))
        Nofo.objects.filter(pk=run.nofo_id).update(title="Outside edit")
        response = self.client.post(
            reverse("design_pilot:index"),
            {"synthetic": "yes", "source": self.upload()},
        )
        self.assertContains(
            response,
            "Uploading the same file again will not repair it.",
            status_code=400,
        )
        self.assertContains(
            response,
            "remove this candidate and its associated NOFO record",
            status_code=400,
        )
        run.refresh_from_db()
        self.assertEqual(run.changes_json, updated.changes_json)
        self.assertEqual(run.sequence, updated.sequence)
        self.assertEqual(bytes(run.source_bytes), self.source)
        self.assertEqual(run.nofo.title, "Outside edit")
        self.assertEqual(DesignPilotCandidate.objects.count(), 1)
        self.assertEqual(Nofo.objects.count(), 1)

    def test_update_preserves_content_and_rejects_old_html_and_retry(self):
        run = self.candidate()
        command = self.command(run)
        old_content = run.content_json
        updated = host.update_candidate(self.user, run.pk, command)
        self.assertEqual(updated.sequence, 1)
        self.assertEqual(updated.content_json, old_content)
        self.assertEqual(host.snapshot(updated).sequence, 1)
        self.assertEqual(
            self.client.get(
                reverse("design_pilot:document", args=[run.pk]),
                {"revision": command["expected_revision"]},
            ).status_code,
            409,
        )
        with self.assertRaises(DesignRequestError):
            host.update_candidate(self.user, run.pk, command)

    def theme_command(self, run, theme):
        command = self.command(run)
        command.pop("section_id")
        command.update(operation="set_theme", value=theme)
        return command

    def test_group_policy_uses_authenticated_owner_not_imported_opdiv(self):
        self.user.group = "cdc"
        self.user.save(update_fields=["group"])
        run = self.candidate()  # Source metadata still describes HRSA.
        self.assertEqual(run.nofo.theme, "portrait-cdc-blue")
        choices = host.candidate_capabilities(self.user, run)["choices"]["theme"]
        self.assertIn("portrait-cdc-blue", choices)
        self.assertIn("portrait-cdc-white", choices)
        self.assertNotIn("portrait-hrsa-white", choices)
        self.assertNotIn("portrait-nih-white", choices)
        response = self.client.get(reverse("design_pilot:review", args=[run.pk]))
        self.assertEqual(response.context["choices"]["theme"], choices)
        self.assertNotContains(response, "Choose a permitted theme")
        before = (run.revision, run.presentation_json, run.content_json)
        with self.assertRaises(DesignRequestError):
            host.update_candidate(
                self.user, run.pk, self.theme_command(run, "portrait-hrsa-white")
            )
        run.refresh_from_db()
        self.assertEqual(
            before, (run.revision, run.presentation_json, run.content_json)
        )
        updated = host.update_candidate(
            self.user, run.pk, self.theme_command(run, "portrait-cdc-white")
        )
        self.assertEqual(updated.nofo.theme, "portrait-cdc-white")
        self.assertEqual(updated.content_json, before[2])

    def test_nih_theme_policy_and_stale_membership_fail_closed(self):
        self.user.group = "nih"
        self.user.save(update_fields=["group"])
        run = self.candidate()
        self.assertEqual(
            host.candidate_capabilities(self.user, run)["choices"]["theme"],
            ["portrait-nih-white"],
        )
        command = self.theme_command(run, "portrait-cdc-blue")
        with self.assertRaises(DesignRequestError):
            host.update_candidate(self.user, run.pk, command)
        BloomUser.objects.filter(pk=self.user.pk).update(group="bloom")
        with self.assertRaises(Http404):
            host.candidate_capabilities(self.user, run)
        with self.assertRaises(Http404):
            host.update_candidate(self.user, run.pk, command)

    def test_retired_theme_can_be_kept_but_not_reselected(self):
        suggest = import_preparation.suggest_all_nofo_fields

        def legacy_import(nofo, *args, **kwargs):
            suggest(nofo, *args, **kwargs)
            nofo.theme = "portrait-hrsa-blue"

        with patch.object(
            import_preparation, "suggest_all_nofo_fields", side_effect=legacy_import
        ):
            run = self.candidate()
        self.assertEqual(run.nofo.theme, "portrait-hrsa-blue")
        choices = host.candidate_capabilities(self.user, run)["choices"]["theme"]
        self.assertIn(run.nofo.theme, choices)
        self.assertNotIn("landscape-cdc-blue", choices)
        self.assertNotIn("landscape-cdc-white", choices)
        kept = host.update_candidate(
            self.user, run.pk, self.theme_command(run, run.nofo.theme)
        )
        self.assertEqual(kept.sequence, 0)
        changed = host.update_candidate(
            self.user, run.pk, self.theme_command(run, "portrait-hrsa-white")
        )
        self.assertNotIn(
            "portrait-hrsa-blue",
            host.candidate_capabilities(self.user, changed)["choices"]["theme"],
        )
        with self.assertRaises(DesignRequestError):
            host.update_candidate(
                self.user, run.pk, self.theme_command(changed, "portrait-hrsa-blue")
            )

    def test_resulting_theme_cover_policy_is_reused_without_mutating_document(self):
        run = self.candidate()
        original_theme = run.nofo.theme
        real_form = host.NofoThemeOptionsForm

        def restricted_form(*args, **kwargs):
            form = real_form(*args, **kwargs)
            if kwargs["data"]["theme"] == "portrait-cdc-blue":
                form.fields["cover"].choices = [("unavailable-cover", "Unavailable")]
            return form

        with patch.object(host, "NofoThemeOptionsForm", side_effect=restricted_form):
            self.assertNotIn(
                "portrait-cdc-blue",
                host.candidate_capabilities(self.user, run)["choices"]["theme"],
            )
            with self.assertRaises(DesignRequestError):
                host.update_candidate(
                    self.user, run.pk, self.theme_command(run, "portrait-cdc-blue")
                )
        run.nofo.refresh_from_db()
        self.assertEqual(run.nofo.theme, original_theme)
        host.snapshot(run)

    def test_same_group_other_owner_cannot_read_or_change(self):
        run = self.candidate()
        with self.assertRaises(Http404):
            host.owned_candidate(self.other, run.pk)
        with self.assertRaises(Http404):
            host.update_candidate(self.other, run.pk, self.command(run))
        self.client.force_login(self.other)
        self.assertEqual(
            self.client.get(reverse("design_pilot:review", args=[run.pk])).status_code,
            404,
        )

    def test_group_revocation_and_external_content_changes_fail_closed(self):
        run = self.candidate()
        self.assertEqual(run.nofo.group, "bloom")  # Not the Word file's HRSA metadata.
        BloomUser.objects.filter(pk=self.user.pk).update(group="hrsa")
        with self.assertRaises(Http404):
            host.owned_candidate(self.user, run.pk)
        Nofo.objects.filter(pk=run.nofo.pk).update(title="Outside edit")
        run.refresh_from_db()
        with self.assertRaises(DesignRequestError):
            host.review_artifact(run)

    def test_render_inputs_changes_invalidate_design_request(self):
        run = self.candidate()
        command = self.command(run)
        with patch.object(host, "_render_inputs", return_value="synthetic-render-v2"):
            with self.assertRaises(DesignRequestError):
                host.update_candidate(self.user, run.pk, command)

    def test_render_failure_rolls_back_import_and_update(self):
        with patch.object(
            host, "_safe_document", side_effect=DesignRequestError("Synthetic failure")
        ):
            with self.assertRaises(DesignRequestError):
                self.candidate()
        self.assertEqual(Nofo.objects.count(), 0)
        self.assertEqual(DesignPilotCandidate.objects.count(), 0)
        run = self.candidate()
        command = self.command(run)
        real_render = host._safe_document
        count = 0

        def fail_second(nofo, **kwargs):
            nonlocal count
            count += 1
            if count == 2:
                raise DesignRequestError("Synthetic failure")
            return real_render(nofo)

        with patch.object(host, "_safe_document", side_effect=fail_second):
            with self.assertRaises(DesignRequestError):
                host.update_candidate(self.user, run.pk, command)
        run.refresh_from_db()
        self.assertEqual(run.sequence, 0)
        host.snapshot(run)

    def test_disabled_by_default_and_rejects_pdf_or_acceptance(self):
        with override_settings(DESIGN_PILOT_ENABLED=False):
            self.assertEqual(
                self.client.get(reverse("design_pilot:index")).status_code, 404
            )
        run = self.candidate()
        for op in ("render_pdf", "accept", "fetch", "set_cover"):
            command = self.command(run)
            command["operation"] = op
            with self.assertRaises(DesignRequestError):
                host.update_candidate(self.user, run.pk, command)
        run.refresh_from_db()
        self.assertEqual(run.sequence, 0)

    def test_word_limit_checks_reported_and_actual_size(self):
        with patch.object(host, "WORD_UPLOAD_BYTES", len(self.source)):
            oversized = SimpleUploadedFile("large.docx", self.source + b"x")
            with self.assertRaisesMessage(ValidationError, "15 MiB"):
                host.import_candidate(self.user, oversized)
            oversized.size -= 1
            with self.assertRaisesMessage(ValidationError, "15 MiB"):
                host.import_candidate(self.user, oversized)
            self.assertFalse(Nofo.objects.exists())
            self.candidate()

    def test_invalid_upload_and_csrf(self):
        with self.assertRaises(ValidationError):
            host.import_candidate(
                self.user, SimpleUploadedFile("fake.docx", b"Not a Word file")
            )
        self.assertEqual(Nofo.objects.count(), 0)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(
            client.post(
                reverse("design_pilot:index"),
                {"synthetic": "yes", "source": self.upload()},
            ).status_code,
            403,
        )

    def test_form_round_trip_and_local_route_boundary(self):
        from django.http import HttpResponse
        from django.test import RequestFactory

        from nofos.design_pilot_views import LocalPilotBoundary

        upload_url = reverse("design_pilot:index")
        page = self.client.get(upload_url)
        self.assertContains(page, "Upload Word")
        form = BeautifulSoup(page.content, "html.parser")
        source = form.select_one('input[type="file"][name="source"][id="source"]')
        self.assertIsNotNone(source)
        self.assertEqual(source.get("accept"), ".docx")
        self.assertIn("source--hint", source.get("aria-describedby", "").split())
        self.assertEqual(
            form.select_one("#source--hint").get_text(strip=True),
            "Choose one NOFO Word file (.docx), no larger than 15 MiB.",
        )
        self.assertNotContains(page, 'name="synthetic"')
        missing = self.client.post(upload_url)
        self.assertContains(missing, "Choose one NOFO Word file", status_code=400)
        self.assertContains(missing, 'aria-invalid="true"', status_code=400)
        self.assertFalse(Nofo.objects.exists())
        # Include enough stored data to exercise Django's temporary-file upload.
        document = BytesIO(self.source)
        with ZipFile(document, "a") as archive:
            archive.writestr("word/fonts/font1.odttf", bytes(3 * host.MIB))
        self.source = document.getvalue()
        response = self.client.post(upload_url, {"source": self.upload()})
        self.assertEqual(response.status_code, 302)
        run = DesignPilotCandidate.objects.get()
        self.assertEqual(run.nofo.short_name, "HRSA-27-001")
        self.assertContains(self.client.get(response.url), "Review design candidate")
        command = self.command(run)
        command["value"] = "true"
        self.assertEqual(
            self.client.post(
                reverse("design_pilot:operation", args=[run.pk]), command
            ).status_code,
            302,
        )
        boundary = LocalPilotBoundary(lambda request: HttpResponse("allowed"))
        factory = RequestFactory()
        self.assertEqual(
            boundary(factory.get("/nofos/", REMOTE_ADDR="127.0.0.1")).status_code, 404
        )
        self.assertEqual(
            boundary(
                factory.get("/design-pilot/", REMOTE_ADDR="192.0.2.1")
            ).status_code,
            404,
        )
        self.assertEqual(
            boundary(
                factory.get("/design-pilot/", REMOTE_ADDR="127.0.0.1")
            ).status_code,
            200,
        )

    def test_bound_source_and_failed_compare_and_swap(self):
        run = self.candidate()
        command = self.command(run)
        from django.db.models.query import QuerySet

        with patch.object(QuerySet, "update", return_value=0):
            with self.assertRaises(DesignRequestError):
                host.update_candidate(self.user, run.pk, command)
        run.refresh_from_db()
        self.assertEqual(run.sequence, 0)
        host.snapshot(run)
        DesignPilotCandidate.objects.filter(pk=run.pk).update(source_bytes=b"changed")
        run.refresh_from_db()
        with self.assertRaises(DesignRequestError):
            host.snapshot(run)

    def test_container_guard_reuse_preserves_readability_recognition_policy(self):
        path = Path(self.directory.name) / "template.docx"
        # Test fixture bytes, not user document material.
        with path.open("wb") as stream:
            stream.write(fy27_docx())
        with self.assertRaisesRegex(ValueError, "word_format_unsupported"):
            word_html(path)
        html, _ = word_html(path, require_nofo_recognition=False)
        self.assertIn("Distinctive source text", html)
        with path.open("wb") as stream:
            stream.write(b"Not a Word container")
        with self.assertRaises(ValueError):
            word_html(path, require_nofo_recognition=False)

    def test_cross_candidate_body_and_repeated_fields_are_rejected(self):
        run = self.candidate()
        command = self.command(run)
        command["candidate_id"] = "other-candidate"
        with self.assertRaises(DesignRequestError):
            host.update_candidate(self.user, run.pk, command)
        command = self.command(run)
        command["reason"] = ["first", "second"]
        command["value"] = "true"
        self.assertEqual(
            self.client.post(
                reverse("design_pilot:operation", args=[run.pk]), command
            ).status_code,
            400,
        )

    def test_import_render_and_changes_never_call_pdf_or_external_cover(self):
        with (
            patch(
                "docraptor.DocApi.create_doc",
                side_effect=AssertionError("PDF forbidden"),
            ),
            patch(
                "nofos.nofo.get_image_url_from_s3",
                side_effect=AssertionError("S3 forbidden"),
            ),
        ):
            run = self.candidate()
            host.review_artifact(run)
            host.update_candidate(self.user, run.pk, self.command(run))
