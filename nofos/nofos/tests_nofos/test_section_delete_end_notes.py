from datetime import date

from bs4 import BeautifulSoup
from django.test import TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.models import Nofo, Section, Subsection
from nofos.nofo import nofo_has_end_notes_section


class DeleteEndNotesTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            password=None,
            email="editor@example.com",
            group="acf",
            force_password_reset=False,
        )
        self.client.force_login(self.user)
        self.nofo = Nofo.objects.create(
            title="Example", number="TEST-001", group="acf", status="draft", opdiv="ACF"
        )
        self.main = Section.objects.create(
            nofo=self.nofo, name="Program", order=1, html_id="program"
        )
        self.notes = Section.objects.create(
            nofo=self.nofo, name="Endnotes", html_id="endnotes", order=2
        )
        args = [self.nofo.pk, self.notes.pk]
        self.detail = reverse("nofos:section_detail", args=args)
        self.url = reverse("nofos:section_delete_end_notes", args=args)
        self.add = reverse("nofos:section_add_end_notes", args=[self.nofo.pk])

    def assert_unavailable(self):
        self.assertNotContains(self.client.get(self.detail), self.url)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url).status_code, 404)
        self.assertTrue(self.nofo.sections.filter(pk=self.notes.pk).exists())

    def test_delete_and_add_again(self):
        appendix = Section.objects.create(
            nofo=self.nofo, name="Appendix", html_id="appendix", order=3
        )
        page = BeautifulSoup(self.client.get(self.detail).content, "html.parser")
        table = page.select_one("table.table--section")
        self.assertEqual(table["aria-label"], "Endnotes")
        self.assertEqual(table.caption.h2.get_text(strip=True), "Endnotes")
        self.assertEqual(table.caption.a["href"], self.url)
        self.assertEqual(
            table.caption.a.get_text(strip=True), "Delete Endnotes section"
        )
        confirmation = self.client.get(self.url)
        self.assertContains(confirmation, self.detail)
        self.assertNotContains(confirmation, "Possible endnote references found")
        self.assertTrue(nofo_has_end_notes_section(self.nofo))
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("nofos:nofo_edit", args=[self.nofo.pk]))
        self.assertContains(response, "Endnotes section deleted")
        self.assertContains(response, "You can add it again from NOFO actions.")
        self.assertContains(response, self.add)
        appendix.refresh_from_db()
        self.assertEqual(appendix.order, 2)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.post(self.add, {"body": "A citation"})
        self.assertEqual(
            list(self.nofo.sections.values_list("name", flat=True)),
            ["Program", "Endnotes", "Appendix"],
        )
        self.assertEqual(
            self.nofo.sections.get(name="Endnotes").subsections.get().body, "A citation"
        )

    def test_singular_and_plural_with_generated_ids(self):
        for name in [" EndNote ", "ENDNOTES "]:
            with self.subTest(name=name):
                self.notes.name = name
                self.notes.html_id = "2--generated"
                self.notes.save()
                self.assertContains(self.client.get(self.detail), self.url)
                self.assertTrue(nofo_has_end_notes_section(self.nofo))
                self.client.post(self.add, {"body": "Duplicate"})
                self.assertEqual(self.nofo.sections.count(), 2)

    def test_other_headings_even_with_reserved_id(self):
        for name in [
            "Appendix",
            "Footnotes",
            "End notes",
            "Endnotes and sources",
            "Endnotes:",
        ]:
            with self.subTest(name=name):
                self.notes.name = name
                self.notes.save()
                self.assert_unavailable()

    def test_recheck_after_another_editor_adds_even_a_blank_subsection(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        sub = Subsection.objects.create(section=self.notes, order=1, body="")
        self.assert_unavailable()
        sub.refresh_from_db()

    def test_status_and_archive_rechecked(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.nofo.status = "active"
        self.nofo.save()
        self.assert_unavailable()
        self.user.group = "bloom"
        self.user.save()
        self.nofo.status = "draft"
        self.nofo.archived = date.today()
        self.nofo.save()
        self.assert_unavailable()

    def test_wrong_parent_and_group(self):
        other = Nofo.objects.create(
            title="Other", number="TEST-002", group="acf", opdiv="ACF"
        )
        wrong = reverse(
            "nofos:section_delete_end_notes", args=[other.pk, self.notes.pk]
        )
        self.assertEqual(self.client.post(wrong).status_code, 404)
        self.user.group = "hrsa"
        self.user.save()
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url).status_code, 403)
        self.notes.refresh_from_db()

    def test_warning_uses_current_body_and_does_not_block_or_rewrite(self):
        sub = Subsection.objects.create(section=self.main, order=1, body="See [1].")
        warning = "Possible endnote references found"
        self.assertNotContains(self.client.get(self.url), warning)
        for body in [
            "Claim<sup>1</sup>.",
            'Claim<a href="#endnote-1">[1]</a>.',
            "First [1]. Second [2].",
        ]:
            with self.subTest(body=body):
                sub.body = body
                sub.save()
                self.assertContains(self.client.get(self.url), warning)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.assertFalse(nofo_has_end_notes_section(self.nofo))
        sub.refresh_from_db()
        self.assertEqual(sub.body, "First [1]. Second [2].")
