from django import template
from django.utils.html import format_html

from nofos.policy_language import (
    can_omit_policy_language,
    get_policy_language_export_note,
)

register = template.Library()
register.filter(can_omit_policy_language)


@register.filter(is_safe=True)
def policy_language_export_note(subsection):
    """The reviewer-facing note for a flagged subsection, as safe HTML with
    only its leading label ("Review:"/"Priority review:") bolded - the rest
    renders at normal weight, so the callout doesn't read as one solid
    block of bold text. Empty string (falsy, same as None in a template
    {% if %}) if the subsection isn't flagged - see
    get_policy_language_export_note for the status rules."""
    note = get_policy_language_export_note(subsection)
    if not note:
        return ""
    label, _, rest = note.partition(":")
    return format_html("<strong>{}:</strong>{}", label, rest)


@register.filter()
def policy_language_flag_is_prominent(subsection):
    slot = subsection.policy_language_slot
    return bool(slot and slot.flag_prominently)


@register.simple_tag
def export_basic_information(
    nofo, *, clearance_upload=False, for_readability_metrics=False
):
    """Fields printed in the copy, also used to verify duplicate source lines."""
    fields = {
        "Opdiv": nofo.opdiv,
        "Agency": nofo.agency,
        "Subagency": nofo.subagency,
        "Subagency 2": nofo.subagency2,
    }
    # Preserve the existing saved export and reader-content-v4 inputs.
    if clearance_upload:
        fields["Opportunity name"] = nofo.title
    fields["Opportunity number"] = nofo.number
    fields["Application deadline"] = nofo.application_deadline
    fields["Tagline"] = nofo.tagline
    if not for_readability_metrics:
        fields["Metadata author"] = nofo.author
        fields["Metadata subject"] = nofo.subject
        fields["Metadata keywords"] = nofo.keywords
    return {key: value for key, value in fields.items() if value or key == "Opdiv"}
