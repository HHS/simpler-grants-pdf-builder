import uuid

import cssutils
from bloom_nofos.middleware import get_current_user
from bs4 import BeautifulSoup
from constance import config
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models, transaction
from django.forms import ValidationError
from django.urls import reverse
from django.utils import timezone
from django.utils.dateformat import format
from martor.models import MartorField
from martor.utils import markdownify

from .utils import add_html_id_to_subsection

BYB_CHOICES = [
    ("full", "Full BYB page"),
    ("hrsa", "HRSA BYB page"),
    ("era", "BYB page with eRA"),
    ("sole_source", "Sole Source Justification"),
    ("none", "No BYB page"),
]

COACH_CHOICES = [
    ("ashley", "Ashley"),
    ("jennifer", "Jennifer"),
    ("julie", "Julie H"),
    ("laura", "Laura W"),
    ("moira", "Moira"),
    ("sara_d", "Sara D"),
    ("sara_t", "Sara T"),
]


# Maps every slug value that was ever stored in the designer field (under the old
# DESIGNER_CHOICES scheme) to a human-readable label.  New records store the user's
# full_name directly, so any value NOT present here is returned as-is.
LEGACY_DESIGNER_CODES = {
    # pre-slug era (migrated to bloom-* in 0069)
    "adam": "Adam",
    "emily": "Emily",
    "kevin": "Kevin",
    "yasmine": "Yasmine",
    # bloom slugs
    "bloom-abbey": "Abbey",
    "bloom-adam": "Adam",
    "bloom-andrea-c": "Andrea C",
    "bloom-ben-b": "Ben B",
    "bloom-emily": "Emily",
    "bloom-emily-b": "Emily B",
    "bloom-emily-i": "Emily I",
    "bloom-jackie": "Jackie",
    "bloom-jana": "Jana",
    "bloom-kevin": "Kevin",
    "bloom-yasmine": "Yasmine",
    # hrsa slugs
    "hrsa-betty": "Betty",
    "hrsa-doretha": "Doretha",
    "hrsa-dvora": "Dvora",
    "hrsa-ericka": "Ericka",
    "hrsa-gwen": "Gwen",
    "hrsa-jene": "Jene",
    "hrsa-jennifer": "Jennifer",
    "hrsa-kerry": "Kerry",
    "hrsa-kieumy": "KieuMy",
    "hrsa-lynda": "Lynda",
    "hrsa-marco": "Marco",
    "hrsa-randy": "Randy",
    "hrsa-shonda": "Shonda",
    "hrsa-stephanie": "Stephanie V",
}


STATUS_CHOICES = [
    ("draft", "Draft"),
    ("active", "Active"),
    ("ready-for-qa", "Ready for QA"),
    ("review", "In review"),
    ("doge", "Dep Sec"),
    ("published", "Published"),
    ("paused", "Paused"),
    ("cancelled", "Cancelled"),
]


GROUP_DEFAULT_THEMES = {
    "fda": "portrait-fda-blue",
    "oash": "portrait-oash-navy",
    "onc": "portrait-onc-navy",
}

PER_NOTICE_COVER_IMAGE_THEMES = {
    GROUP_DEFAULT_THEMES["fda"],
    GROUP_DEFAULT_THEMES["oash"],
}

THEME_CHOICES = [
    ("landscape-cdc-blue", "CDC Landscape (Default)"),
    ("landscape-cdc-white", "CDC Landscape (Light)"),
    ("portrait-cdc-ncipc1", "CDC Portrait (NCIPC Blue)"),
    ("portrait-cdc-ncipc2", "CDC Portrait (NCIPC Teal)"),
    ("portrait-cdc-dghp", "CDC Portrait (DGHP)"),
    ("portrait-cdc-dhp", "CDC Portrait (DHP)"),
    ("portrait-cdc-iod", "CDC Portrait (IOD)"),
    ("portrait-cdc-orr", "CDC Portrait (ORR)"),
    ("portrait-cdc-blue", "CDC Portrait (Default)"),
    ("portrait-cdc-white", "CDC Portrait (Light)"),
    ("portrait-acf-white", "ACF (Light)"),
    ("portrait-acl-white", "ACL (Default)"),
    ("portrait-aspr-white", "ASPR (Light)"),
    ("portrait-cms-blue", "CMS (Default)"),
    ("portrait-cms-white", "CMS (Light)"),
    ("portrait-fda-blue", "FDA"),
    ("portrait-hrsa-blue", "HRSA (Default)"),
    ("portrait-hrsa-white", "HRSA (Light)"),
    ("portrait-ihs-white", "IHS (Light)"),
    ("portrait-samhsa-white", "SAMHSA (Light)"),
    ("portrait-nih-white", "NIH (Light)"),
    ("portrait-oash-navy", "OASH"),
    ("portrait-onc-navy", "ONC"),
]


# Keep legacy theme values valid on stored NOFOs, but do not offer them for new selection.
RETIRED_THEME_CHOICES = {
    "portrait-hrsa-blue": "HRSA (Default, legacy)",
    "landscape-cdc-blue": "CDC Landscape (Default, legacy)",
    "landscape-cdc-white": "CDC Landscape (Light, legacy)",
}


class BaseNofo(models.Model):
    class Meta:
        abstract = True
        ordering = ["-updated"]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    filename = models.CharField(
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        null=True,
        help_text="The filename used to import this document. If re-imported, this value is the most recent filename.",
    )

    group = models.CharField(
        max_length=16,
        validators=[MaxLengthValidator(16)],
        choices=settings.GROUP_CHOICES,
        blank=False,
        default="bloom",
        help_text="The OpDiv group for this document. The group controls access to a document. The 'Bloomworks' group hides documents from OpDiv users.",
    )

    opdiv = models.CharField(
        "Operating Division",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=False,
        help_text="The HHS operating division (eg, HRSA, CDC)",
    )

    status = models.CharField(
        max_length=32,
        validators=[MaxLengthValidator(32)],
        choices=STATUS_CHOICES,
        blank=False,
        default="draft",
        help_text="The status of this document in the NOFO Builder.",
    )

    archived = models.DateField(
        null=True,
        blank=True,
        default=None,
        help_text="Archived documents are soft-deleted: they are not visible in the UI but can be recovered by superusers.",
    )

    successor = models.ForeignKey(
        "self",  # self-referential foreign key
        on_delete=models.CASCADE,  # If a NOFO is deleted, also delete history
        null=True,
        blank=True,
        related_name="ancestors",
    )

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now_add=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="The last logged-in user who modified this document.",
    )

    @property
    def is_nofo(self):
        return isinstance(self, Nofo)

    @property
    def created_display(self):
        # Timezone-aware conversion
        created_localtime = timezone.localtime(self.created)

        today = timezone.localtime().date()
        created_date = created_localtime.date()

        if created_date != today:
            return format(created_localtime, "M j")

        return (
            f"{format(created_localtime, 'M j')}, {format(created_localtime, 'g:i A')}"
        )

    @property
    def updated_display(self):
        # Timezone-aware conversion
        updated_localtime = timezone.localtime(self.updated)

        today = timezone.localtime().date()
        updated_date = updated_localtime.date()

        if updated_date != today:
            return format(updated_localtime, "M j")

        return (
            f"{format(updated_localtime, 'M j')}, {format(updated_localtime, 'g:i A')}"
        )

    @property
    def updated_by_display(self):
        """Get a name for display of the BaseNofo.updated_by User object"""
        user = self.updated_by
        if not user:
            return ""

        return getattr(user, "full_name", None) or getattr(user, "email", None)

    def __str__(self):
        return "({}) {}".format(self.id, self.title or "Untitled")

    def get_first_subsection(self):
        return (
            self.sections.order_by("order")
            .first()
            .subsections.order_by("order")
            .first()
        )

    def save(self, *args, **kwargs):
        if self.pk and self.__class__.objects.filter(pk=self.pk).exists():
            # If the instance already exists, check if any field other than 'status' has changed
            original_document = self.__class__.objects.get(pk=self.pk)
            for field in self._meta.fields:
                if field.name != "status" and getattr(
                    original_document, field.name
                ) != getattr(self, field.name):
                    # A field other than 'status' has changed, update the 'updated' field
                    self.updated = timezone.now()
                    user = get_current_user()
                    self.updated_by = user if (user and user.is_authenticated) else None
                    break

        else:
            # If it's a new instance, set the 'updated' field to the current time
            self.updated = timezone.now()
            user = get_current_user()
            self.updated_by = user if (user and user.is_authenticated) else None

        # Call the clean method for validation
        self.full_clean()
        super().save(*args, **kwargs)

    def touch_updated(self):
        """
        Atomically update `updated` (and `updated_by`, if present) without
        calling save(), to avoid recursion or expensive validation.
        """
        user = get_current_user()
        updates = {"updated": timezone.now()}
        if user and user.is_authenticated:
            updates["updated_by"] = user
        else:
            # If you prefer to *not* clear when no user, comment this out
            updates["updated_by"] = None

        self.__class__.objects.filter(pk=self.pk).update(**updates)


