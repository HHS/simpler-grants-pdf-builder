from django import forms
from martor.fields import MartorFormField
from users.models import BloomUser

from .models import (
    GROUP_DEFAULT_THEMES,
    RETIRED_THEME_CHOICES,
    STATUS_CHOICES,
    THEME_CHOICES,
    Nofo,
    Section,
    Subsection,
)
from .subsection_conflicts import version_token
from .utils import get_icon_path_choices, user_is_nih_group


def normalize_subsection_checkbox_glyphs(body):
    """Normalize U+2610 to the canonical U+25FB checkbox glyph."""
    return body.replace("☐", "◻")


def create_object_model_form(model_class):
    """
    Returns a function that builds a ModelForm for `model_class` using given field names and optional required label overrides.
    """

    def _form_factory(field_names, not_required_labels=None):
        class _ModelForm(forms.ModelForm):
            class Meta:
                model = model_class
                fields = field_names

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                for field in self.fields.values():
                    if not_required_labels and field.label in not_required_labels:
                        field.required = False
                    else:
                        field.required = True

        _ModelForm.__name__ = f"{model_class.__name__}FormFor_{'_'.join(field_names)}"
        return _ModelForm

    return _form_factory


create_nofo_form_class = create_object_model_form(Nofo)


NofoImportTitleForm = create_nofo_form_class(
    ["title", "short_name"], not_required_labels=["Short name"]
)
NofoTitleForm = create_nofo_form_class(["title"])
NofoShortNameForm = create_nofo_form_class(["short_name"])
NofoAgencyForm = create_nofo_form_class(["agency"], not_required_labels=["Agency"])
NofoApplicationDeadlineForm = create_nofo_form_class(["application_deadline"])
NofoNumberForm = create_nofo_form_class(["number"])
NofoRelatedOpportunitiesForm = create_nofo_form_class(
    ["related_opportunities"], not_required_labels=["Related opportunity numbers"]
)
NofoAssistanceListingNumberForm = create_nofo_form_class(
    ["assistance_listing_number"], not_required_labels=["Assistance listing number"]
)
NofoGroupForm = create_nofo_form_class(["group"])
NofoOpDivForm = create_nofo_form_class(["opdiv"])
NofoSubagencyForm = create_nofo_form_class(
    ["subagency"], not_required_labels=["Subagency"]
)
NofoSubagency2Form = create_nofo_form_class(
    ["subagency2"], not_required_labels=["Subagency 2"]
)
NofoTaglineForm = create_nofo_form_class(
    ["tagline"], not_required_labels=["NOFO tagline"]
)
NofoBeforeYouBeginForm = create_nofo_form_class(["before_you_begin"])


# Nofo status form: same options but with a divider inserted after "published"
class NofoStatusForm(forms.ModelForm):
    class Meta:
        model = Nofo
        fields = ["status"]

    def __init__(self, *args, **kwargs):
        super(NofoStatusForm, self).__init__(*args, **kwargs)

        # Find the index of "published" so we can insert a divider after it
        published_index = next(
            (i for i, (value, _) in enumerate(STATUS_CHOICES) if value == "published"),
            None,
        )

        if published_index is not None:
            updated_choices = STATUS_CHOICES[
                : published_index + 1
            ]  # Include "published"
            updated_choices.append(("", "──────────"))  # Add the divider
            updated_choices.extend(
                STATUS_CHOICES[published_index + 1 :]
            )  # Add the remaining items

            self.fields["status"].choices = updated_choices  # Assign modified choices


