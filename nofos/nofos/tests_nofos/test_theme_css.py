import re

from bs4 import BeautifulSoup
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.models import Nofo, Section, Subsection


class SharedThemeHeadingSpacingTests(SimpleTestCase):
    def test_portrait_era_byb_removes_only_its_top_padding(self):
        css_path = finders.find("theme-orientation-portrait.css")
        self.assertIsNotNone(
            css_path, "theme-orientation-portrait.css not found by staticfiles finders"
        )

        with open(css_path, encoding="utf-8") as css_file:
            css = css_file.read()

        standard_rule = re.search(r"section\.before-you-begin\s*\{([^}]*)\}", css)
        self.assertIsNotNone(standard_rule, "No portrait BYB spacing rule found")
        self.assertIn("padding-top: 150px", standard_rule.group(1))

        era_rule = re.search(r"section\.before-you-begin--era\s*\{([^}]*)\}", css)
        self.assertIsNotNone(era_rule, "No portrait eRA BYB spacing rule found")
        self.assertIn("padding-top: 0", era_rule.group(1))

    def test_h3_has_extra_space_before_following_content(self):
        css_path = finders.find("theme-base.css")
        self.assertIsNotNone(
            css_path, "theme-base.css not found by staticfiles finders"
        )

        with open(css_path, encoding="utf-8") as css_file:
            css = css_file.read()

        rule_match = re.search(r"^h3\s*\{([^}]*)\}", css, re.MULTILINE)
        self.assertIsNotNone(rule_match, "No h3 rule found")
        self.assertIn("margin-bottom: 10px", rule_match.group(1))

    def test_intro_without_tagline_has_matching_bottom_spacing(self):
        css_path = finders.find("theme-base.css")
        self.assertIsNotNone(
            css_path, "theme-base.css not found by staticfiles finders"
        )

        with open(css_path, encoding="utf-8") as css_file:
            css = css_file.read()

        rule_match = re.search(
            r"\.section--content--intro--without-tagline\s*\{([^}]*)\}", css
        )
        self.assertIsNotNone(rule_match, "No empty-tagline intro rule found")
        self.assertIn("margin-bottom: 25px", rule_match.group(1))

    def test_callout_body_heading_starts_at_the_box_padding(self):
        css_path = finders.find("theme-base.css")
        self.assertIsNotNone(
            css_path, "theme-base.css not found by staticfiles finders"
        )

        with open(css_path, encoding="utf-8") as css_file:
            css = css_file.read()

        uncommented_css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)

        def top_level_rules():
            rule_start = 0
            block_start = None
            depth = 0

            for index, char in enumerate(uncommented_css):
                if char == ";" and depth == 0:
                    rule_start = index + 1
                elif char == "{":
                    if depth == 0:
                        selector = uncommented_css[rule_start:index].strip()
                        block_start = index + 1
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        yield selector, uncommented_css[block_start:index]
                        rule_start = index + 1

        def declarations_for_selector(selector):
            for rule_selector, declarations in top_level_rules():
                selectors = {item.strip() for item in rule_selector.split(",")}
                if selector in selectors:
                    return declarations
            self.fail(f"No exact shared {selector} selector found")

        body_heading_selectors = (
            "h1:first-child",
            "h2:first-child",
            "h3:first-child",
            "h4:first-child",
            "h5:first-child",
            "h6:first-child",
            'div[role="heading"]:first-child',
        )
        icon_heading_selectors = (
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            'div[role="heading"]',
        )

        for heading_selector in body_heading_selectors:
            with self.subTest(selector=heading_selector):
                rule = declarations_for_selector(
                    f".callout-box--contents > {heading_selector}"
                )
                self.assertRegex(rule, r"(?m)^\s*margin-top:\s*0;\s*$")

        icon_prefix = (
            ".callout-box--icon .callout-box--contents > "
            'svg[aria-hidden="true"]:first-child + '
        )
        for heading_selector in icon_heading_selectors:
            with self.subTest(selector=heading_selector):
                rule = declarations_for_selector(icon_prefix + heading_selector)
                self.assertRegex(rule, r"(?m)^\s*margin-top:\s*0;\s*$")
                self.assertRegex(rule, r"(?m)^\s*align-self:\s*flex-start;\s*$")


class BasicInformationSpacingTests(TestCase):
    def setUp(self):
        BloomUser.objects.create_user(
            email="test@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        self.client.login(email="test@example.com", password="testpass123")
        self.nofo = Nofo.objects.create(
            title="Test NOFO",
            number="TEST-001",
            opdiv="Test OpDiv",
            agency="Test Agency",
            group="bloom",
        )
        section = Section.objects.create(
            nofo=self.nofo,
            name="Step 1 Review the Opportunity",
            order=1,
        )
        Subsection.objects.create(
            section=section,
            name="Basic information",
            tag="h3",
            order=1,
        )
        Subsection.objects.create(
            section=section,
            name="Important Resources",
            tag="h3",
            body="Resource details",
            order=2,
        )
        self.callout = Subsection.objects.create(
            section=section,
            name="Callout title",
            tag="h4",
            body="#### Callout body heading\n\nCallout body text.",
            callout_box=True,
            order=3,
        )
        self.icon_callout = Subsection.objects.create(
            section=section,
            name="Questions",
            tag="h4",
            body="#### Questions?\n\nContact the program team.",
            callout_box=True,
            order=4,
        )
        self.url = reverse("nofos:nofo_view", kwargs={"pk": self.nofo.pk})

    def test_empty_tagline_adds_intro_spacing_class(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'class="section--content--intro section--content--intro--without-tagline"',
        )

    def test_present_tagline_keeps_existing_intro_layout(self):
        self.nofo.tagline = "A useful tagline"
        self.nofo.save(update_fields=["tagline"])

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="section--content--intro"')
        self.assertNotContains(response, "section--content--intro--without-tagline")
        self.assertContains(response, 'class="nofo--tagline"')

    def test_callout_body_heading_is_distinct_from_the_subsection_title(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        soup = BeautifulSoup(response.content, "html.parser")
        body_heading = soup.select_one(".callout-box--contents > h4:first-child")
        callout = body_heading.find_parent(class_="callout-box")

        self.assertEqual(
            callout.find(class_="callout-box--title", recursive=False).get_text(
                strip=True
            ),
            self.callout.name,
        )
        self.assertEqual(
            body_heading.get_text(strip=True),
            "Callout body heading",
        )

    def test_icon_callout_body_heading_immediately_follows_the_icon(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        soup = BeautifulSoup(response.content, "html.parser")
        contents = next(
            content
            for content in soup.select(".callout-box--icon .callout-box--contents")
            if "Contact the program team." in content.get_text()
        )
        children = [child for child in contents.children if child.name]

        self.assertEqual(children[0].name, "svg")
        self.assertEqual(children[0].get("aria-hidden"), "true")
        self.assertEqual(children[1].name, "h4")
        self.assertEqual(children[1].get_text(strip=True), self.icon_callout.name + "?")
