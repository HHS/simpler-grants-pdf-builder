from constance import config
from django.conf import settings
from django.core.exceptions import DisallowedHost
from django.utils.functional import SimpleLazyObject

from .changelog_banner import CHANGELOG_URL, get_active_release
from .utils import is_grabzit_word_export_enabled
from .version import get_version


def design_handoff_enabled(request):
    from nofos.design_handoff_receiver import group_allows

    return config.HHS_NOFO_DESIGN_HANDOFF_ENABLED and group_allows(
        getattr(request, "user", None)
    )


def template_context(request):
    """
    Provides specific settings variables to all templates.
    Only passes the exact settings needed rather than the entire settings object.
    """
    try:
        grabzit_word_export_enabled = bool(
            request and is_grabzit_word_export_enabled(request.get_host())
        )
    except DisallowedHost:
        # Error pages also run context processors. Keep export disabled without
        # re-raising the invalid host that Django is already rejecting.
        grabzit_word_export_enabled = False

    return {
        "GITHUB_SHA": settings.GITHUB_SHA,
        "GRABZIT_WORD_EXPORT_ENABLED": grabzit_word_export_enabled,
        "DESIGN_HANDOFF_ENABLED": SimpleLazyObject(
            lambda: design_handoff_enabled(request)
        ),
        "DESIGN_PILOT_LOCAL_ASSETS_ONLY": getattr(
            settings, "DESIGN_PILOT_LOCAL_ASSETS_ONLY", False
        ),
        "DESIGN_PILOT_PDF_DISABLED": getattr(settings, "DESIGN_PILOT_HANDOFF_ROLE", "")
        in {"issuer", "receiver"},
        "VERSION": get_version(),
        # Lazy, so only templates that render the banner (base.html) read the
        # Constance settings.
        "CHANGELOG_BANNER": SimpleLazyObject(get_changelog_banner),
        # Lazy, so only templates that render the site menu read the checker
        # switches.
        "SITE_MENU": SimpleLazyObject(lambda: get_site_menu(request)),
    }


# Menu item (by key) that owns each URL namespace or root URL name.
SITE_MENU_SECTIONS = {
    "nofos": "home",
    "compare": "compare",
    "users": "account",
    "index": "home",
    "pdf_readability": "checker",
    "pdf_readability_requirements": "checker",
    "builder_metrics": "reports",
    "builder_metrics_import_errors": "reports",
    "builder_metrics_readability_pilot": "reports",
    "builder_metrics_readability_scores": "reports",
    "builder_metrics_word_downloads": "reports",
    "word_comparisons": "reports",
}

# The URL name that is each menu item's own page: aria-current="page" goes
# only on the link to the page being viewed. The account item links to the
# account page when signed in and to the login page when signed out, so its own
# page depends on who is viewing (the login page also renders signed in).
SITE_MENU_PAGES = {
    "home": {"nofo_index", "index"},
    "compare": {"compare_index"},
    "checker": {"pdf_readability"},
    "reports": {"builder_metrics"},
    "account": {"user_view"},
    "account_signed_out": {"login"},
}


def get_site_menu(request):
    """
    Returns the site menu state for includes/site_menu.html (#1453).

    - section: the menu item that owns the current page ("home", "compare",
      "checker", "reports", "account" or None). It gets the USWDS usa-current class.
    - current: the same key, but only when the page is that item's own page
      (aria-current="page").
    - checker_available: whether the Readability Checker link would open the
      checker rather than its unavailable page for this viewer.
    """
    # Imported here so the context processor doesn't import the views module
    # (and everything it pulls in) at settings load.
    from .views import checker_access

    match = getattr(request, "resolver_match", None)
    namespace = getattr(match, "namespace", "") or ""
    url_name = getattr(match, "url_name", "") or ""
    # Most NOFO routes belong to the "nofos" namespace. Prefer an explicit
    # URL-name mapping where one exists so that the Reports landing page can
    # own its menu item without changing the rest of that namespace.
    section = SITE_MENU_SECTIONS.get(url_name) or SITE_MENU_SECTIONS.get(namespace)
    user = getattr(request, "user", None)
    signed_in = bool(getattr(user, "is_authenticated", False))
    pages_key = (
        "account_signed_out" if section == "account" and not signed_in else section
    )
    current = section if url_name in SITE_MENU_PAGES.get(pages_key, ()) else None
    # Error pages for a rejected host render before AuthenticationMiddleware
    # sets request.user; leave the checker link off there.
    checker_available = False
    if user is not None:
        checker_available, _ = checker_access(request)
    return {
        "section": section,
        "current": current,
        "checker_available": checker_available,
        "reports_available": signed_in and user.has_perm("nofos.view_builder_metrics"),
    }


def get_changelog_banner():
    """
    Returns banner details while the newest CHANGELOG.md release is inside its
    business-day window and the banner is enabled, otherwise None.
    """
    if not config.CHANGELOG_BANNER_ENABLED:
        return None

    release = get_active_release(business_days=config.CHANGELOG_BANNER_BUSINESS_DAYS)
    if release is None:
        return None

    return {
        "version": release.version,
        "release_date": release.release_date,
        "url": CHANGELOG_URL,
    }
