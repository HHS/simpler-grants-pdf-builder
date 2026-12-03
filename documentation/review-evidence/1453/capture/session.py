import json

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client

from nofos.models import Nofo

out = {"cookie": settings.SESSION_COOKIE_NAME}
for email in ("editor@example.com", "admin@example.com"):
    c = Client()
    c.force_login(get_user_model().objects.get(email=email))
    out[email] = c.cookies[settings.SESSION_COOKIE_NAME].value
n = Nofo.objects.get(number="NOFO-SYNTH-001")
s = n.sections.order_by("order").first()
ss = s.subsections.first()
out["nofo"], out["section"], out["subsection"] = str(n.pk), str(s.pk), str(ss.pk)
print("JSON" + json.dumps(out))