# Nofo designer form
class NofoCoachDesignerForm(forms.ModelForm):
    class Meta:
        model = Nofo
        fields = ["coach", "designer"]

    def __init__(self, *args, user=None, **kwargs):
        super(NofoCoachDesignerForm, self).__init__(*args, **kwargs)

        from .models import LEGACY_DESIGNER_CODES

        initial_choices = [("", "---------")]

        if user:
            designer_users = BloomUser.objects.filter(group=user.group, is_active=True)
            user_choices = [
                (u.full_name.strip(), u.full_name.strip())
                for u in designer_users
                if u.full_name and u.full_name.strip()
            ]
        else:
            user_choices = []

        # If the current instance has a stored value that isn't already in the list
        # (e.g. a legacy slug, an inactive user, or a renamed user), include it so
        # the existing value renders as selected and a save doesn't silently clear it.
        # raw_current is the exact stored value (no strip) so that Django's form
        # rendering can match it against self.instance.designer and show it selected —
        # even if the value contains leading/trailing whitespace from a prior admin edit.
        # Stripping is applied only when looking up the human-readable display label.
        raw_current = (self.instance.designer or "") if self.instance else ""
        known_values = {v for v, _ in user_choices}
        if raw_current and raw_current not in known_values:
            display = LEGACY_DESIGNER_CODES.get(
                raw_current.strip(), raw_current.strip()
            )
            user_choices.append((raw_current, display))

        # Always sort A–Z by display label so the list is ordered consistently
        # regardless of whether a legacy/inactive value was appended above.
        user_choices.sort(key=lambda pair: pair[1].lower())

        self.fields["designer"] = forms.ChoiceField(
            choices=initial_choices + user_choices,
            required=False,
            label="Designer",
            help_text="The designer is responsible for the layout of this NOFO.",
        )


NIH_THEME_DEFAULTS = {
    "theme": "portrait-nih-white",
    "cover": "nofo--cover-page--text",
    "icon_style": "nofo--icons--solid",
}

NIH_ALLOWED_CHOICES = {
    "theme": frozenset(["portrait-nih-white"]),
    "cover": frozenset(["nofo--cover-page--text", "nofo--cover-page--medium"]),
    "icon_style": frozenset(["nofo--icons--solid"]),
}

TEXT_AND_STANDARD_COVERS = frozenset(
    ["nofo--cover-page--text", "nofo--cover-page--medium"]
)


