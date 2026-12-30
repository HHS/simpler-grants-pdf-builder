from types import SimpleNamespace

from bs4 import BeautifulSoup
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from nofos.templatetags.utils import is_floating_callout_box


class CalloutBoxContactIconTests(SimpleTestCase):
    def render_callout(self, body, *, name="", icon_style="", break_colons=None):
        return render_to_string(
            "includes/callout_box.html",
            {
                "subsection": {
                    "body": body,
                    "name": name,
                    "tag": "h4",
                    "html_id": "help",
                    "html_class": "",
                },
                "nofo": {"icon_style": icon_style},
                **({"break_colons": break_colons} if break_colons is not None else {}),
            },
        )

    def assert_contact_icon(self, html, *, thin=False):
        self.assertIn("callout-box--questions", html)
        contact_icon = 'stroke-width=".5"' if thin else 'stroke-width="2"'
        self.assertIn(contact_icon, html)
        self.assertLess(html.index("<svg"), html.index("<p>"))

    def test_inline_help_directing_to_contacts_and_support_gets_icon(self):
        examples = (
            "Need help? See Contacts and Support.",
            "**Need help?** Visit [Contacts and Support](#contacts-and-support).",
            "Need any help? Please refer to the Contact and Support section.",
        )
        for body in examples:
            with self.subTest(body=body):
                self.assert_contact_icon(self.render_callout(body))

        html = self.render_callout(examples[1], icon_style="thin", break_colons=False)
        self.assert_contact_icon(html, thin=True)
        self.assertIn('href="#contacts-and-support"', html)

    def test_similar_wording_does_not_get_icon(self):
        examples = (
            ("Need help? Visit Grants.gov.", ""),
            ("Need help? Email the Contacts and Support team.", ""),
            ("See Contacts and Support.", "Need help?"),
            ("Send us an email.", "Questions?"),
            ("See [our guide](#contacts-and-support) if you need help.", ""),
        )
        for body, name in examples:
            with self.subTest(body=body, name=name):
                html = self.render_callout(body, name=name)
                self.assertNotIn("callout-box--questions", html)
                self.assertNotIn("<svg", html)

    def test_existing_questions_and_adobe_icons(self):
        self.assert_contact_icon(self.render_callout("Have questions? Contact us."))
        html = self.render_callout("Download Adobe Reader.")
        self.assertIn("callout-box--keyboard", html)
        self.assertIn("<svg", html)

    def test_new_rule_applies_to_inline_callouts(self):
        html = self.render_callout(
            "Need help? See Contacts and Support.", break_colons=True
        )
        self.assertNotIn("<svg", html)

    def test_contact_question_is_a_heading_in_the_sidebar(self):
        for question in (
            "Have questions?",
            "Have a question?",
            "Need help?",
            "Need assistance?",
            "Questions?",
        ):
            with self.subTest(question=question):
                body = f"**{question}** Go to [Contacts and Support](#contacts-and-support)."
                sub = SimpleNamespace(body=body, name="", callout_box=True)
                self.assertTrue(is_floating_callout_box(sub))
                html = self.render_callout(body, break_colons=True)
                self.assert_contact_icon(html)
                soup = BeautifulSoup(html, "html.parser")
                self.assertEqual([h.text for h in soup.find_all("h4")], [question])
                self.assertEqual(soup.get_text().count(question), 1)
                self.assertEqual(
                    soup.h4.find_next_sibling("p").a["href"], "#contacts-and-support"
                )
                self.assertFalse(soup.select("[tabindex]"))
                self.assertEqual(sub.body, body)

    def test_heading_requires_an_unnamed_sidebar_contact_referral(self):
        referral = (
            "**Need assistance?** See [Contacts and Support](#contacts-and-support)."
        )
        for body in (
            "Need assistance? Go to [Contacts](#contacts-and-support).",
            "**Need assistance?** See [another section](#key-facts).",
            "**Need assistance?** See [our site](https://example.org/#contacts-and-support).",
            "**Reminder** See [Contacts](#contacts-and-support).",
            "Read this. " + referral,
        ):
            with self.subTest(body=body):
                self.assertFalse(
                    is_floating_callout_box(
                        SimpleNamespace(body=body, name="", callout_box=True)
                    )
                )
                self.assertNotIn("<h4", self.render_callout(body, break_colons=True))
        self.assertNotIn("<h4", self.render_callout(referral, break_colons=False))
        named = BeautifulSoup(
            self.render_callout(referral, name="Existing title", break_colons=True),
            "html.parser",
        )
        self.assertEqual([h.text for h in named.find_all("h4")], ["Existing title"])
        self.assertFalse(
            is_floating_callout_box(
                SimpleNamespace(
                    body=referral, name="", callout_box=True, callout_style="note"
                )
            )
        )

    def test_numbered_contact_target_and_thin_icon(self):
        html = self.render_callout(
            "**Have a question?** See [Contacts](#37--contacts-and-support).",
            break_colons=True,
            icon_style="thin",
        )
        self.assert_contact_icon(html, thin=True)
        self.assertIn("<h4>Have a question?</h4>", html)
        self.assertIn('href="#37--contacts-and-support"', html)