class Nofo(BaseNofo):
    class Meta:
        verbose_name = "NOFO"
        verbose_name_plural = "NOFOs"
        permissions = [
            (
                "view_builder_metrics",
                "Can view NOFO Builder usage & quality metrics",
            ),
            ("import_design_handoff", "Can import reviewed NOFO design handoffs"),
        ]

    title = models.TextField(
        "NOFO title",
        max_length=250,
        validators=[MaxLengthValidator(250)],
        blank=True,
        help_text="The official name for this NOFO. It will be public when the NOFO is published.",
    )

    short_name = models.CharField(
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        help_text="A name that makes it easier to find this NOFO in a list. It won’t be public.",
    )

    number = models.CharField(
        "Opportunity number",
        max_length=200,
        validators=[MaxLengthValidator(200)],
        blank=True,
        help_text="The official opportunity number for this NOFO.",
    )

    related_opportunities = models.TextField(
        "Related opportunity numbers",
        blank=True,
        help_text="Related opportunity numbers or titles shown with this NOFO on the cover page.",
    )

    # Existing records are backfilled as False by the migration. New records
    # receive the model default and can optionally provide this cover metadata.
    related_opportunities_enabled = models.BooleanField(default=True)

    assistance_listing_number = models.CharField(
        "Assistance listing number",
        max_length=6,
        validators=[MaxLengthValidator(6)],
        blank=True,
        help_text="The CFDA number for this NOFO, as it appears in SAM.gov (eg, 93.884).",
    )

    agency = models.CharField(
        "Agency",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        help_text="The agency within the operating division (eg, Bureau of Health Workforce)",
    )

    subagency = models.CharField(
        "Subagency",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        help_text="The subagency within the agency (eg, Division of Medicine and Dentistry)",
    )

    subagency2 = models.CharField(
        "Subagency 2",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        null=True,
        help_text="Another subagency within the agency (eg, Division of Medicine and Dentistry) collaborating on this NOFO",
    )

    application_deadline = models.CharField(
        "Application deadline",
        max_length=200,
        validators=[MaxLengthValidator(200)],
        blank=True,
        help_text="The date that applications for this NOFO must be submitted.",
    )

    tagline = models.TextField(
        "NOFO tagline",
        blank=True,
        help_text="A short sentence that outlines the high-level goal of this NOFO.",
    )

    author = models.TextField(
        "NOFO author",
        blank=True,
        help_text="The author of this NOFO.",
    )

    subject = models.TextField(
        "NOFO subject",
        blank=True,
        help_text="The subject of this NOFO.",
    )

    keywords = models.TextField(
        "NOFO keywords",
        blank=True,
        help_text="Keywords for this NOFO.",
    )

    theme = models.CharField(
        max_length=32,
        validators=[MaxLengthValidator(32)],
        choices=THEME_CHOICES,
        blank=False,
        default="portrait-nih-white",
        help_text="The theme sets the orientation and colour pallete for this NOFO.",
    )

    COVER_CHOICES = [
        ("nofo--cover-page--hero", "Full coverage with image"),
        ("nofo--cover-page--medium", "Standard image"),
        ("nofo--cover-page--text", "Text only"),
    ]

    cover = models.CharField(
        max_length=32,
        validators=[MaxLengthValidator(32)],
        choices=COVER_CHOICES,
        blank=False,
        default="nofo--cover-page--medium",
        help_text="The cover style for the NOFO.",
    )

    cover_image = models.CharField(
        "Cover image",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        default="",
        help_text="Optional URL or path to the cover image.",
    )

    cover_image_alt_text = models.CharField(
        "Cover image alt text",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
        default="",
        help_text="Alternative text for the cover image.",
    )

    ICON_STYLE_CHOICES = [
        ("nofo--icons--border", "(Filled) Color background, white icon, white outline"),
        (
            "nofo--icons--solid",
            "(Outlined) White background, color icon, color outline",
        ),
        (
            "nofo--icons--thin",
            "(Thin) Thin icons with white background, color icon, color outline",
        ),
    ]

    icon_style = models.CharField(
        max_length=32,
        validators=[MaxLengthValidator(32)],
        choices=ICON_STYLE_CHOICES,
        blank=False,
        default="nofo--icons--border",
        help_text="Defines the icon style on section cover pages.",
    )

    class PdfContentsLayout(models.TextChoices):
        COLUMNS = "columns", "Two columns"
        SINGLE = "single", "Single column"

    pdf_contents_layout = models.CharField(
        "PDF Contents layout",
        max_length=7,
        choices=PdfContentsLayout.choices,
        default=PdfContentsLayout.COLUMNS,
        help_text="Applies to portrait PDFs only. Choose Single column if long Contents entries are hard to follow in two columns.",
    )

    coach = models.CharField(
        max_length=16,
        validators=[MaxLengthValidator(16)],
        choices=COACH_CHOICES,
        blank=True,
        help_text="The coach has the primary responsibility for editing this NOFO.",
    )

    designer = models.CharField(
        max_length=200,
        validators=[MaxLengthValidator(200)],
        blank=True,
        help_text="The designer is responsible for the layout of this NOFO.",
    )

    modifications = models.DateField(
        null=True,
        blank=True,
        default=None,
        help_text="If this NOFO has post-publishing modifications. Adds a message to the cover page and a “Modifications” section to the end of the NOFO.",
    )

    inline_css = models.TextField(
        "Inline CSS",
        blank=True,
        null=True,
        help_text="Extra CSS to include for this specific NOFO.",
    )

    before_you_begin = models.CharField(
        "Before You Begin page",
        max_length=20,
        choices=BYB_CHOICES,
        default="full",
        help_text=(
            "Controls how the 'Before you begin' page is presented. Choices are 'Full', 'HRSA BYB page', 'BYB page with eRA', 'Sole Source' (for 1 applicant), and 'None'."
        ),
    )

    introductory_page_family = models.CharField(
        max_length=20,
        choices=[
            ("", "Legacy (not identified by an import)"),
            ("legacy", "Before you begin"),
            ("get_started", "Before you get started"),
        ],
        default="",
        blank=True,
        editable=False,
    )

    introductory_content_mode = models.CharField(
        max_length=20,
        choices=[
            ("generated", "Generated template"),
            ("imported", "Editable imported content"),
        ],
        default="generated",
        editable=False,
    )

    @property
    def has_imported_introduction(self):
        return self.introductory_content_mode == "imported"

    @property
    def has_fy27_contents(self):
        return self.introductory_page_family == "get_started"

    @property
    def can_choose_pdf_contents_layout(self):
        return self.has_fy27_contents and config.HHS_NOFO_FY27_PDF_CONTENTS_ENABLED

    def get_first_subsection(self):
        section = self.sections.exclude(role="introduction").order_by("order").first()
        return section.subsections.order_by("order").first() if section else None

    @property
    def introductory_page_title(self):
        return (
            "Before you get started"
            if self.has_imported_introduction
            or self.introductory_page_family == "get_started"
            else "Before you begin"
        )

    @property
    def designer_display(self):
        """Human-readable designer label.

        Returns the label from LEGACY_DESIGNER_CODES for values stored under the old
        slug scheme (e.g. 'bloom-adam', 'hrsa-betty').  For new records that store a
        full name directly the stored value is returned unchanged.
        """
        return LEGACY_DESIGNER_CODES.get(self.designer, self.designer)

    def __str__(self):
        return "({}) {}".format(self.id, self.title or self.short_name)

    def get_admin_url(self):
        """
        Returns the admin URL for this NOFO.
        """
        return reverse("admin:nofos_nofo_change", args=(self.id,))

    def get_absolute_url(self):
        """
        Returns the main edit view for this NOFO.
        """
        return reverse("nofos:nofo_edit", args=(self.id,))

    def clean(self):
        super().clean()
        errors = {}

        # Validate title or number is present and not just whitespace
        title_empty = not self.title or not self.title.strip()
        number_empty = not self.number or not self.number.strip()

        if title_empty and number_empty:
            errors["title"] = (
                "Either title or number must be provided and cannot be empty"
            )
            errors["number"] = (
                "Either title or number must be provided and cannot be empty"
            )

        if errors:
            raise ValidationError(errors)

        if self.inline_css:
            # Parse the CSS to check for errors
            parser = cssutils.CSSParser(raiseExceptions=True)
            try:
                parser.parseString(self.inline_css)
            except Exception as e:
                raise ValidationError("Invalid CSS: {}".format(e))


