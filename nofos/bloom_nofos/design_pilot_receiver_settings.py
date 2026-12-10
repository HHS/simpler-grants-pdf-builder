"""Second private SQLite instance for local import testing, never for deployment."""

from .design_pilot_settings import *  # noqa: F403

DESIGN_PILOT_ENABLED = False
DESIGN_PILOT_HANDOFF_ROLE = "receiver"
LOGIN_REDIRECT_URL = "/nofos/import"
MIDDLEWARE = [
    "nofos.design_pilot_views.LocalReceiverBoundary",
    *MIDDLEWARE[1:],  # noqa: F405
]
