from django import forms
from django.contrib import admin
from django.contrib.auth.models import Group
from django_mirror.admin import MirrorAdmin
from django_mirror.widgets import MirrorArea
from martor.widgets import AdminMartorWidget

from .models import (
    Nofo,
    PolicyLanguageSlot,
    PolicyLanguageVariant,
    Section,
    Subsection,
    WordComparison,
)
from .views import (
    duplicate_nofo,
    insert_order_space_view,
    seed_demo_policy_language_slots_view,
)

# Remove Groups from admin
admin.site.unregister(Group)


# Form classes
class SubsectionModelForm(forms.ModelForm):
    class Meta:
        model = Subsection
        fields = [
            "name",
            "html_id",
            "tag",
            "order",
            "callout_box",
            "callout_style",
            "body",
        ]
        widgets = {
            "name": forms.TextInput(),
            "body": AdminMartorWidget,
        }


class SectionModelForm(forms.ModelForm):
    class Meta:
        model = Section
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(),
        }


class NofoModelForm(forms.ModelForm):
    class Meta:
        model = Nofo
        fields = [
            "title",
            "short_name",
            "number",
            "opdiv",
            "coach",
            "designer",
            "theme",
            "cover",
            "icon_style",
            "inline_css",
        ]
        widgets = {
            "title": forms.TextInput(),
            "inline_css": MirrorArea(attrs={"rows": 4}),
        }


# Inline classes
class SectionLinkInline(admin.TabularInline):
    model = Section
    form = SectionModelForm
    extra = 1
    show_change_link = True


class SubsectionLinkInline(admin.StackedInline):
    form = SubsectionModelForm
    model = Subsection
    extra = 1
    show_change_link = True
    ordering = ["order"]


# Admin classes
class SubsectionAdmin(admin.ModelAdmin):
    autocomplete_fields = ["section"]
    model = Subsection
    list_display = ["id", "name", "callout_box", "section"]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        field = super().formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == "section":
            # Leave room for the section name after the NOFO UUID.
            field.widget.attrs["data-width"] = "min(30rem, 68vw)"
        return field


class PolicyLanguageVariantInline(admin.TabularInline):
    model = PolicyLanguageVariant
    extra = 1


class PolicyLanguageSlotAdmin(admin.ModelAdmin):
    model = PolicyLanguageSlot
    inlines = [PolicyLanguageVariantInline]
    change_list_template = "admin/nofos/policylanguageslot/change_list.html"
    list_display = [
        "slot_key",
        "name",
        "slot_type",
        "required",
        "flag_prominently",
        "is_current",
        "template_version",
    ]
    list_filter = ["slot_type", "required", "flag_prominently", "is_current"]

    def get_urls(self):
        from django.urls import path

        urls = super().get_urls()
        custom_urls = [
            path(
                "seed-demo/",
                self.admin_site.admin_view(seed_demo_policy_language_slots_view),
                name="nofos_policylanguageslot_seed_demo",
            ),
        ]
        return custom_urls + urls


class SectionAdmin(admin.ModelAdmin):
    search_fields = ["name", "nofo__number", "nofo__id"]
    ordering = ["order", "id"]
    inlines = [SubsectionLinkInline]
    model = Section
    list_display = ["id", "nofo_number", "name"]

    @admin.display(ordering="nofo__number")
    def nofo_number(self, obj):
        return obj.nofo.number

    def get_urls(self):
        from django.urls import path

        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:section_id>/insert-order-space/",
                self.admin_site.admin_view(insert_order_space_view),
                name="insert_order_space",
            ),
        ]
        return custom_urls + urls


class NofoAdmin(MirrorAdmin, admin.ModelAdmin):
    form = NofoModelForm
    inlines = [SectionLinkInline]
    actions = ["duplicate_nofo_admin"]

    list_display = [
        "title",
        "number",
        "opdiv",
        "group",
        "status",
        "designer",
        "updated",
        "archived",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "title",
                    "short_name",
                    "status",
                    "number",
                    "opdiv",
                    "coach",
                    "designer",
                    "group",
                    "theme",
                    "icon_style",
                    "cover",
                    "cover_image",
                    "cover_image_alt_text",
                    "before_you_begin",
                    "modifications",
                    "archived",
                    "successor",
                    "filename",
                    "created",
                    "updated",
                    "updated_by",
                )
            },
        ),
        (
            "Advanced options",
            {
                "classes": ("collapse",),
                "fields": ("inline_css",),
            },
        ),
    )

    readonly_fields = ("filename", "created", "updated")
    mirror_fields = ("inline_css",)

    @admin.action(description="Duplicate selected NOFOs")
    def duplicate_nofo_admin(self, request, queryset):
        for original_nofo in queryset:
            duplicate_nofo(original_nofo, duplicated_by=request.user)


admin.site.register(Subsection, SubsectionAdmin)
admin.site.register(Section, SectionAdmin)
admin.site.register(Nofo, NofoAdmin)
admin.site.register(PolicyLanguageSlot, PolicyLanguageSlotAdmin)


@admin.register(WordComparison)
class WordComparisonAdmin(admin.ModelAdmin):
    list_display = ("filename", "analyzed_at", "version")
    readonly_fields = tuple(field.name for field in WordComparison._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
