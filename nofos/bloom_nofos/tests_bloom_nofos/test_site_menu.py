"""Site menu in the Builder header (#1453)."""

from pathlib import Path

from bloom_nofos.context_processors import get_site_menu
from bloom_nofos.version import get_version
from constance.test import override_config
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import RequestFactory, TestCase
from django.urls import resolve, reverse

from nofos.models import Nofo, Section, Subsection

User = get_user_model()

PASSWORD = "testpass123"
CHECKER_ON = {
    "HHS_NOFO_PDF_METRICS_PILOT_ENABLED": False,
    "HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED": True,
}


def site_header(response):
    html = response.content.decode()
    start = html.index('<header class="usa-header usa-header--basic site-header">')
    return html[start : html.index("</header>", start)]


def menu_link(url, label, current=False, page=False):
    css = "usa-nav-link usa-current" if current else "usa-nav-link"
    aria = ' aria-current="page"' if page else ""
    return f'<a href="{url}" class="{css}"{aria}><span>{label}</span></a>'


@override_config(**CHECKER_ON)
class SiteMenuTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="menu@example.com",
            password=PASSWORD,
            group="bloom",
            force_password_reset=False,
        )
        self.nofo = Nofo.objects.create(
            title="Menu NOFO",
            short_name="menu-nofo",
            number="NOFO-MENU-001",
            opdiv="TEST",
            group="bloom",
        )
        self.section = Section.objects.create(
            nofo=self.nofo, name="Basic information", html_id="basic", order=1
        )
        self.subsection = Subsection.objects.create(
            section=self.section, name="Key facts", order=1, body="<p>x</p>", tag="h3"
        )

    def login(self, superuser=False):
        if superuser:
            self.user.is_superuser = True
            self.user.save()
        self.client.login(email=self.user.email, password=PASSWORD)

    def get(self, name, **kwargs):
        response = self.client.get(reverse(name, kwargs=kwargs or None))
        self.assertEqual(response.status_code, 200)
        return response

    def test_menu_button_panel_and_skip_link(self):
        self.login()
        response = self.get("nofos:nofo_index")
        html = response.content.decode()
        self.assertContains(
            response,
            '<button type="button" class="usa-menu-btn no-print">Menu</button>',
        )
        self.assertContains(response, 'class="usa-nav__close"')
        self.assertContains(response, '<div class="usa-overlay"></div>', html=True)
        self.assertContains(response, 'class="usa-nav no-print"')
        # The skip link is the first focusable element, before the gov banner.
        self.assertContains(
            response,
            '<a class="usa-skipnav" href="#main-content">Skip to main content</a>',
            html=True,
        )
        self.assertLess(html.index("usa-skipnav"), html.index('class="usa-banner"'))
        self.assertContains(response, '<main id="main-content">')

    def test_signed_out_menu_has_home_and_sign_in_only(self):
        response = self.get("users:login")
        self.assertContains(response, menu_link(reverse("index"), "Home"), html=True)
        self.assertContains(
            response,
            menu_link(reverse("users:login"), "Sign in", current=True, page=True),
            html=True,
        )
        for label in ("Compare", "Readability Checker", "Admin", "Account"):
            self.assertNotContains(response, f"<span>{label}</span>")

    def test_authentication_copy_uses_sign_in_and_sign_out(self):
        home = self.get("index")
        self.assertContains(home, "Sign in to access NOFOs")

        sign_in = self.get("users:login")
        self.assertContains(
            sign_in, "<title>\n  Sign in — NOFO Builder\n</title>", html=True
        )
        self.assertContains(
            sign_in, '<h1 class="font-heading-xl margin-y-0">Sign in</h1>', html=True
        )
        self.assertContains(
            sign_in,
            '<button class="usa-button margin-top-3" type="submit">Sign in</button>',
            html=True,
        )
        sign_in_with_next = self.client.get(f'{reverse("users:login")}?next=/')
        self.assertContains(sign_in_with_next, "Please sign in to see this page.")

        self.login()
        account = self.get("users:user_view")
        self.assertContains(
            account,
            '<button class="usa-button--unstyled" type="submit">Sign out</button>',
            html=True,
        )

        self.user.is_superuser = True
        self.user.save()
        User.objects.create_user(
            email="team-member@example.com",
            password=PASSWORD,
            group="bloom",
            force_password_reset=False,
        )
        team = self.get("users:user_team")
        self.assertContains(team, "Last sign-in")

    def test_signed_in_menu_items_in_order(self):
        self.login()
        html = self.get("nofos:nofo_index").content.decode()
        labels = ["Home", "Compare", "Readability Checker", "Account"]
        positions = [html.index(f"<span>{label}</span>") for label in labels]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('<span class="site-header__email">menu@example.com</span>', html)
        self.assertNotIn("<span>Admin</span>", html)

    def test_reports_link_requires_metrics_permission(self):
        self.login()
        self.assertNotContains(self.get("nofos:nofo_index"), "<span>Reports</span>")
        self.user.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        response = self.get("nofos:builder_metrics")
        self.assertContains(
            response,
            menu_link(
                reverse("nofos:builder_metrics"), "Reports", current=True, page=True
            ),
            html=True,
        )

    def test_reports_subpages_are_in_the_reports_section_not_current_page(self):
        self.user.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        factory = RequestFactory()
        for name in (
            "nofos:builder_metrics_import_errors",
            "nofos:builder_metrics_readability_pilot",
            "nofos:builder_metrics_readability_scores",
            "nofos:builder_metrics_word_downloads",
            "nofos:word_comparisons",
        ):
            with self.subTest(name=name):
                request = factory.get(reverse(name))
                request.user = self.user
                request.resolver_match = resolve(request.path)

                menu = get_site_menu(request)

                self.assertEqual(menu["section"], "reports")
                self.assertIsNone(menu["current"])

    def test_current_page_and_current_section(self):
        self.login()
        cases = [
            ("nofos:nofo_index", {}, "index", "Home", True),
            ("nofos:nofo_edit", {"pk": self.nofo.pk}, "index", "Home", False),
            ("compare:compare_index", {}, "compare:compare_index", "Compare", True),
            (
                "pdf_readability_requirements",
                {},
                "pdf_readability",
                "Readability Checker",
                False,
            ),
            ("users:user_view", {}, None, "Account", True),
        ]
        for name, kwargs, link_name, label, page in cases:
            with self.subTest(page=name):
                response = self.get(name, **kwargs)
                if link_name is None:
                    # Account also shows the signed-in email.
                    self.assertContains(
                        response,
                        f'<a href="{reverse("users:user_view")}" '
                        'class="usa-nav-link usa-current" aria-current="page">'
                        "<span>Account</span>"
                        '<span class="site-header__email">menu@example.com</span></a>',
                        html=True,
                    )
                    continue
                self.assertContains(
                    response,
                    menu_link(reverse(link_name), label, current=True, page=page),
                    html=True,
                )
                # aria-current="page" only on the exact page.
                self.assertEqual(
                    site_header(response).count('aria-current="page"'),
                    1 if page else 0,
                )

    def test_checker_link_follows_checker_access(self):
        self.login()
        link = menu_link(reverse("pdf_readability"), "Readability Checker")
        self.assertContains(self.get("nofos:nofo_index"), link, html=True)
        with override_config(HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=False):
            self.assertNotContains(
                self.get("nofos:nofo_index"), "<span>Readability Checker</span>"
            )

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_checker_link_never_shown_when_signed_out(self):
        # Even with the public checker on, the anonymous route stays out of
        # navigation (PDF_READABILITY_PILOT.md release gates).
        response = self.get("pdf_readability")
        self.assertNotContains(response, "<span>Readability Checker</span>")

    def admin_links(self, response):
        html = site_header(response)
        admin = html[html.index('id="site-menu-admin"') :]
        return admin[: admin.index("</ul>")]

    def test_superuser_admin_section_keeps_page_admin_links(self):
        self.login(superuser=True)
        subsection_page = self.get(
            "nofos:subsection_edit",
            pk=self.nofo.pk,
            section_pk=self.section.pk,
            subsection_pk=self.subsection.pk,
        )
        self.assertContains(
            subsection_page,
            '<button type="button" class="usa-accordion__button usa-nav__link" '
            'aria-expanded="false" aria-controls="site-menu-admin">'
            "<span>Admin</span></button>",
            html=True,
        )
        section_page = self.get(
            "nofos:section_detail", pk=self.nofo.pk, section_pk=self.section.pk
        )
        subsection_url = reverse(
            "admin:nofos_subsection_change", args=[self.subsection.id]
        )
        section_url = reverse("admin:nofos_section_change", args=[self.section.id])
        # The same page admin links the old header showed on each page.
        cases = [
            (subsection_page, "Subsection admin", subsection_url),
            (section_page, "Section admin", section_url),
        ]
        for response, label, url in cases:
            with self.subTest(label=label):
                links = self.admin_links(response)
                self.assertIn(f'<a href="{url}">{label}</a>', links)
                self.assertIn(
                    f'<a href="{self.nofo.get_admin_url()}">NOFO admin</a>', links
                )
                self.assertIn(
                    f'<a href="{reverse("admin:index")}">Django admin</a>', links
                )

    def test_superuser_admin_section_has_django_admin_on_any_page(self):
        self.login(superuser=True)
        response = self.get("nofos:nofo_index")
        self.assertContains(response, "<span>Admin</span>")
        self.assertContains(
            response, f'<a href="{reverse("admin:index")}">Django admin</a>', html=True
        )
        self.assertNotContains(response, "NOFO admin</a>")

    def test_contents_side_nav_hidden_while_menu_is_open(self):
        css = (Path(settings.BASE_DIR) / "bloom_nofos/static/styles.css").read_text()
        self.assertRegex(
            css,
            r"body\.usa-js-mobile-nav--active #side-nav-container\s*{\s*display:\s*none",
        )

    def test_close_button_keeps_its_focus_outline_inside_the_panel(self):
        # USWDS's -1rem right margin clips Close's focus outline at the screen edge.
        css = (Path(settings.BASE_DIR) / "bloom_nofos/static/styles.css").read_text()
        self.assertRegex(
            css, r"\.site-header \.usa-nav__close\s*{[^}]*margin-right:\s*0;"
        )

    def test_admin_icon_follows_forced_colors(self):
        # A background-image icon vanishes on a dark high-contrast background;
        # the icon is a mask filled with the text colour instead.
        css = (Path(settings.BASE_DIR) / "bloom_nofos/static/styles.css").read_text()
        icon = r"button\.usa-accordion__button::before"
        self.assertRegex(
            css, icon + r"\s*{[^}]*background-color:\s*currentColor;[^}]*mask:"
        )
        self.assertRegex(
            css,
            r"@media \(forced-colors: active\)\s*{\s*[^{]*"
            + icon
            + r"\s*{\s*background-color:\s*ButtonText;",
        )
        self.assertNotRegex(
            css, r"usa-accordion__button[^{]*{[^}]*background-image:\s*url"
        )

    def test_account_not_current_on_login_page_when_signed_in(self):
        # The login page still renders for a signed-in user. Account links to
        # the account page, so it is not the page being viewed.
        self.login()
        response = self.get("users:login")
        self.assertEqual(site_header(response).count('aria-current="page"'), 0)
        self.assertContains(
            response,
            f'<a href="{reverse("users:user_view")}" class="usa-nav-link usa-current">'
            "<span>Account</span>"
            '<span class="site-header__email">menu@example.com</span></a>',
            html=True,
        )

    def test_menu_and_backdrop_hidden_when_printing(self):
        css = (Path(settings.BASE_DIR) / "bloom_nofos/static/styles.css").read_text()
        self.assertRegex(
            css,
            r"@media print\s*{\s*\.site-header \.no-print,\s*\.usa-overlay\s*{"
            r"\s*display:\s*none !important;",
        )

    def test_account_label_and_email_are_separate_words(self):
        # Without a space, the link reads "Accountmenu@example.com" when the
        # stylesheet hasn't loaded and to screen readers.
        self.login()
        self.assertIn(
            '<span>Account</span> <span class="site-header__email">',
            site_header(self.get("nofos:nofo_index")),
        )

    def test_stylesheet_url_changes_with_each_release(self):
        # styles.css keeps the same URL across releases, so a cached copy from
        # the previous release could style the new header (#1453 follow-up).
        self.login()
        for name in ("nofos:nofo_index", "pdf_readability"):
            with self.subTest(page=name):
                self.assertContains(
                    self.get(name), f"/static/styles.css?v={get_version()}"
                )

    def test_close_icon_is_centred(self):
        # display: flex drops USWDS's text-align centring of the X.
        css = (Path(settings.BASE_DIR) / "bloom_nofos/static/styles.css").read_text()
        rule = css[css.index(".site-header .usa-nav__close {") :]
        rule = rule[: rule.index("}")]
        self.assertIn("align-items: center;", rule)
        self.assertIn("justify-content: center;", rule)

    def test_header_separator_and_menu_pointer_are_persistent(self):
        css = (Path(settings.BASE_DIR) / "bloom_nofos/static/shared.css").read_text()
        self.assertRegex(
            css, r"\.usa-header\s*{[^}]*border-bottom:\s*1px solid #dfe1e2;"
        )
        self.assertRegex(css, r"\.usa-menu-btn\s*{[^}]*cursor:\s*pointer;")
        self.assertNotIn("header + main", css)
