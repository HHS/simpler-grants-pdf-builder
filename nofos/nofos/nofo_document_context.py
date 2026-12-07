"""Document presentation context shared by HTML and PDF rendering."""

from constance import config

from . import design_cover_asset as pilot_cover
from .models import PER_NOTICE_COVER_IMAGE_THEMES
from .nofo import get_cover_image, get_step_2_section


def get_nofo_document_context(nofo):
    # The theme is formatted like "landscape-cdc-blue".
    orientation, opdiv, colour = nofo.theme.split("-")
    return {
        "nofo_theme_base": "{}-{}".format(opdiv, colour),
        "nofo_opdiv": opdiv,
        "nofo_theme_orientation": orientation,
        "nofo_cover_image": (
            ""
            if nofo.theme in PER_NOTICE_COVER_IMAGE_THEMES and not nofo.cover_image
            else get_document_cover_image(nofo)
        ),
        "step_2_section": get_step_2_section(nofo),
        "assistance_listing_on_cover_enabled": (
            config.HHS_NOFO_ASSISTANCE_LISTING_ENABLED
            and config.HHS_NOFO_ASSISTANCE_LISTING_ON_COVER_ENABLED
        ),
    }


def get_document_cover_image(nofo):
    if nofo.cover_image == pilot_cover.MARKER:
        if nofo.cover == pilot_cover.IMAGE and pilot_cover.profile_allows(
            "issuer", "receiver"
        ):
            return pilot_cover.verify_image()
        return ""
    return get_cover_image(nofo)