class DesignHandoffReceipt(models.Model):
    """Keep confirmation idempotent without retaining the uploaded document."""

    destination_group = models.CharField(max_length=16)
    digest = models.CharField(max_length=64)
    source_revision = models.CharField(max_length=64)
    seal_id = models.UUIDField(null=True, unique=True, editable=False)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    confirmed_at = models.DateTimeField(auto_now_add=True)
    nofo = models.ForeignKey(Nofo, null=True, on_delete=models.SET_NULL)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["destination_group", "digest"], name="unique_design_handoff"
            ),
        ]


class BaseSection(models.Model):
    class Meta:
        abstract = True

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    name = models.TextField(
        "Section name",
        max_length=250,
        validators=[MaxLengthValidator(250)],
    )
    html_id = models.CharField(max_length=511, validators=[MaxLengthValidator(511)])
    order = models.IntegerField(null=True)

    has_section_page = models.BooleanField(
        "Has section page?",
        default=True,
        help_text="If true, this section will have its own page and icon in the ToC.",
    )

    html_class = models.CharField(
        "HTML class attribute",
        max_length=1023,
        validators=[MaxLengthValidator(1023)],
        blank=True,
        default="",
    )

    def __str__(self):
        return "({}) {}".format(self.document_id or "999", self.name)

    def get_previous_section(self):
        return (
            self.get_sibling_queryset()
            .filter(order__lt=self.order)
            .order_by("-order")
            .first()
        )

    def get_next_section(self):
        return (
            self.get_sibling_queryset()
            .filter(order__gt=self.order)
            .order_by("order")
            .first()
        )

    def insert_order_space(self, insert_at_order):
        """
        Inserts an empty space in the ordering of Subsection instances within a Section.
        All Subsection instances with an order greater than or equal to `insert_at_order`
        will have their order incremented by 1, making room for a new instance at `insert_at_order`.

        :param section_id: ID of the Section in which to insert the space.
        :param insert_at_order: The order number at which to insert the space.
        """
        with transaction.atomic():
            # Fetch the Subsections to be updated, in reverse order
            subsections_to_update = (
                self.get_subsection_model()
                .objects.filter(section_id=self.id, order__gte=insert_at_order)
                .order_by("-order")
            )

            # Increment their order by 1
            for subsection in subsections_to_update:
                # Directly incrementing to avoid conflict
                self.get_subsection_model().objects.filter(pk=subsection.pk).update(
                    order=models.F("order") + 1
                )

    def save(self, *args, **kwargs):
        if not self.order:
            self.order = self.get_next_order(self.get_document())

        super().save(*args, **kwargs)

        document = self.get_document()
        if document:
            document.touch_updated()

    @classmethod
    def get_next_order(cls, document):
        """
        Get the next available order number for a section in this NOFO or ContentGuide.
        """
        last_section = (
            cls.objects.filter(**{cls.get_document_type(): document})
            .order_by("-order")
            .first()
        )

        return (last_section.order + 1) if last_section else 1

    @classmethod
    def get_document_type(cls):
        field_names = [f.name for f in cls._meta.fields]
        if "nofo" in field_names:
            return "nofo"
        elif "content_guide" in field_names:
            return "content_guide"
        raise ValueError("Document field not found")

    def get_document(self):
        raise NotImplementedError("Subclasses must implement get_document.")

    def get_sibling_queryset(self):
        raise NotImplementedError("Subclasses must implement get_sibling_queryset.")

    def get_subsection_model(self):
        raise NotImplementedError("Subclasses must implement get_subsection_model.")


class Section(BaseSection):
    class Meta:
        ordering = ["order"]
        unique_together = ("nofo", "order")
        constraints = [
            models.UniqueConstraint(
                fields=["nofo"],
                condition=models.Q(role="introduction"),
                name="one_imported_introduction_per_nofo",
            )
        ]

    role = models.CharField(
        max_length=20,
        default="",
        blank=True,
        editable=False,
        choices=[("", "Ordinary section"), ("introduction", "Editable introduction")],
    )

    @property
    def is_introduction(self):
        return self.role == "introduction"

    @property
    def step_number(self):
        return self.order

    @property
    def is_first_main_section(self):
        return not self.is_introduction and self.order == 1

    @property
    def needs_navigation_help(self):
        if not self.is_introduction:
            return False
        # Match what readers see, not Markdown delimiters or link destinations.
        visible = []
        for subsection in self.subsections.all():
            html = BeautifulSoup(markdownify(subsection.body), "html.parser")
            # Separate blocks/line breaks without splitting formatted words.
            for tag in html.find_all(
                [
                    "p",
                    "div",
                    "li",
                    "br",
                    "td",
                    "th",
                    "blockquote",
                    "h1",
                    "h2",
                    "h3",
                    "h4",
                    "h5",
                    "h6",
                ]
            ):
                tag.insert_before(" ")
                tag.insert_after(" ")
            visible.append(html.get_text())
        text = " ".join(" ".join(visible).split()).casefold()
        return not (
            "adobe reader" in text
            and any(
                phrase in text for phrase in ("left arrow", "left-arrow", "keyboard")
            )
        )

    def save(self, *args, **kwargs):
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).first()
            if (
                original
                and original.is_introduction
                and (
                    self.role != original.role
                    or self.name != original.name
                    or self.order != original.order
                )
            ):
                raise ValidationError(
                    "The introductory heading and its position are fixed. Edit its subsections instead."
                )
        if self.is_introduction:
            self.name = "Before you get started"
            self.order = 0
            self.html_id = "section--before-you-begin"
            self.has_section_page = False
            # BaseSection treats zero as an omitted order; avoid that fallback
            # for this explicit NOFO-only role without changing shared models.
            models.Model.save(self, *args, **kwargs)
            self.nofo.touch_updated()
            return
        super().save(*args, **kwargs)

    nofo = models.ForeignKey(
        "nofos.Nofo",
        on_delete=models.CASCADE,
        related_name="sections",
    )

    @property
    def document_id(self):
        return self.nofo_id

    @property
    def subsections(self):
        return self.nofo_subsections.all()

    def get_document(self):
        return self.nofo

    def get_sibling_queryset(self):
        return self.nofo.sections.all()

    def get_subsection_model(self):
        return Subsection

    def get_absolute_url(self):
        return reverse(
            "nofos:section_detail",
            kwargs={"pk": self.nofo.pk, "section_pk": self.pk},
        )