class NofoThemeOptionsForm(forms.ModelForm):
    class Meta:
        model = Nofo
        fields = ["theme", "cover", "icon_style", "pdf_contents_layout"]

    def __init__(self, *args, user=None, include_contents_layout=True, **kwargs):
        super(NofoThemeOptionsForm, self).__init__(*args, **kwargs)

        if include_contents_layout and self.instance.can_choose_pdf_contents_layout:
            # Accept submissions from a theme form loaded before this field
            # was enabled, without replacing a previously saved choice.
            self.fields["pdf_contents_layout"].required = False
        else:
            self.fields.pop("pdf_contents_layout")

        self.user = user
        existing_legacy_theme = None
        if self.instance and not self.instance._state.adding:
            if self.instance.theme in RETIRED_THEME_CHOICES:
                existing_legacy_theme = self.instance.theme

        selectable_theme_choices = [
            (
                value,
                (
                    RETIRED_THEME_CHOICES[value]
                    if value == existing_legacy_theme
                    else label
                ),
            )
            for value, label in THEME_CHOICES
            if value not in RETIRED_THEME_CHOICES or value == existing_legacy_theme
        ]

        group_theme = GROUP_DEFAULT_THEMES.get(self.instance.group)
        group_key = user.group.upper() if user and hasattr(user, "group") else None
        is_bloom = group_key == "BLOOM"
        if group_theme and not is_bloom:
            self.fields["theme"].choices = [
                (
                    self.instance.group.upper(),
                    [
                        (value, label)
                        for value, label in selectable_theme_choices
                        if value == group_theme
                    ],
                )
            ]
        elif user_is_nih_group(user):
            # NIH users see a restricted set of choices for all three fields.
            self.fields["theme"].choices = [
                (
                    "NIH",
                    [
                        (v, l)
                        for v, l in selectable_theme_choices
                        if v in NIH_ALLOWED_CHOICES["theme"]
                    ],
                )
            ]
            self.fields["cover"].choices = [
                (v, l)
                for v, l in Nofo.COVER_CHOICES
                if v in NIH_ALLOWED_CHOICES["cover"]
            ]
            self.fields["icon_style"].choices = [
                (v, l)
                for v, l in Nofo.ICON_STYLE_CHOICES
                if v in NIH_ALLOWED_CHOICES["icon_style"]
            ]
        else:
            # -------- Filter theme choices into optgroups by OpDiv
            theme_categories_dict = {}
            for value, label in selectable_theme_choices:
                if value in GROUP_DEFAULT_THEMES.values() and not is_bloom:
                    continue
                opdiv = label.split(" ")[0]
                theme_categories_dict.setdefault(opdiv, []).append((value, label))

            if group_key and not is_bloom and group_key in theme_categories_dict:
                theme_categories = {group_key: theme_categories_dict[group_key]}
            else:
                theme_categories = theme_categories_dict

            # Convert optgroup dict into Django-style optgroup choices
            optgroup_choices = [
                (opdiv, options) for opdiv, options in theme_categories.items()
            ]
            self.fields["theme"].choices = optgroup_choices

            # -------- Filter icon_style choices based on selected theme
            if self.instance and self.instance.theme:
                self.fields["icon_style"].choices = get_icon_path_choices(
                    self.instance.theme
                )

        # Base the restriction on the document as well as the submitted theme,
        # so staff editing HRSA records get the same server-side validation.
        selected_theme = (
            self.data.get(self.add_prefix("theme"), "") if self.is_bound else ""
        )
        active_theme = selected_theme or self.instance.theme
        restricted_theme = group_theme or (
            active_theme if active_theme in GROUP_DEFAULT_THEMES.values() else None
        )
        if restricted_theme:
            self.fields["cover"].choices = [
                (value, label)
                for value, label in Nofo.COVER_CHOICES
                if value in TEXT_AND_STANDARD_COVERS
            ]
            self.fields["icon_style"].choices = get_icon_path_choices(restricted_theme)
        if (
            not restricted_theme
            and not user_is_nih_group(user)
            and (
                "hrsa-" in self.instance.theme
                or "hrsa-" in selected_theme
                or self.instance.group == "hrsa"
            )
        ):
            legacy_cover = (
                self.instance.cover if not self.instance._state.adding else None
            )
            self.fields["cover"].choices = [
                (
                    value,
                    (
                        label
                        if value in TEXT_AND_STANDARD_COVERS
                        else f"{label} (current legacy value)"
                    ),
                )
                for value, label in Nofo.COVER_CHOICES
                if value in TEXT_AND_STANDARD_COVERS or value == legacy_cover
            ]

    def clean_pdf_contents_layout(self):
        return (
            self.cleaned_data["pdf_contents_layout"]
            or self.instance.pdf_contents_layout
        )

    def clean(self):
        cleaned_data = super().clean()
        if user_is_nih_group(self.user):
            for field, allowed in NIH_ALLOWED_CHOICES.items():
                value = cleaned_data.get(field)
                if value and value not in allowed:
                    self.add_error(
                        field,
                        forms.ValidationError(
                            "This choice is not permitted for NIH group users."
                        ),
                    )
        return cleaned_data


class NofoCoverImageForm(forms.ModelForm):
    class Meta:
        model = Nofo
        fields = ["cover_image", "cover_image_alt_text"]


# this one needs a custom field and a custom widget so don't use the factory function
class NofoMetadataForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = True

    class Meta:
        model = Nofo
        fields = ["author", "subject", "keywords"]
        help_texts = {
            "author": "Use your agency or OpDiv’s full name (and acronym in parenthesis).",
            "subject": "Use this formula: A notice of funding opportunity from the [Agency or OpDiv] to [short purpose of the NOFO].",
            "keywords": "Choose 8-10 specific terms or phrases from the NOFO. Separate by commas.",
        }
        widgets = {
            "author": forms.TextInput(),
        }


# body needs a custom field and a custom widget so don't use the factory function
NOTE_CALLOUT_BOTH_ERROR = "Choose either a callout box or a note, not both."
NOTE_CALLOUT_HEADING_ERROR = (
    "A note has no heading. Leave the subsection name and heading level blank, "
    "or add a new subsection without a heading for the note."
)


def clean_callout_style(form, cleaned_data):
    """A "Note" callout style is always a callout box without a heading."""
    style = cleaned_data.get("callout_style") or "box"
    cleaned_data["callout_style"] = style
    if style == "note":
        # The editor offers "Is callout box?" and "Is note?" as one choice.
        if form.data.get("callout_box"):
            form.add_error("callout_style", NOTE_CALLOUT_BOTH_ERROR)
        cleaned_data["callout_box"] = True
        if cleaned_data.get("name") or cleaned_data.get("tag"):
            form.add_error("callout_style", NOTE_CALLOUT_HEADING_ERROR)
    return cleaned_data


