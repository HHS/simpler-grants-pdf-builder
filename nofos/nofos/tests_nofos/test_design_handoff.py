import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

from bs4 import BeautifulSoup
from constance.test import override_config
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from users.models import BloomUser

from nofos import design_handoff
from nofos import design_pilot_host as host
from nofos.design_pilot_export import export_design, export_error_message
from nofos.models import DesignHandoffReceipt, DesignPilotCandidate, Nofo


def launcher_module():
    path = Path(__file__).resolve().parents[3] / "scripts" / "design_nofo.py"
    spec = importlib.util.spec_from_file_location("design_nofo", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def package():
    return {
        "version": 1,
        "source_revision": "1" * 64,
        "nofo": {
            "title": "Synthetic handoff",
            "number": "CDC-SYNTHETIC-001",
            "assistance_listing_number": "93.123",
            "opdiv": "CDC",
            "theme": "portrait-cdc-white",
            "cover": "nofo--cover-page--text",
            "inline_css": ".section--1 table { border-top: 3px solid #123456; }",
            "sections": [
                {
                    "name": "Program description",
                    "html_id": "program-description",
                    "order": 1,
                    "has_section_page": True,
                    "html_class": "section--tables-full-width",
                    "subsections": [
                        {
                            "name": "Criteria",
                            "html_id": "criteria",
                            "order": 1,
                            "tag": "h2",
                            "html_class": "page-break-before",
                            "callout_box": False,
                            "body": "See [criteria](#criteria).\n\n| A | B |\n| --- | --- |\n| One | Two |",
                        }
                    ],
                }
            ],
        },
    }


def v2_package():
    data = package()
    data["version"] = 2
    data["nofo"].update(
        introductory_content_mode="imported", introductory_page_family="get_started"
    )
    data["nofo"]["sections"].insert(
        0,
        {
            "name": "Before you get started",
            "order": 0,
            "role": "introduction",
            "html_id": "section--before-you-begin",
            "has_section_page": False,
            "subsections": [
                {
                    "name": "",
                    "order": 1,
                    "html_id": "intro-body",
                    "tag": "",
                    "body": "Read the registration instructions.",
                    "callout_box": False,
                },
            ],
        },
    )
    return data


@override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=True)
class DesignHandoffTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="handoff@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.user.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        self.client.force_login(self.user)
        self.url = reverse("nofos:nofo_design_handoff")

    def preview(self, data=None):
        return self.client.post(
            self.url,
            {
                "action": "preview",
                "handoff": SimpleUploadedFile(
                    "handoff.json",
                    json.dumps(data if data is not None else package()).encode(),
                ),
            },
        )

    def confirm(self, token):
        return self.client.post(self.url, {"action": "confirm", "preview_token": token})

    def start_launcher(self, fixture):
        repo = Path(__file__).resolve().parents[3]
        work = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

        def cli(*args, check=True):
            return subprocess.run(
                [sys.executable, "scripts/design_nofo.py", *args],
                cwd=repo,
                env={**os.environ, "TMPDIR": str(work)},
                capture_output=True,
                text=True,
                check=check,
                timeout=180,
            )

        start = dict(
            (key, json.loads(value))
            for key, value in (
                line.split(": ", 1)
                for line in cli("start", "--source", fixture).stdout.splitlines()
            )
        )
        run = Path(start["run"])
        self.addCleanup(cli, "stop", "--run", run, check=False)
        return cli, start, run, work

    def test_launcher_stop_uses_linux_proc_command_line_without_ps(self):
        launcher = launcher_module()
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
        launcher = launcher_module()
        root = Path("/tmp/nofo design's test")
        data = {"pid": 42, "nonce": "test-nonce"}
        marker = f"{launcher.SCRIPT} _serve {root} {data['nonce']} "
        with (
            patch.object(launcher.Path, "read_bytes", side_effect=FileNotFoundError),
            patch.object(
                launcher.subprocess,
                "run",
                return_value=type("Result", (), {"returncode": 0, "stdout": marker})(),
            ),
            patch.object(launcher.os, "kill") as kill,
        ):
            launcher.stop_run(data, root)
        kill.assert_called_once_with(data["pid"], launcher.signal.SIGTERM)

    @override_settings(DESIGN_HANDOFF_RECEIVER=("", "", ""))
    def test_launcher_transfers_native_word_numbering(self):
        cli, _, run, _ = self.start_launcher(
            "documentation/review-evidence/native-word-lists-1121/synthetic-native-lists.docx"
        )
        cli("read", "--run", run, "--out", run / "before.json")
        baseline = run / "baseline-design.json"
        before = json.loads((run / "before.json").read_text())
        result = cli(
            "export",
            "--run",
            run,
            "--revision",
            before["revision"],
            "--out",
            baseline,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        cli("stop", "--run", run)
        preview = self.client.post(
            self.url,
            {
                "action": "preview",
                "handoff": SimpleUploadedFile(baseline.name, baseline.read_bytes()),
            },
        )
        self.assertEqual(preview.status_code, 200)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(self.confirm(preview.context["token"]).status_code, 302)
        draft = Nofo.objects.get()
        original = [
            sub["body"]
            for section in before["content"]["sections"]
            for sub in section["subsections"]
            if "<ol start=" in sub["body"]
        ]
        self.assertTrue(original)
        for body in original:
            self.assertTrue(draft.sections.filter(subsections__body=body).exists())
        html = BeautifulSoup(
            self.client.get(reverse("nofos:nofo_view", args=[draft.pk])).content,
            "html.parser",
        )
        self.assertTrue(html.select("ol[start]"))

    def merged_table_word_fixture(self):
        # Add two ordinary Word features to the practice file without changing
        # the committed source. Builder, not the test, generates its body HTML.
        source = (
            Path(__file__).resolve().parents[1]
            / "fixtures/design_pilot/full_fy27_review.docx"
        )
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = root / "merged-table-and-comparison.docx"
        features = (
            b"<w:p><w:r><w:t>Enter a value &gt; 3.</w:t></w:r></w:p>"
            b'<w:tbl><w:tblGrid><w:gridCol w:w="1500"/><w:gridCol w:w="1500"/>'
            b'</w:tblGrid><w:tr><w:tc><w:tcPr><w:gridSpan w:val="2"/></w:tcPr>'
            b"<w:p><w:r><w:t>Combined heading</w:t></w:r></w:p></w:tc></w:tr>"
            b"<w:tr><w:tc><w:p><w:r><w:t>First cell</w:t></w:r></w:p></w:tc>"
            b"<w:tc><w:p><w:r><w:t>Second cell</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        )
        with (
            ZipFile(source) as original,
            ZipFile(fixture, "w", ZIP_DEFLATED) as updated,
        ):
            for entry in original.namelist():
                value = original.read(entry)
                if entry == "word/document.xml":
                    offset = value.index(
                        b"</w:p>", value.index(b"Use the table to confirm")
                    )
                    offset += len(b"</w:p>")
                    value = value[:offset] + features + value[offset:]
                updated.writestr(entry, value)
        return fixture

    @override_settings(DESIGN_HANDOFF_RECEIVER=("", "", ""))
    def test_launcher_file_opens_as_editable_draft_after_preview_stops(self):
        cli, start, run, work = self.start_launcher(self.merged_table_word_fixture())
        cli("read", "--run", run, "--out", run / "before.json")
        before = json.loads((run / "before.json").read_text())
        checklist = next(
            section
            for section in before["content"]["sections"]
            if any(s["name"] == "Application checklist" for s in section["subsections"])
        )
        baseline = run / "baseline-design.json"
        cli("export", "--run", run, "--revision", before["revision"], "--out", baseline)
        baseline_bytes = baseline.read_bytes()
        blocked = run / "blocked.json"
        blocked.write_text(
            json.dumps(
                {
                    "version": 1,
                    "expected_revision": before["revision"],
                    "changes": [
                        {
                            "operation": "set_layout_stylesheet",
                            "value": [
                                {
                                    "root": f"section--{checklist['html_id']}",
                                    "target": "td",
                                    "declarations": {"white-space": "nowrap"},
                                }
                            ],
                            "reason": "Keep the sample checklist values on one line.",
                        }
                    ],
                }
            )
        )
        blocked_preview = run / "blocked-preview.json"
        cli("preflight", "--run", run, "--proposal", blocked, "--out", blocked_preview)
        ordinary_export = json.loads(blocked_preview.read_text())["ordinary_export"]
        self.assertFalse(ordinary_export["ready"])
        self.assertIn("layout stylesheet", ordinary_export["reason"])
        blocked_result = run / "blocked-result.json"
        refusal = cli(
            "apply",
            "--run",
            run,
            "--proposal",
            blocked,
            "--preview",
            blocked_preview,
            "--out",
            blocked_result,
            "--require-exportable",
            check=False,
        )
        self.assertEqual(refusal.returncode, 1, refusal.stdout)
        self.assertIn("ordinary_export.reason", refusal.stdout)
        self.assertFalse(blocked_result.exists())
        self.assertEqual(baseline.read_bytes(), baseline_bytes)
        cli("read", "--run", run, "--out", run / "still-baseline.json")
        self.assertEqual(
            json.loads((run / "still-baseline.json").read_text())["revision"],
            before["revision"],
        )
        proposal = run / "proposal.json"
        proposal.write_text(
            json.dumps(
                {
                    "version": 1,
                    "expected_revision": before["revision"],
                    "changes": [
                        {
                            "operation": "set_table_width",
                            "section_id": checklist["id"],
                            "value": True,
                            "reason": "Make the application checklist easier to scan.",
                        }
                    ],
                }
            )
        )
        preview = run / "preview.json"
        cli("preflight", "--run", run, "--proposal", proposal, "--out", preview)
        self.assertEqual(
            json.loads(preview.read_text())["ordinary_export"], {"ready": True}
        )
        cli(
            "apply",
            "--run",
            run,
            "--proposal",
            proposal,
            "--preview",
            preview,
            "--out",
            run / "saved.json",
            "--require-exportable",
        )
        saved = json.loads((run / "saved.json").read_text())
        output = work / "application-builder-design.json"

        def export(revision, *, check=True):
            return cli(
                "export",
                "--run",
                run,
                "--revision",
                revision,
                "--out",
                output,
                check=check,
            )

        self.assertNotEqual(export(before["revision"], check=False).returncode, 0)
        self.assertFalse(output.exists())
        exported = export(saved["revision"], check=False)
        self.assertEqual(exported.returncode, 0, exported.stdout)
        self.assertIn("design file ready", exported.stdout)
        artifact = output.read_bytes()
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        self.assertNotEqual(export(saved["revision"], check=False).returncode, 0)
        self.assertEqual(output.read_bytes(), artifact)

        cli("stop", "--run", run)
        url = urlsplit(start["review_url"])
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            connection = HTTPConnection(url.hostname, url.port, timeout=1)
            try:
                connection.connect()
            except ConnectionRefusedError:
                break
            finally:
                connection.close()
            time.sleep(0.05)
        else:
            self.fail("The source preview was still running.")

        response = self.client.post(
            self.url,
            {
                "action": "preview",
                "handoff": SimpleUploadedFile(output.name, output.read_bytes()),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(self.confirm(response.context["token"]).status_code, 302)
        draft = Nofo.objects.get()
        self.assertEqual(draft.status, "draft")
        self.assertEqual(draft.group, self.user.group)
        source_bodies = [
            (s["name"], s["body"])
            for section in before["content"]["sections"]
            for s in section["subsections"]
        ]
        received_bodies = [
            (s.name, s.body)
            for section in draft.sections.order_by("order")
            for s in section.subsections.order_by("order")
        ]
        self.assertEqual(received_bodies, source_bodies)
        self.assertIn(
            host.WIDTH_CLASS, draft.sections.get(name=checklist["name"]).html_class
        )
        html = BeautifulSoup(
            self.client.get(reverse("nofos:nofo_view", args=[draft.pk])).content,
            "html.parser",
        )
        self.assertIn(
            "Combined heading",
            [cell.get_text(strip=True) for cell in html.select("[colspan='2']")],
        )
        self.assertIn("Enter a value > 3.", html.get_text())

    def test_preserves_editable_introduction_and_native_table_width_markers(self):
        data = v2_package()
        body = (
            "See [introduction](#section--before-you-begin).\n\n"
            "| A {: .w-25 } | B |\n| --- | --- |\n| One | Two |"
        )
        data["nofo"]["sections"][1]["subsections"][0]["body"] = body
        preview = self.preview(data)
        self.assertEqual(preview.status_code, 200)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(self.confirm(preview.context["token"]).status_code, 302)
        nofo = Nofo.objects.get()
        self.assertTrue(nofo.has_imported_introduction)
        self.assertTrue(nofo.has_fy27_contents)
        intro = nofo.sections.get(role="introduction")
        self.assertEqual(intro.order, 0)
        self.assertFalse(intro.has_section_page)
        self.assertEqual(nofo.sections.get(order=1).subsections.get().body, body)
        rendered = self.client.get(reverse("nofos:nofo_view", args=[nofo.pk]))
        self.assertContains(rendered, "Read the registration instructions.")
        self.assertContains(rendered, 'href="#section--before-you-begin"')
        self.assertTrue(
            BeautifulSoup(rendered.content, "html.parser").select_one("th.w-25")
        )

    def test_rejects_inconsistent_introduction_before_creating_a_draft(self):
        for change in (
            lambda document: document.update(introductory_page_family="legacy"),
            lambda document: document.update(introductory_content_mode="generated"),
            lambda document: document["sections"].pop(0),
            lambda document: document["sections"][0].update(order=2),
            lambda document: document["sections"][0].update(html_id="wrong-anchor"),
            lambda document: document["sections"][0].update(has_section_page=True),
        ):
            data = v2_package()
            change(data["nofo"])
            self.assertEqual(self.preview(data).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_table_width_markers_do_not_enable_other_markup(self):
        for body in (
            "A stray width {: .w-25 }",
            "| A {: .hidden } | B |\n| --- | --- |\n| One | Two |",
            "| A | B |\n| --- | --- |\n| One {: .w-25 } | Two |",
            "| A {: .w-25 } | B |\n| --- | --- |\n| {{ material }} | Two |",
            "| A {: .w-25 } | B |\n| --- | --- |\n| ![image](file.png) | Two |",
        ):
            with self.subTest(body=body):
                data = v2_package()
                data["nofo"]["sections"][1]["subsections"][0]["body"] = body
                self.assertEqual(self.preview(data).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_version_one_does_not_accept_version_two_width_markers(self):
        data = package()
        data["nofo"]["sections"][0]["subsections"][0][
            "body"
        ] = "| A {: .w-25 } | B |\n| --- | --- |\n| One | Two |"
        self.assertEqual(self.preview(data).status_code, 400)

    def test_confirmation_puts_identity_first_and_collapses_design_details(self):
        upload = self.client.get(self.url)
        self.assertContains(upload, "Import a Builder design file")
        self.assertContains(upload, "Continue")
        preview = self.preview()
        self.assertContains(preview, "Confirm design import")
        self.assertContains(preview, "This does not publish anything.")
        self.assertContains(preview, "without overwriting it")
        html = BeautifulSoup(preview.content, "html.parser")
        self.assertEqual(
            [label.get_text() for label in html.select("main .grid-container > dl dt")],
            ["Title", "Opportunity number", "Destination group"],
        )
        details = html.find("summary", string="Design settings and content").parent
        self.assertFalse(details.has_attr("open"))
        self.assertIn("93.123", details.get_text())
        self.assertIn("Custom CSS", details.get_text())
        self.assertIn("See [criteria](#criteria).", details.get_text())

    def test_preview_and_confirm_preserve_required_data_and_retry(self):
        preview = self.preview()
        self.assertContains(preview, "93.123")
        self.assertContains(preview, "full-width tables")
        self.assertNotContains(preview, "<style>.section--1")
        self.assertEqual(Nofo.objects.count(), 0)
        self.assertEqual(DesignHandoffReceipt.objects.count(), 0)
        token = preview.context["token"]
        result = self.confirm(token)
        created = Nofo.objects.get()
        self.assertRedirects(
            result,
            reverse("nofos:nofo_edit", args=[created.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(created.assistance_listing_number, "93.123")
        self.assertEqual(created.group, self.user.group)
        self.assertEqual(created.status, "draft")
        self.assertEqual(created.inline_css, package()["nofo"]["inline_css"])
        section = created.sections.get()
        self.assertEqual(section.html_class, "section--tables-full-width")
        sub = section.subsections.get()
        self.assertEqual(sub.html_class, "page-break-before")
        self.assertEqual(
            sub.body, package()["nofo"]["sections"][0]["subsections"][0]["body"]
        )
        self.assertEqual(DesignHandoffReceipt.objects.get().confirmed_by, self.user)
        rendered = self.client.get(reverse("nofos:nofo_view", args=[created.pk]))
        self.assertContains(rendered, package()["nofo"]["inline_css"])
        self.assertContains(rendered, 'href="#criteria"')
        self.assertContains(rendered, "<td>Two</td>", html=True)
        created.title = "Edited after import"
        created.save(update_fields=["title"])
        self.assertEqual(self.confirm(token).url, result.url)
        self.assertEqual(self.confirm(self.preview().context["token"]).url, result.url)
        created.refresh_from_db()
        self.assertEqual(created.title, "Edited after import")
        self.assertEqual(Nofo.objects.count(), 1)

    def test_replaced_preview_and_tampered_token_cannot_create(self):
        first = self.preview().context["token"]
        changed = package()
        changed["nofo"]["title"] = "Another draft"
        self.assertEqual(self.preview(changed).status_code, 200)
        self.assertEqual(self.confirm(first).status_code, 400)
        self.assertEqual(self.confirm(first + "bad").status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_cannot_confirm_after_group_or_permission_changes(self):
        token = self.preview().context["token"]
        self.user.group = "cdc"
        self.user.save(update_fields=["group"])
        self.assertEqual(self.confirm(token).status_code, 403)
        self.user.group = "bloom"
        self.user.save(update_fields=["group"])
        self.user.user_permissions.clear()
        self.assertEqual(self.confirm(token).status_code, 403)
        self.assertFalse(Nofo.objects.exists())

    def test_switch_disables_confirmation_without_restart(self):
        token = self.preview().context["token"]
        with override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=False):
            self.assertEqual(self.confirm(token).status_code, 404)
            self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(self.confirm(token).status_code, 302)

    def test_rejects_unsupported_fields_css_and_assets(self):
        for field, value in [
            ("group", "cdc"),
            ("cover_image", "image.png"),
            ("inline_css", ".section--1 table { display: none; }"),
        ]:
            with self.subTest(field=field):
                data = package()
                data["nofo"][field] = value
                self.assertEqual(self.preview(data).status_code, 400)
        data = package()
        data["nofo"]["sections"][0]["subsections"][0]["body"] = "![Example](image.png)"
        self.assertEqual(self.preview(data).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_rejects_markup_outside_the_bounded_list_and_table_format(self):
        bodies = [
            "<div>Not part of the handoff body format</div>",
            '<ol class="hidden"><li>Hidden by a style</li></ol>',
            '<ol start="2" start="3"><li>Conflicting starts</li></ol>',
            '<ol start="first"><li>Invalid start</li></ol>',
            '<ol><li value="4">Not preserved by the renderer</li></ol>',
            '<ol><li><a href="#missing">Unresolved link</a></li></ol>',
            '<table><tr><td style="color: red">Inline style</td></tr></table>',
            '<table><tr><td colspan="0">Invalid span</td></tr></table>',
            "<table><caption>Not preserved by the renderer</caption>"
            "<tr><td>Text</td></tr></table>",
            "<table><tr><td>Unclosed structures</td></tr>",
            "Notice {{ placeholder }}",
        ]
        for body in bodies:
            with self.subTest(body=body):
                data = v2_package()
                data["nofo"]["sections"][1]["subsections"][0]["body"] = body
                self.assertEqual(self.preview(data).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_failed_persistence_rolls_back_draft_and_receipt(self):
        token = self.preview().context["token"]
        with patch(
            "nofos.design_handoff._build_document",
            side_effect=ValidationError("Failed"),
        ):
            self.assertEqual(self.confirm(token).status_code, 400)
        self.assertFalse(Nofo.objects.exists())
        self.assertFalse(DesignHandoffReceipt.objects.exists())

    def test_csrf_is_required_for_preview_and_confirmation(self):
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(self.preview().status_code, 403)
        self.assertEqual(self.confirm("no-token").status_code, 403)
        self.assertFalse(Nofo.objects.exists())

    def test_expired_preview_cannot_create(self):
        token = self.preview().context["token"]
        with patch("nofos.design_handoff_views.PREVIEW_TTL_SECONDS", -1):
            self.assertEqual(self.confirm(token).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_retry_does_not_recreate_deleted_draft(self):
        token = self.preview().context["token"]
        self.assertEqual(self.confirm(token).status_code, 302)
        Nofo.objects.get().delete()
        self.assertEqual(self.confirm(token).status_code, 400)
        self.assertEqual(self.confirm(self.preview().context["token"]).status_code, 400)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(DesignHandoffReceipt.objects.count(), 1)


@override_config(
    HHS_NOFO_DESIGN_HANDOFF_ENABLED=True, HHS_NOFO_ASSISTANCE_LISTING_ENABLED=True
)
class DesignPilotDownloadTests(TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(
            override_settings(
                DEBUG=False,
                DESIGN_PILOT_ENABLED=True,
                DESIGN_PILOT_ROOT=root,
                DOCRAPTOR_API_KEY="",
            )
        )
        self.enterContext(patch.object(host, "_render_inputs", return_value="test"))
        self.owner = BloomUser.objects.create_user(
            email="pilot-owner@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.operator = BloomUser.objects.create_user(
            email="pilot-operator@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.operator.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        self.client.force_login(self.owner)
        fixture = (
            Path(__file__).resolve().parents[1] / "fixtures/design_pilot/full_fy27.docx"
        )
        response = self.client.post(
            reverse("design_pilot:index"),
            {
                "synthetic": "yes",
                "source": SimpleUploadedFile(
                    fixture.name, fixture.read_bytes(), content_type=host.WORD_TYPE
                ),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.run = DesignPilotCandidate.objects.get()
        self.revision, self.html = host.review_artifact(self.run)
        self.export_url = reverse("design_pilot:design_file", args=[self.run.pk])

    def test_owner_downloads_full_fy27_and_second_operator_imports_it(self):
        first_main = self.run.nofo.sections.get(order=1)
        changed = host.update_candidate(
            self.owner,
            self.run.pk,
            {
                "candidate_id": str(self.run.pk),
                "expected_revision": self.revision,
                "operation": "set_table_width",
                "section_id": str(first_main.pk),
                "value": True,
                "reason": "Match the reviewed funding table design.",
            },
        )
        current, html = host.review_artifact(changed)
        self.assertNotEqual(current, self.revision)
        stale = self.client.post(self.export_url, {"expected_revision": self.revision})
        self.assertEqual(stale.status_code, 409)
        response = self.client.post(self.export_url, {"expected_revision": current})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(
            response["Content-Disposition"],
            'attachment; filename="builder-design.json"',
        )
        body = response.json()
        self.assertEqual(body["source_revision"], current)
        self.assertEqual(body["version"], 2)
        self.assertNotIn("group", body["nofo"])
        destination = Client()
        destination.force_login(self.operator)
        import_url = reverse("nofos:nofo_design_handoff")
        preview = destination.post(
            import_url,
            {
                "action": "preview",
                "handoff": SimpleUploadedFile("builder-design.json", response.content),
            },
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(Nofo.objects.count(), 1)
        confirm_data = {"action": "confirm", "preview_token": preview.context["token"]}
        imported = destination.post(import_url, confirm_data)
        self.assertEqual(imported.status_code, 302)
        self.assertEqual(destination.post(import_url, confirm_data).url, imported.url)
        self.assertEqual(Nofo.objects.count(), 2)
        record = DesignHandoffReceipt.objects.get().nofo
        self.assertEqual(record.assistance_listing_number, "93.123")
        self.assertEqual(record.sections.count(), 9)
        self.assertTrue(record.has_imported_introduction)
        self.assertEqual(record.sections.get(order=1).html_class, host.WIDTH_CLASS)
        received = BeautifulSoup(
            destination.get(reverse("nofos:nofo_view", args=[record.pk])).content,
            "html.parser",
        )
        source = BeautifulSoup(html, "html.parser")
        for selector in ("section.before-you-begin--imported", "section.section table"):
            self.assertEqual(
                [e.get_text(" ", strip=True) for e in received.select(selector)],
                [e.get_text(" ", strip=True) for e in source.select(selector)],
            )
        bookmark = received.find("a", string="See the sample milestone schedule.")
        self.assertIsNotNone(received.find(id=bookmark["href"][1:]))

    def test_export_reports_size_limit_without_exposing_unclassified_validation(self):
        payload = export_design(self.owner, self.run.pk, self.revision)
        with patch.object(design_handoff, "MAX_BYTES", len(payload) - 1):
            with self.assertRaises(ValidationError) as raised:
                export_design(self.owner, self.run.pk, self.revision)
        self.assertIn("256 KB maximum", export_error_message(raised.exception))
        private = ValidationError({"body": ["private source fragment"]})
        self.assertNotIn("private source fragment", export_error_message(private))

    def test_export_requires_owner_csrf_and_current_review_revision(self):
        self.assertEqual(self.client.get(self.export_url).status_code, 405)
        self.assertEqual(
            self.client.post(
                self.export_url, {"expected_revision": "0" * 64}
            ).status_code,
            409,
        )
        self.client.force_login(self.operator)
        self.assertEqual(
            self.client.post(
                self.export_url, {"expected_revision": self.revision}
            ).status_code,
            404,
        )
        self.client.force_login(self.owner)
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(
            self.client.post(
                self.export_url, {"expected_revision": self.revision}
            ).status_code,
            403,
        )
        self.assertEqual(Nofo.objects.count(), 1)
        self.assertFalse(DesignHandoffReceipt.objects.exists())