class BaseSubsection(models.Model):
    class Meta:
        abstract = True

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    name = models.TextField(
        "Subsection name",
        max_length=400,
        blank=True,
        validators=[MaxLengthValidator(400)],
    )

    html_id = models.CharField(
        "HTML id attribute",
        max_length=511,
        validators=[MaxLengthValidator(511)],
        blank=True,
    )

    html_class = models.CharField(
        "HTML class attribute",
        max_length=1023,
        validators=[MaxLengthValidator(1023)],
        blank=True,
        default="",
    )

    order = models.IntegerField(null=True)

    TAG_CHOICES = [
        ("h2", "Heading 2"),
        ("h3", "Heading 3"),
        ("h4", "Heading 4"),
        ("h5", "Heading 5"),
        ("h6", "Heading 6"),
        ("h7", "Heading 7"),
    ]

    tag = models.CharField(
        max_length=2,
        validators=[MaxLengthValidator(2)],
        choices=TAG_CHOICES,
        blank=True,
    )

    callout_box = models.BooleanField(
        "Callout box",
        default=False,
        help_text="Make this subsection a callout box.",
    )

    body = MartorField("Content of subsection", blank=True)

    def __str__(self):
        return self.name or "(Unnamed subsection)"

    def get_document(self):
        """Return the document object (Nofo or ContentGuide) this subsection belongs to."""
        return self.section.get_document()

    def clean(self, *args, **kwargs):
        # Enforce 'tag' when 'name' is False
        if self.name and not self.tag:
            raise ValidationError("Tag is required when 'name' is present.")

        super().clean(*args, **kwargs)

    def save(self, *args, **kwargs):
        add_html_id_to_subsection(self)

        self.full_clean()  # Call the clean method for validation
        super().save(*args, **kwargs)

        # set "updated" field on Nofo/ContentGuide
        document = self.get_document()
        if document:
            document.touch_updated()

    def get_absolute_url(self):
        nofo_id = self.section.nofo.id
        return reverse("nofos:subsection_edit", args=(nofo_id, self.id))

    def is_matching_subsection(self, other_subsection):
        """
        Determines whether this subsection matches another subsection.

        This method is used to compare two subsections from different NOFOs to determine if they represent
        the same structural element within a document. This function checks for:

        1. Different NOFOs: If the subsections belong to the same NOFO, they are distinct and cannot match.
        2. Same section name: If they belong to different sections, they cannot match.
        3. Same subsection name: If both subsections have names, they are considered a match if their names are identical.
        4. Unnamed Subsections Check: If neither subsection has a name, they are compared based on adjacency.
            i. Recursively check **previous** and **next** subsections to determine whether they align.
            ii. If a named subsection is encountered in either direction, it is used as an anchor for comparison.
            iii. If both previous and next subsections match, the unnamed subsection is considered a match.

        The adjacency check is implemented in `_are_adjacent_matching()`, which ensures that recursion proceeds only
        in one direction (either "previous" or "next") at a time, preventing infinite loops.

        Parameters:
            other_subsection (Subsection): The subsection from another NOFO to compare against.

        Returns:
            bool: True if the subsections are considered equivalent, False otherwise.
        """

        def _are_adjacent_matching(subsection_self, subsection_other, direction):
            """Helper function to check if adjacent subsections match while ensuring directionality."""

            get_adjacent_func_name = "get_{}_subsection".format(direction)
            get_adjacent_func_self = getattr(subsection_self, get_adjacent_func_name)
            get_adjacent_func_other = getattr(subsection_other, get_adjacent_func_name)

            self_adjacent = get_adjacent_func_self()
            other_adjacent = get_adjacent_func_other()

            # If neither has an adjacent subsection, assume they match
            if not self_adjacent and not other_adjacent:
                return True

            # If one has an adjacent subsection and the other doesn't, they don't match
            if bool(self_adjacent) != bool(other_adjacent):
                return False

            # If adjacent subsections have names, compare names directly
            if self_adjacent.name and other_adjacent.name:
                return self_adjacent.name == other_adjacent.name

            # If still unnamed, continue checking in the same direction only
            return _are_adjacent_matching(self_adjacent, other_adjacent, direction)

        # 1. If in the same NOFO, they can't "match" because they are two distinct subsections
        if self.get_document().id == other_subsection.get_document().id:
            return False

        # 2. If in different sections, they can't "match" because they live in different parts of the NOFO
        if self.section.name != other_subsection.section.name:
            return False

        # 3. If both have names, check if they match
        if self.name and other_subsection.name:
            return self.name == other_subsection.name

        # 4. If neither has a name, check previous and next subsections
        return _are_adjacent_matching(
            self, other_subsection, "previous"
        ) and _are_adjacent_matching(self, other_subsection, "next")

    def get_previous_subsection(self):
        """Returns the previous subsection in the same section."""
        return (
            self.section.subsections.filter(order__lt=self.order)
            .order_by("-order")
            .first()
        )

    def get_next_subsection(self):
        """Returns the next subsection in the same section."""
        return (
            self.section.subsections.filter(order__gt=self.order)
            .order_by("order")
            .first()
        )


class Subsection(BaseSubsection):
    class Meta:
        ordering = ["order"]
        unique_together = ("section", "order")

    section = models.ForeignKey(
        Section, on_delete=models.CASCADE, related_name="subsections"
    )

    CALLOUT_STYLE_CHOICES = [
        ("box", "Box"),
        ("note", "Note"),
    ]

    callout_style = models.CharField(
        "Callout style",
        max_length=8,
        choices=CALLOUT_STYLE_CHOICES,
        default="box",
        help_text=(
            "How a callout box displays. A note is a short applicant caveat "
            "with a left rule and a bold lead-in. Ignored unless this "
            "subsection is a callout box."
        ),
    )

    @property
    def is_note_callout(self):
        return self.callout_box and self.callout_style == "note"

    def clean(self, *args, **kwargs):
        # Every save path (editor, API, admin) runs full_clean(): a note is
        # always a headingless callout (#1437).
        if self.callout_style == "note":
            if self.name or self.tag:
                raise ValidationError(
                    {"callout_style": "A note callout can't have a heading."}
                )
            self.callout_box = True
        super().clean(*args, **kwargs)

    POLICY_LANGUAGE_STATUS_CHOICES = [
        ("none", "Not policy language"),
        ("intact", "Matches current canonical text"),
        ("matches_prior_version", "Matches a prior canonical version"),
        ("may_be_altered", "May be altered"),
        ("possible_rename", "Possible heading change"),
    ]

    policy_language_status = models.CharField(
        "Policy language status",
        max_length=32,
        choices=POLICY_LANGUAGE_STATUS_CHOICES,
        default="none",
        blank=True,
        help_text=(
            "Set at import time by diffing this subsection against the canonical "
            "HHS policy-language store. Deliberately excludes a 'missing' state: "
            "a required PolicyLanguageSlot with no matching subsection anywhere in "
            "the NOFO is a fact about the NOFO as a whole, not about any single "
            "subsection, and is checked separately rather than stored here."
        ),
    )

    policy_language_slot = models.ForeignKey(
        "PolicyLanguageSlot",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="matched_subsections",
        help_text="The canonical slot this subsection was aligned to, if any.",
    )


