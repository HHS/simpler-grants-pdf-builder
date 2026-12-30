from bs4 import BeautifulSoup
from django import template
from django.utils.safestring import mark_safe

from .utils import classify_contact_callout, wrap_text_before_colon_in_strong

register = template.Library()


@register.simple_tag
def contact_callout(markdown_body, rendered_body, name, sidebar=False):
    return classify_contact_callout(markdown_body, name, sidebar, rendered_body)


@register.filter()
def callout_box_contents(html_string):
    soup = BeautifulSoup(html_string, "html.parser")
    for paragraph in soup.find_all("p"):
        text = paragraph.get_text()
        if ":" in text:
            wrap_text_before_colon_in_strong(paragraph, soup)

    return mark_safe(str(soup))
