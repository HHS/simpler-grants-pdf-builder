"""
URL configuration for bloom_nofos project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path, re_path
from django.views.generic.base import RedirectView

from nofos.api.api import api, health_api

from . import views

handler404 = views.page_not_found
handler500 = views.server_error


favicon_view = RedirectView.as_view(url="/static/favicon/favicon.ico", permanent=True)

admin.site.site_header = "NOFO Builder admin area"  # default: "Django Administration"
admin.site.index_title = "Dashboard"  # default: "Site administration"
admin.site.site_title = "NOFO Builder admin area"  # default: "Django site admin"

app_name = "bloom_nofos"
urlpatterns = [
    path("design-pilot/", include("nofos.design_pilot_urls")),
    re_path(
        r"^robots.txt",
        lambda x: HttpResponse("User-Agent: *\nDisallow: /", content_type="text/plain"),
        name="robots_file",
    ),
    re_path(r"^favicon\.ico$", favicon_view),
    path("martor/", include("martor.urls")),
    # The signed-in checker moved to /readability-checker/ (#1367). These sit
    # outside nofos.urls so signed-out visitors aren't sent to login first.
    path("nofos/readability-checker/", views.retired_checker_redirect),
    path("nofos/readability/", views.retired_checker_redirect),
    path("nofos/", include("nofos.urls")),
    path("compare/", include("compare.urls")),
    path("composer/", include("composer.urls")),
    path("users/", include("users.urls")),
    path("uploads/", include("uploads.urls")),
    path("admin/", admin.site.urls),
    path("readability-checker/", views.pdf_readability, name="pdf_readability"),
    path(
        "readability-checker/document-requirements/",
        views.pdf_readability_requirements,
        name="pdf_readability_requirements",
    ),
    path(
        "readability-checker/export-word/",
        views.pdf_readability_word_export,
        name="pdf_readability_word_export",
    ),
    path(
        "readability/",
        views.readability_redirect,
        {"route_name": "pdf_readability"},
    ),
    path("", views.index, name="index"),
    path("404/", views.page_not_found),
    path("", health_api.urls),  # Mount health check at root
    path("api/", api.urls),  # Mount main API under /api/
]