POLICY_LANGUAGE_SLOT_TYPE_CHOICES = [
    ("fixed", "Fixed"),
    ("fixed_with_placeholders", "Fixed with placeholders"),
    ("one_of_n_options", "One of N options"),
    ("parameterized_family", "Parameterized family"),
]

POLICY_LANGUAGE_MATCH_SCOPE_CHOICES = [
    ("whole_subsection", "Whole subsection"),
    ("span_within_subsection", "Span within subsection"),
]


class PolicyLanguageSlot(models.Model):
    """
    A canonical HHS Department Governance content slot, sourced from the HHS
    NOFO Master Template. Subsections are checked against these at import time
    to determine whether they match, don't apply, or need review.
    """

    class Meta:
        ordering = ["slot_key"]
        constraints = [
            models.UniqueConstraint(
                fields=["slot_key"],
                condition=models.Q(is_current=True),
                name="unique_current_policy_language_slot_key",
            ),
        ]

    slot_key = models.CharField(
        "Slot key",
        max_length=32,
        help_text=(
            "Human-readable reference id, e.g. 'DG-017'. Not unique across all "
            "rows on purpose: superseded (is_current=False) revisions keep the "
            "same slot_key as the current one, per the versioning design. Only "
            "one row per slot_key may be is_current=True at a time (enforced "
            "below)."
        ),
    )

    name = models.CharField("Slot name", max_length=255)

    approved_headings = models.TextField(
        blank=True,
        help_text="One approved alternate heading per line. Do not include historical names unless still approved.",
    )
    parent_heading = models.CharField(
        max_length=255,
        blank=True,
        help_text="Immediate parent heading or section. Leave blank only for a unique heading that applies anywhere.",
    )
    link_policy = models.CharField(
        max_length=16,
        choices=[
            ("plain", "No links expected"),
            ("optional", "Optional links: compare wording only"),
            ("required", "Required link: review unless label and destination match"),
        ],
        default="plain",
    )
    required_link_label = models.CharField(
        max_length=255,
        blank=True,
        help_text="For a required link, enter its unique visible wording.",
    )
    approved_destination = models.URLField(
        blank=True,
        max_length=2048,
        help_text="Exact approved URL for a required link. Leave blank for local destinations that need manual review.",
    )

    slot_type = models.CharField(
        max_length=32,
        choices=POLICY_LANGUAGE_SLOT_TYPE_CHOICES,
    )

    match_scope = models.CharField(
        max_length=32,
        choices=POLICY_LANGUAGE_MATCH_SCOPE_CHOICES,
        default="whole_subsection",
    )

    required = models.BooleanField(
        default=True,
        help_text="If true, this slot's total absence from a NOFO is itself flagged (checked at the Nofo level, not stored per-subsection).",
    )

    flag_prominently = models.BooleanField(
        "Flag prominently",
        default=False,
        help_text=(
            "If true, a non-intact status for this slot gets elevated wording at "
            "export instead of the routine flag. Reserved for a small, deliberately "
            "curated set of slots — set explicitly here, never inferred."
        ),
    )

    template_version = models.CharField(
        max_length=64,
        blank=True,
        help_text="Which canonical source version this slot came from, e.g. 'FY27-draft-2026-08-11'.",
    )

    is_current = models.BooleanField(
        default=True,
        help_text="False once superseded by a newer canonical revision.",
    )

    superseded_by = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supersedes",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.slot_key} — {self.name}"


class PolicyLanguageVariant(models.Model):
    """
    One canonical text variant for a PolicyLanguageSlot. Most slots have
    exactly one variant; 'one_of_n_options' and 'parameterized_family' slots
    have several.
    """

    class Meta:
        ordering = ["slot", "id"]

    slot = models.ForeignKey(
        PolicyLanguageSlot, on_delete=models.CASCADE, related_name="variants"
    )

    label = models.CharField(
        "Variant label",
        max_length=255,
        blank=True,
        help_text="e.g. 'Option 1: Grants.gov', or '15%' for a parameterized family.",
    )

    parameter_value = models.CharField(
        "Parameter value",
        max_length=64,
        blank=True,
        help_text="For 'parameterized_family' slots: the extracted parameter this variant corresponds to, e.g. '15'.",
    )

    canonical_text = models.TextField(
        "Canonical text",
        help_text="Verbatim canonical text. Placeholder spans use the source template's own {Insert...} bracket convention.",
    )

    def __str__(self):
        return f"{self.slot.slot_key} :: {self.label or 'default'}"


class NofoReadabilityScoreQuerySet(models.QuerySet):
    def complete(self):
        """Snapshots where every goal metric was actually calculated."""
        return self.filter(is_complete=True)

    def latest_for(self, nofo):
        """
        The most recent complete snapshot for this NOFO, whatever revision it
        measured. Returns None if the NOFO has never been measured completely.
        """
        return self.filter(nofo=nofo).complete().first()

    def current_for(
        self, nofo, profile_reference, package_version, input_contract_version=None
    ):
        """
        The snapshot for this NOFO's current revision under the given
        measurement contract, or None. A hit can be replayed to the panel
        without re-running the metrics package.
        """
        if input_contract_version is None:
            from .readability import INPUT_CONTRACT_VERSION

            input_contract_version = INPUT_CONTRACT_VERSION
        return self.filter(
            nofo=nofo,
            nofo_revision=nofo.updated,
            profile_reference=profile_reference,
            package_version=package_version,
            input_contract_version=input_contract_version,
        ).first()


class NofoReadabilityScore(models.Model):
    """
    A stored hhs-nofo-metrics result for one NOFO revision, written when a user
    opens the readability metrics panel.

    Append-only: rows are never updated, so the table doubles as the readability
    history for a NOFO. At most one row exists per (NOFO revision, measurement
    contract), so repeating the same calculation returns the stored snapshot
    instead of measuring again.
    """

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "NOFO readability score"
        verbose_name_plural = "NOFO readability scores"
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "nofo",
                    "nofo_revision",
                    "profile_reference",
                    "package_version",
                    "input_contract_version",
                ],
                name="unique_readability_score_per_nofo_revision",
            ),
        ]
        indexes = [
            models.Index(
                fields=["nofo", "-created_at"],
                condition=models.Q(is_complete=True),
                name="readability_latest_ok_idx",
            ),
        ]

    objects = NofoReadabilityScoreQuerySet.as_manager()

    nofo = models.ForeignKey(
        Nofo,
        on_delete=models.CASCADE,
        related_name="readability_scores",
        help_text=(
            "Deleting a NOFO deletes its readability history, matching the "
            "existing behavior for succeeded NOFOs. Archiving a NOFO is a soft "
            "delete and leaves its snapshots intact."
        ),
    )

    created_at = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="The user who ran the calculation.",
    )

    nofo_revision = models.DateTimeField(
        help_text=(
            "Nofo.updated at the moment of calculation: the content revision "
            "these metrics describe, and the same value passed to the package as "
            "'revision'. A snapshot is current while this matches Nofo.updated."
        ),
    )

    profile_reference = models.CharField(
        max_length=128,
        help_text="Metrics profile used, eg 'hhs-nofo-fy27-html@0.4.0'.",
    )

    package_version = models.CharField(
        max_length=32,
        help_text="Installed hhs-nofo-metrics version, eg '0.5.2'.",
    )

    input_contract_version = models.CharField(
        max_length=64,
        default="word-export-v1",
        help_text=(
            "Builder metrics rendering contract. word-export-v1 includes PDF "
            "metadata; word-export-v2 excludes it. Legacy snapshots retain v1."
        ),
    )

    schema_version = models.CharField(
        max_length=32,
        blank=True,
        help_text=(
            "result['schema_version'] from the payload, eg '1.1.0'. This is the "
            "result contract version, which moves independently of the package "
            "version and the profile."
        ),
    )

    result_basis = models.CharField(
        max_length=64,
        blank=True,
        help_text="result['result_basis'] from the payload, eg 'structured_estimate'.",
    )

    is_complete = models.BooleanField(
        default=False,
        help_text=(
            "True when every metric the package returned had status 'calculated'. "
            "The package reports a status per metric, so a successful analysis can "
            "still carry unavailable measurements. Those snapshots are kept, but "
            "never stand in for the latest successful measurement. Judged against "
            "the metrics actually returned, not against GOAL_METRIC_IDS, which is "
            "the separate set Builder allows goals to be configured for."
        ),
    )

    result = models.JSONField(
        help_text=(
            "The package's complete AnalysisResult payload, stored unflattened: "
            "schema_version, result_basis, source, coverage, metrics, and notes. "
            "Metric values are not flattened into columns, so the stored snapshot "
            "keeps the package's own contract."
        ),
    )

    goals = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Normalized HHS_NOFO_METRIC_GOALS in effect when this was calculated, "
            "recorded so a snapshot can be interpreted later. Live comparisons in "
            "the panel render from current configuration, not from this copy."
        ),
    )

    def __str__(self):
        return "{} @ {}".format(
            self.nofo.short_name or self.nofo.title,
            self.nofo_revision.isoformat(),
        )

    @property
    def is_current(self):
        """Whether content and the installed measurement contract are current."""
        from .readability import (
            INPUT_CONTRACT_VERSION,
            PROFILE_REFERENCE,
            get_metrics_package_version,
        )

        return (
            self.nofo_revision == self.nofo.updated
            and self.profile_reference == PROFILE_REFERENCE
            and self.input_contract_version == INPUT_CONTRACT_VERSION
            and self.package_version == get_metrics_package_version()
        )