class SubsectionEditForm(forms.ModelForm):
    body = MartorFormField(required=False)
    callout_style = forms.ChoiceField(
        choices=Subsection.CALLOUT_STYLE_CHOICES, required=False
    )
    edit_version = forms.CharField(widget=forms.HiddenInput, required=False)
    recovery = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and self.instance.pk:
            self.initial["edit_version"] = version_token(self.instance)

    class Meta:
        model = Subsection
        fields = ["name", "tag", "callout_box", "callout_style", "html_class", "body"]
        widgets = {
            "name": forms.TextInput(),
        }

    def clean_body(self):
        return normalize_subsection_checkbox_glyphs(self.cleaned_data.get("body") or "")

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        tag = cleaned_data.get("tag")

        if tag and not name:
            self.add_error("name", "Subsection name can’t be empty.")

        clean_callout_style(self, cleaned_data)

        if (
            self.instance.pk
            and self.instance.section_id
            and self.instance.section.is_introduction
            and not self.instance.tag
        ):
            # Introductory prose can be a note (imports create them there),
            # but not a box callout or a heading.
            is_box = (
                cleaned_data.get("callout_box")
                and cleaned_data.get("callout_style") != "note"
            )
            if name or tag or is_box:
                raise forms.ValidationError(
                    "The introductory heading is fixed. Leave this body's title and heading level blank, and edit its content below."
                )

        return cleaned_data


class SubsectionCreateForm(forms.ModelForm):
    body = MartorFormField(required=False)
    callout_style = forms.ChoiceField(
        choices=Subsection.CALLOUT_STYLE_CHOICES, required=False
    )

    class Meta:
        model = Subsection
        fields = ["name", "tag", "callout_box", "callout_style", "body"]
        widgets = {
            "name": forms.TextInput(),
        }

    def clean_body(self):
        return normalize_subsection_checkbox_glyphs(self.cleaned_data.get("body") or "")

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        body = cleaned_data.get("body")
        tag = cleaned_data.get("tag")

        if name and not tag:
            self.add_error("tag", "Subsections with a name must have a heading level.")

        if tag and not name:
            self.add_error("name", "Subsections with a heading level must have a name.")

        clean_callout_style(self, cleaned_data)

        if not name and not body and not tag:
            raise forms.ValidationError(
                "Subsection must have either a name or content."
            )

        return cleaned_data


# Used only by NofoAddEndNotesSectionView. The Endnotes section's name and
# html_id are fixed (not user-editable) so the ".section--endnotes" CSS hook
# and the "Endnotes" import-detection convention keep working; the only
# thing a user can change is the initial subsection's content.
class EndNotesSectionCreateForm(forms.ModelForm):
    body = MartorFormField(required=False, label="Subsection content")

    class Meta:
        model = Subsection
        fields = ["body"]


# Simple form for URL input
class CheckNOFOLinkSingleForm(forms.Form):
    url = forms.URLField(
        label="Check this URL",
        max_length=2048,
        required=True,
        assume_scheme="https",
    )


# Simple form for searching for a NOFO
class NofoSearchForm(forms.Form):
    query = forms.CharField(
        label="Search NOFOs",
        required=False,
        help_text="Enter any part of a NOFO name, number, or OpDiv.",
        widget=forms.TextInput(
            attrs={
                "class": "usa-input usa-input border-2px",
            }
        ),
    )


class InsertOrderSpaceForm(forms.Form):
    section = forms.ModelChoiceField(
        queryset=Section.objects.all(), required=True, label="Section", disabled=False
    )
    order = forms.ChoiceField(choices=[], required=True, label="Insert space at order")

    def __init__(self, *args, **kwargs):
        super(InsertOrderSpaceForm, self).__init__(*args, **kwargs)

        if "initial" in kwargs:
            self.fields["section"].disabled = True

        section_id = kwargs.get("initial")["section"].id
        subsection_orders = (
            Subsection.objects.filter(section_id=section_id)
            .values_list("order", flat=True)
            .order_by("order")
        )

        choices = []

        for order in subsection_orders:
            choices.append((order, str(order)))

        self.fields["order"].choices = choices
