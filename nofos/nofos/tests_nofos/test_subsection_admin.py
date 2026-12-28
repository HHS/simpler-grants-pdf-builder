from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from nofos.models import Nofo, Section, Subsection


class SubsectionAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            email="admin@example.test", password=None
        )
        nofo = Nofo.objects.create(
            title="Sample", number="TEST-001", group="bloom", opdiv="HRSA"
        )
        cls.current = Section.objects.create(
            nofo=nofo, name="Eligibility", html_id="eligibility", order=1
        )
        cls.target = Section.objects.create(
            nofo=nofo, name="Review", html_id="review", order=2
        )
        cls.item = Subsection.objects.create(
            section=cls.current, name="Documents", tag="h3", order=1
        )
        cls.url = reverse("admin:nofos_subsection_change", args=[cls.item.pk])
        cls.search = reverse("admin:autocomplete")
        cls.params = {
            "app_label": "nofos",
            "model_name": "subsection",
            "field_name": "section",
            "term": "TEST-001 Review",
        }

    def test_section_label_does_not_fetch_parent(self):
        section = Section.objects.get(pk=self.current.pk)
        with self.assertNumQueries(0):
            self.assertEqual(str(section), f"({section.nofo_id}) Eligibility")

    def test_only_current_section_loaded_then_search_and_save(self):
        self.client.force_login(self.admin)
        page = BeautifulSoup(self.client.get(self.url).content, "html.parser")
        options = page.select("#id_section option")
        self.assertEqual([o["value"] for o in options], [str(self.current.pk)])
        self.assertTrue(options[0].has_attr("selected"))

        results = self.client.get(self.search, self.params).json()["results"]
        self.assertEqual(
            results, [{"id": str(self.target.pk), "text": str(self.target)}]
        )
        response = self.client.post(
            self.url,
            {
                "section": self.target.pk,
                "name": self.item.name,
                "tag": self.item.tag,
                "order": self.item.order,
                "callout_style": self.item.callout_style,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.section_id, self.target.pk)

    def test_non_staff_cannot_open_form_or_search(self):
        editor = get_user_model().objects.create_user(
            email="editor@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.client.force_login(editor)
        for url, params in [(self.url, {}), (self.search, self.params)]:
            response = self.client.get(url, params)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse("admin:login")))