class NofoReadabilityCheckpoint(models.Model):
    """An explicit review checkpoint referencing an unchanged calculation."""

    score = models.ForeignKey(
        NofoReadabilityScore, on_delete=models.CASCADE, related_name="checkpoint"
    )
    saved_at = models.DateTimeField(auto_now_add=True)
    saved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    nofo_status_at_save = models.CharField(max_length=32, choices=STATUS_CHOICES)

    TRIGGER_MANUAL = "manual"
    TRIGGER_IMPORT = "import"
    TRIGGER_REIMPORT = "reimport"
    TRIGGER_DOWNLOAD = "download"
    TRIGGER_CHOICES = [
        (TRIGGER_MANUAL, "Saved by a user"),
        (TRIGGER_IMPORT, "Saved automatically on import"),
        (TRIGGER_REIMPORT, "Saved automatically on re-import"),
        (TRIGGER_DOWNLOAD, "Saved automatically on PDF download"),
    ]
    trigger = models.CharField(
        max_length=16,
        choices=TRIGGER_CHOICES,
        default=TRIGGER_MANUAL,
        help_text=(
            "What created this checkpoint. Imports, re-imports and finished PDF "
            "downloads each save once per NOFO version and trigger, so "
            "every NOFO has a starting point and a record of what was produced."
        ),
    )

    class Meta:
        ordering = ["-saved_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["score", "trigger"], name="unique_readability_score_trigger"
            )
        ]


class PdfReadabilityAttempt(models.Model):
    """Content-free outcomes. The application only inserts; rows are deleted by
    the retention cleanup command or the operator-run clear_pdf_readability_attempts
    reset."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    outcome = models.CharField(max_length=32)
    http_status = models.PositiveSmallIntegerField()
    duration_ms = models.PositiveIntegerField()
    file_category = models.CharField(
        max_length=7,
        choices=[("pdf", "PDF"), ("docx", "DOCX"), ("unknown", "Unknown")],
        default="unknown",
        db_index=True,
        help_text="Attempted upload category from its recognized extension, not verified content.",
    )
    source = models.CharField(
        max_length=16,
        choices=[
            ("public", "Public"),
            ("authenticated", "Authenticated"),
            ("unknown", "Unknown"),
        ],
        default="unknown",
        db_index=True,
    )

    class Meta:
        ordering = ["-created_at", "-pk"]


class WordDownloadAttempt(models.Model):
    """
    One Word (.docx) download attempt from the NOFO export page, the readability
    metrics panel or the Readability Checker - successful or not.

    Content-free: no document text, readability values, filenames or user IDs.
    The application only inserts; rows are deleted by the retention cleanup
    command (cleanup_word_download_attempts).
    """

    SOURCE_CHOICES = [
        ("nofo_export", "NOFO Word export"),
        ("nofo_clearance", "NOFO clearance export"),
        ("readability_panel", "Readability metrics panel"),
        ("readability_checker", "Readability Checker"),
    ]
    OUTCOME_CHOICES = [
        ("success", "Document returned"),
        ("export_disabled", "Word export disabled"),
        ("missing_cookies", "Session cookies missing"),
        ("invalid_export_url", "Invalid export URL"),
        ("host_mismatch", "Export host mismatch"),
        ("cookie_rejected", "GrabzIt rejected session cookies"),
        ("conversion_failed", "Word conversion failed (GrabzIt)"),
        ("invalid_docx", "GrabzIt returned an invalid document"),
        ("results_expired", "Readability results expired"),
        ("results_invalid", "Readability results invalid"),
        ("unknown", "Unknown"),
    ]

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    source = models.CharField(max_length=24, choices=SOURCE_CHOICES, db_index=True)
    outcome = models.CharField(max_length=32, choices=OUTCOME_CHOICES)
    http_status = models.PositiveSmallIntegerField()
    duration_ms = models.PositiveIntegerField()
    authenticated = models.BooleanField(
        help_text="Whether the person was signed in. Builder downloads always are."
    )
    metrics_group = models.CharField(
        max_length=16, blank=True, default="", db_index=True, editable=False
    )
    metrics_included = models.BooleanField(
        null=True,
        editable=False,
        help_text=(
            "Eligibility at download time, from the user's group; null when the "
            "person was not signed in."
        ),
    )
    nofo = models.ForeignKey(
        Nofo,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="word_download_attempts",
        help_text=(
            "The NOFO the download was for. Empty for Readability Checker "
            "downloads, and set to null if the NOFO is later deleted."
        ),
    )

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Word download attempt"
        verbose_name_plural = "Word download attempts"

    def __str__(self):
        return f"{self.get_source_display()}: {self.outcome} ({self.created_at:%Y-%m-%d %H:%M})"


class ImportAttempt(models.Model):
    """
    A record of one NOFO import attempt - new import or reimport, successful or
    not - used to track import quality over time (blocking errors and non-blocking
    formatting warnings). Written once, at the end of the attempt; never updated.
    """

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Import attempt"
        verbose_name_plural = "Import attempts"
        indexes = [
            # The metrics queries all window on created_at, and the import-error
            # drill-down (#912) groups and filters on error_code within that
            # window.
            models.Index(fields=["created_at"], name="import_attempt_created_idx"),
            models.Index(
                fields=["error_code", "created_at"], name="import_attempt_error_idx"
            ),
        ]

    nofo = models.ForeignKey(
        Nofo,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="import_attempts",
        help_text=(
            "The NOFO this attempt created or overwrote, if it succeeded. Null "
            "for failed new-NOFO imports, since no NOFO exists to point to. If "
            "the NOFO is later deleted, this row is kept with nofo set to null, "
            "so the historical count of attempts doesn't change."
        ),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    metrics_group = models.CharField(
        max_length=16, blank=True, default="", db_index=True, editable=False
    )
    metrics_included = models.BooleanField(
        null=True,
        editable=False,
        help_text="Eligibility at import time; null means historical attribution is unknown.",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="The user who attempted the import.",
    )

    filename = models.CharField(
        max_length=255,
        blank=True,
        help_text="The uploaded file's name, as submitted.",
    )

    is_reimport = models.BooleanField(
        default=False,
        help_text=(
            "True if this was a reimport (overwrite) of an existing NOFO, rather "
            "than a new NOFO import."
        ),
    )

    error_code = models.CharField(
        max_length=64,
        blank=True,
        help_text=(
            "The blocking error code shown to the user (eg 'IMPORT-OPDIV-BLANK'), "
            "or blank if the import succeeded."
        ),
    )

    warning_count = models.PositiveIntegerField(
        default=0,
        help_text=(
            "Number of non-blocking Word-formatting warnings mammoth reported for "
            "this attempt. Always 0 for HTML-file uploads, which never go through "
            "mammoth."
        ),
    )

    def __str__(self):
        outcome = self.error_code or "succeeded"
        return f"{self.filename} @ {self.created_at.isoformat()} ({outcome})"


class MetricsActor(models.Model):
    """Durable signup time, eligibility and OpDiv; unlink the account on deletion."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    joined_at = models.DateTimeField(db_index=True)
    included = models.BooleanField()
    group = models.CharField(
        max_length=16, blank=True, default="", db_index=True, editable=False
    )


class MetricsNofo(models.Model):
    """Creation cohort, import and first-PDF times, independent of the source NOFO."""

    id = models.UUIDField(primary_key=True, editable=False)
    created_at = models.DateTimeField(db_index=True)
    included = models.BooleanField()
    group = models.CharField(
        max_length=16, blank=True, default="", db_index=True, editable=False
    )

    # Earliest live print of any kind, including a live Preview PDF.
    first_live_at = models.DateTimeField(null=True)
    # Earliest nofo_import event. Copies of NOFOs have none (#1448).
    imported_at = models.DateTimeField(null=True, db_index=True)
    # Earliest live print that wasn't a Preview PDF: the first Download PDF (#1448).
    first_download_at = models.DateTimeField(null=True)

    # Recorded editing time from import to the first Download PDF (#1448), as
    # per-NOFO totals only. See nofos/metrics_active_time.py.
    staff_seconds = models.PositiveIntegerField(null=True)
    team_seconds = models.PositiveIntegerField(null=True)
    contributors = models.PositiveSmallIntegerField(null=True)
    # The audit events the window held when the totals were stored, so a later
    # recalculation can tell deleted records from new records that replaced them.
    source_events = models.PositiveIntegerField(null=True)
    source_event_ids = models.JSONField(null=True)
    # Time between people's consecutive saves: in 15–60 minute gaps, and in all.
    gap_uncertain_seconds = models.PositiveIntegerField(null=True)
    gap_total_seconds = models.PositiveIntegerField(null=True)
    active_method = models.CharField(max_length=40, blank=True, default="")
    # The window the stored totals were built for, so a later recalculation can
    # tell deleted records from a window that has moved.
    totals_from = models.DateTimeField(null=True)
    totals_until = models.DateTimeField(null=True)


class MetricsActivity(models.Model):
    """One eligible activity per actor/month/group, without audit payloads."""

    actor = models.ForeignKey(MetricsActor, on_delete=models.PROTECT)
    month = models.DateField(db_index=True)
    group = models.CharField(
        max_length=16, blank=True, default="", db_index=True, editable=False
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["actor", "month", "group"], name="metrics_actor_month_group"
            )
        ]


class _ProtectedHandoffQuerySet(models.QuerySet):
    """Do not expose bulk ORM writes that bypass the model's identity guard."""

    def update(self, **kwargs):
        if (
            self.model is ExternalSourceHandoff
            and {
                "id",
                "pk",
                "source_system",
                "source_record_id",
                "source_version",
                "group",
                "received_at",
                "state",
                "state_changed_at",
            }
            & kwargs.keys()
        ):
            raise ValidationError("A handoff receipt's identity cannot be changed.")
        if self.model is ExternalSourceHandoffResult:
            raise ValidationError("Handoff results are append-only.")
        if self.model is ExternalSourceHandoffCurrent:
            raise ValidationError("Use the guarded handoff replacement operation.")
        return super().update(**kwargs)

    def delete(self):
        raise ValidationError("Handoff history cannot be deleted through the ORM.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Handoff history cannot be bulk-updated.")

    def bulk_create(self, objs, *args, **kwargs):
        raise ValidationError("Handoff history cannot be bulk-created or upserted.")


class ExternalSourceHandoff(models.Model):
    """Metadata receipt for one opaque external source version; never a document store."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_system = models.CharField(max_length=128)
    source_record_id = models.CharField(max_length=255)
    source_version = models.CharField(max_length=255)
    group = models.CharField(max_length=16, choices=settings.GROUP_CHOICES)
    received_at = models.DateTimeField(default=timezone.now, editable=False)
    state = models.CharField(max_length=32, default="received")
    state_changed_at = models.DateTimeField(default=timezone.now)
    objects = _ProtectedHandoffQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source_system", "source_record_id", "source_version"],
                name="unique_external_source_handoff_version",
            )
        ]

    def save(self, *args, **kwargs):
        if (
            self._state.adding
            and self.pk
            and type(self)._base_manager.filter(pk=self.pk).exists()
        ):
            raise ValidationError("An existing handoff receipt cannot be overwritten.")
        if not self._state.adding:
            original = type(self)._base_manager.get(pk=self._loaded_pk)
            for field in (
                "id",
                "source_system",
                "source_record_id",
                "source_version",
                "group",
                "received_at",
                "state",
                "state_changed_at",
            ):
                if getattr(self, field) != getattr(original, field):
                    raise ValidationError(
                        "A handoff receipt's identity cannot be changed."
                    )
        super().save(*args, **kwargs)
        self._loaded_pk = self.pk

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._loaded_pk = instance.pk
        return instance

    def delete(self, *args, **kwargs):
        raise ValidationError("Handoff receipts cannot be deleted through the ORM.")


class ExternalSourceHandoffResult(models.Model):
    """An append-only NOFO linkage; UUID survives deletion of the live NOFO."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    handoff = models.ForeignKey(
        ExternalSourceHandoff, on_delete=models.PROTECT, related_name="results"
    )
    nofo = models.ForeignKey(
        Nofo,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="external_source_handoff_results",
    )
    linked_nofo_uuid = models.UUIDField(
        editable=False,
        help_text="Stable linkage tombstone if the Builder NOFO is later deleted.",
    )
    supersedes = models.OneToOneField(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="replacement",
        editable=False,
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewer_id = models.CharField(
        max_length=255, null=True, blank=True, editable=False
    )
    authorization_reference = models.CharField(
        max_length=255, null=True, blank=True, editable=False
    )
    decision_id = models.CharField(
        max_length=255, null=True, blank=True, editable=False
    )

    objects = _ProtectedHandoffQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["handoff", "linked_nofo_uuid"],
                name="unique_external_handoff_nofo_uuid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding or (
            self.pk and type(self)._base_manager.filter(pk=self.pk).exists()
        ):
            raise ValidationError("Handoff results are append-only.")
        if self.nofo_id is None:
            raise ValidationError("A new handoff result needs a live NOFO.")
        if self.nofo_id != self.linked_nofo_uuid:
            raise ValidationError("A result's live NOFO must match its UUID tombstone.")
        if self.nofo.group != self.handoff.group:
            raise ValidationError("A result's NOFO must match its handoff OpDiv scope.")
        if self.supersedes_id and self.supersedes.handoff_id != self.handoff_id:
            raise ValidationError("A result may only supersede its own handoff result.")
        evidence = (self.reviewer_id, self.authorization_reference, self.decision_id)
        if self.supersedes_id:
            if any(
                not isinstance(value, str) or not value.strip() or len(value) > 255
                for value in evidence
            ):
                raise ValidationError(
                    "A replacement needs bounded review-decision evidence."
                )
        elif any(value is not None for value in evidence):
            raise ValidationError(
                "An initial result cannot claim replacement evidence."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Handoff results cannot be deleted through the ORM.")


class AuditObjectDocument(models.Model):
    """Durable document ownership, including objects removed by a reimport."""

    content_type = models.ForeignKey(
        "contenttypes.ContentType", on_delete=models.CASCADE, related_name="+"
    )
    object_id = models.UUIDField()
    document_content_type = models.ForeignKey(
        "contenttypes.ContentType", on_delete=models.CASCADE, related_name="+"
    )
    document_id = models.UUIDField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id"],
                name="audit_object_document_unique",
            )
        ]


class DocumentAuditEvent(models.Model):
    """Small indexed projection; original audit content remains in CRUDEvent."""

    event = models.OneToOneField(
        "easyaudit.CRUDEvent",
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="document_index",
    )
    document_content_type = models.ForeignKey(
        "contenttypes.ContentType", on_delete=models.CASCADE, related_name="+"
    )
    document_id = models.UUIDField()
    datetime = models.DateTimeField()
    visible = models.BooleanField()

    class Meta:
        indexes = [
            models.Index(
                fields=[
                    "document_content_type",
                    "document_id",
                    "-datetime",
                    "-event",
                ],
                condition=models.Q(visible=True),
                name="document_audit_page_idx",
            )
        ]


class ExternalSourceHandoffCurrent(models.Model):
    """The sole mutable current-result selector for a receipt."""

    handoff = models.OneToOneField(
        ExternalSourceHandoff,
        on_delete=models.PROTECT,
        primary_key=True,
        related_name="current_selection",
    )
    result = models.OneToOneField(
        ExternalSourceHandoffResult,
        on_delete=models.PROTECT,
        related_name="current_selection",
    )
    objects = _ProtectedHandoffQuerySet.as_manager()

    def save(self, *args, **kwargs):
        if (
            not self._state.adding
            or type(self)._base_manager.filter(pk=self.pk).exists()
        ):
            raise ValidationError("Use the guarded handoff replacement operation.")
        if self.result.handoff_id != self.handoff_id:
            raise ValidationError("Current result must belong to its handoff.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "A current-result selection cannot be deleted through the ORM."
        )


class WordDiscovery(models.Model):
    """One cursor per trusted listing scope."""

    scope = models.CharField(max_length=64, unique=True)
    token = models.TextField(blank=True)
    revision = models.PositiveBigIntegerField(default=0)
    expires_at = models.DateTimeField(null=True)


class WordObservation(models.Model):
    """A pinned object, not an AM version or a copy of the document."""

    handoff = models.ForeignKey(
        ExternalSourceHandoff, on_delete=models.PROTECT, related_name="observations"
    )
    identity = models.CharField(max_length=64, unique=True)
    bucket = models.CharField(max_length=255)
    key = models.TextField()
    version_id = models.TextField(blank=True)
    etag = models.TextField(blank=True)
    observed_at = models.DateTimeField(default=timezone.now)
    eligible_at = models.DateTimeField(default=timezone.now, null=True, db_index=True)
    failure = models.CharField(max_length=40, blank=True)


class WordHandoffAttempt(models.Model):
    """One claim across retrieval and import. The primary key fences stale workers."""

    observation = models.ForeignKey(
        WordObservation, on_delete=models.PROTECT, related_name="attempts"
    )
    sha256 = models.CharField(max_length=64, blank=True)
    claimed_at = models.DateTimeField(editable=False)
    expires_at = models.DateTimeField(editable=False)
    failure = models.CharField(max_length=40, blank=True)
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT
    )
    reason = models.CharField(max_length=255, blank=True)
    warnings = models.JSONField(default=list)
    result = models.ForeignKey(
        ExternalSourceHandoffResult, null=True, on_delete=models.PROTECT
    )


class DesignPilotCandidate(models.Model):
    """Synthetic local run state; never a production acceptance record."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    owner_group = models.CharField(max_length=32)
    nofo = models.OneToOneField(Nofo, on_delete=models.CASCADE)
    source_sha256 = models.CharField(max_length=64)
    source_bytes = models.BinaryField()
    source_name = models.CharField(max_length=200)
    conversion_html = models.TextField()
    metadata_trace_json = models.TextField(default="", editable=False)
    content_json = models.TextField()
    presentation_json = models.TextField()
    changes_json = models.TextField(default="[]")
    sequence = models.PositiveIntegerField(default=0)
    revision = models.CharField(max_length=64)
    warnings = models.JSONField(default=list)
    tool_token_digest = models.CharField(
        max_length=64, null=True, unique=True, editable=False
    )
    tool_expires_at = models.DateTimeField(null=True, editable=False)
    tool_requests = models.PositiveIntegerField(default=0, editable=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "source_sha256"], name="design_pilot_owner_source_once"
            )
        ]


class DesignPilotReviewDecision(models.Model):
    """An attributable finding decision, never design acceptance."""

    candidate = models.ForeignKey(
        DesignPilotCandidate, on_delete=models.CASCADE, related_name="review_decisions"
    )
    revision = models.CharField(max_length=64)
    finding_id = models.CharField(max_length=80)
    finding_digest = models.CharField(max_length=64)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.CharField(max_length=500)
    kind = models.CharField(
        max_length=12,
        choices=[("acknowledged", "Acknowledged"), ("verified", "Verified")],
        default="acknowledged",
    )
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["candidate", "revision", "finding_id", "finding_digest"],
                name="design_review_decision_once",
            )
        ]


class DesignPilotAcceptance(models.Model):
    """Acceptance of one local revision and its evidence, not transfer authority."""

    candidate = models.ForeignKey(
        DesignPilotCandidate, on_delete=models.CASCADE, related_name="acceptances"
    )
    revision = models.CharField(max_length=64)
    evidence_revision = models.CharField(max_length=64)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["candidate", "revision", "evidence_revision"],
                name="design_pilot_acceptance_once",
            )
        ]


class DesignPilotSeal(models.Model):
    """One immutable sealed artifact for the accepted synthetic candidate."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidate = models.OneToOneField(
        DesignPilotCandidate, on_delete=models.PROTECT, related_name="seal"
    )
    acceptance = models.OneToOneField(DesignPilotAcceptance, on_delete=models.PROTECT)
    artifact = models.BinaryField(editable=False)


class DesignPilotDiscard(models.Model):
    """Local retry marker without the discarded content or source filename."""

    candidate_id = models.UUIDField(primary_key=True, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    owner_group = models.CharField(max_length=32)
    revision = models.CharField(max_length=64)
    source_fingerprint = models.CharField(max_length=64)
    discarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "source_fingerprint"])]


class WordComparison(models.Model):
    """Explicitly retained, immutable Checker measurements; no source text."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    filename = models.CharField(max_length=180)
    fingerprint = models.CharField(max_length=64)
    analyzed_at = models.DateTimeField()
    version = models.CharField(max_length=100)
    checker = models.JSONField()
    passive = models.FloatField(null=True)

    class Meta:
        permissions = [
            (
                "manage_word_comparisons",
                "Can save passive sentence comparisons",
            ),
        ]

    word_passive = models.FloatField()
    saved_at = models.DateTimeField(auto_now_add=True)

    @property
    def difference(self):
        if self.passive is None:
            return None
        return self.passive - self.word_passive
