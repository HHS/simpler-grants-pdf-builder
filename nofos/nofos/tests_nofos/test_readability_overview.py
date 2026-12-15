import json
from datetime import datetime, timedelta
from unittest.mock import patch

from bs4 import BeautifulSoup
from constance.test import override_config
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from users.models import BloomUser

from nofos.models import Nofo, NofoReadabilityCheckpoint, NofoReadabilityScore
from nofos.readability import INPUT_CONTRACT_VERSION, PROFILE_REFERENCE
from nofos.readability_overview import (
    SUMMARY_METRIC_IDS,
    fiscal_year_start,
    readability_overview_page,
    reporting_summary_and_trends,
)


@override_config(HHS_NOFO_METRICS_ENABLED=True)
class ReadabilityOverviewTests(TestCase):
    def setUp(self):
        self.viewer = BloomUser.objects.create_user(
            email="metrics-viewer@example.com",
            password="testpass123",
            group="cdc",
            force_password_reset=False,
        )
        self.viewer.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.client.force_login(self.viewer)
        self.nofo = Nofo.objects.create(
            title="Synthetic CDC NOFO",
            short_name="cdc-test",
            number="TEST-CDC-001",
            opdiv="CDC",
            group="cdc",
        )

    def checkpoint(
        self, nofo=None, value=100, complete=True, saved=True, offset=0, metrics=None
    ):
        nofo = nofo or self.nofo
        score = NofoReadabilityScore.objects.create(
            nofo=nofo,
            nofo_revision=nofo.updated + timedelta(seconds=offset),
            profile_reference=PROFILE_REFERENCE,
            package_version="test-package",
            input_contract_version=INPUT_CONTRACT_VERSION,
            is_complete=complete,
            result={
                "metrics": metrics
                or {
                    "word_count": {
                        "status": "calculated" if complete else "unavailable",
                        "value": value if complete else None,
                    }
                }
            },
        )
        if not saved:
            return score
        return NofoReadabilityCheckpoint.objects.create(
            score=score, saved_by=self.viewer, nofo_status_at_save="review"
        )

    def url(self):
        return reverse("nofos:builder_metrics_readability_scores")

    def test_print_action_is_between_the_history_and_report_controls(self):
        for url, history, next_selector, button_id in (
            (
                reverse("nofos:builder_metrics"),
                "How historical metrics are preserved",
                "#metrics-filter",
                "metrics-print",
            ),
            (
                self.url(),
                "How saved readability metrics are preserved",
                "#metrics-filter",
                None,
            ),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                soup = BeautifulSoup(response.content, "html.parser")
                (button,) = soup.select("button.metrics-report-print")
                self.assertEqual(button.get_text(strip=True), "Print this page")
                self.assertEqual(button["type"], "button")
                self.assertEqual(button["onclick"], "window.print()")
                self.assertEqual(button.get("id"), button_id)
                self.assertIn("usa-button--outline", button["class"])
                self.assertEqual(
                    button.find_previous_sibling("details").summary.get_text(
                        strip=True
                    ),
                    history,
                )
                self.assertEqual(
                    button.find_next_sibling(), soup.select_one(next_selector)
                )

    def test_latest_two_not_latest_complete_and_unsaved_not_included(self):
        self.checkpoint(value=120, offset=0)
        self.checkpoint(value=100, offset=1)
        self.checkpoint(value=1, saved=False, offset=2)
        page, rows = readability_overview_page(None)
        self.assertEqual(page.paginator.count, 1)
        self.assertEqual(rows[0]["count"], 2)
        self.assertEqual(rows[0]["latest"]["metrics"][0]["value"], 100)
        self.assertEqual(rows[0]["latest"]["change_summary"]["improved"], 1)
        self.checkpoint(complete=False, offset=3)
        _page, rows = readability_overview_page(None)
        self.assertEqual(rows[0]["count"], 3)
        self.assertFalse(rows[0]["latest"]["is_complete"])
        self.assertEqual(rows[0]["latest"]["metrics"][0]["display"], "Unavailable")

    def test_overview_compares_with_the_previous_fiscal_year_checkpoint(self):
        start = fiscal_year_start()
        previous = self.checkpoint(value=120)
        NofoReadabilityCheckpoint.objects.filter(pk=previous.pk).update(
            saved_at=start - timedelta(seconds=1)
        )
        _, rows = readability_overview_page(None, group="cdc", start=start)
        self.assertEqual(rows, [])

        current = self.checkpoint(value=100, offset=1)
        NofoReadabilityCheckpoint.objects.filter(pk=current.pk).update(saved_at=start)
        _, rows = readability_overview_page(None, group="cdc", start=start)

        (row,) = rows
        self.assertEqual(row["count"], 1)
        self.assertEqual(row["latest"]["id"], current.pk)
        self.assertEqual(row["latest"]["change_summary"]["improved"], 1)

    def test_portfolio_summary_has_the_four_requested_cards(self):
        self.assertSetEqual(
            set(SUMMARY_METRIC_IDS),
            {
                "word_count",
                "flesch_kincaid_grade_level",
                "passive_sentence_percentage",
            },
        )

    def test_portfolio_summary_keeps_cards_for_unavailable_metrics(self):
        self.checkpoint()

        summary, _trends = reporting_summary_and_trends("cdc", fiscal_year_start())

        by_id = {item["id"]: item for item in summary}
        self.assertEqual(len(summary), 3)
        self.assertEqual(by_id["word_count"]["value"], "100")
        self.assertEqual(by_id["flesch_kincaid_grade_level"]["value"], "Unavailable")
        self.assertEqual(
            by_id["passive_sentence_percentage"]["detail"], "No saved value"
        )

    def test_monthly_trends_use_one_latest_saved_result_per_nofo(self):
        start = timezone.make_aware(datetime(2026, 10, 1))
        offsets = iter(range(9))

        def metrics(grade, passive):
            def value(metric):
                return {
                    "status": "calculated" if metric is not None else "unavailable",
                    "value": metric,
                }

            return {
                "flesch_kincaid_grade_level": value(grade),
                "passive_sentence_percentage": value(passive),
            }

        def save(nofo, saved_at, grade, passive):
            checkpoint = self.checkpoint(
                nofo, metrics=metrics(grade, passive), offset=next(offsets)
            )
            NofoReadabilityCheckpoint.objects.filter(pk=checkpoint.pk).update(
                saved_at=saved_at
            )

        second_cdc_nofo = Nofo.objects.create(
            title="Second synthetic CDC NOFO",
            number="TEST-CDC-002",
            opdiv="CDC",
            group="cdc",
        )
        third_cdc_nofo = Nofo.objects.create(
            title="Third synthetic CDC NOFO",
            number="TEST-CDC-003",
            opdiv="CDC",
            group="cdc",
        )
        hrsa_nofo = Nofo.objects.create(
            title="Synthetic HRSA NOFO",
            number="TEST-HRSA-001",
            opdiv="HRSA",
            group="hrsa",
        )
        internal_nofo = Nofo.objects.create(
            title="Synthetic internal NOFO",
            number="TEST-BLOOM-001",
            opdiv="CDC",
            group="bloom",
        )
        october_early = timezone.make_aware(datetime(2026, 10, 5))
        october_late = timezone.make_aware(datetime(2026, 10, 20))
        november = timezone.make_aware(datetime(2026, 11, 5))

        save(self.nofo, start - timedelta(seconds=1), 99, 99)
        save(self.nofo, october_early, 8, 10)
        save(self.nofo, october_late, 10, 20)
        save(second_cdc_nofo, timezone.make_aware(datetime(2026, 10, 15)), 14, None)
        save(self.nofo, november, 12, 30)
        save(second_cdc_nofo, timezone.make_aware(datetime(2026, 11, 15)), 16, 40)
        save(third_cdc_nofo, timezone.make_aware(datetime(2026, 11, 20)), 100, 90)
        save(hrsa_nofo, october_late, 50, 50)
        save(internal_nofo, october_late, 60, 60)

        summary, trends = reporting_summary_and_trends("cdc", start)
        summary_by_id = {item["id"]: item for item in summary}
        trend_points = {
            trend["id"]: [
                (point["month"].month, point["value"], point["count"])
                for point in trend["points"]
            ]
            for trend in trends
        }

        self.assertEqual(
            trend_points["flesch_kincaid_grade_level"],
            [(10, 12, 2), (11, 128 / 3, 3)],
        )
        self.assertEqual(
            trend_points["passive_sentence_percentage"],
            [(10, 20, 1), (11, 160 / 3, 3)],
        )
        self.assertEqual(summary_by_id["flesch_kincaid_grade_level"]["value"], "16.0")
        self.assertEqual(
            summary_by_id["flesch_kincaid_grade_level"]["detail"],
            "Latest saved value · 3 NOFOs",
        )
        self.assertEqual(summary_by_id["passive_sentence_percentage"]["value"], "40.0%")

    def test_monthly_charts_use_current_configured_targets(self):
        grade = "flesch_kincaid_grade_level"
        passive = "passive_sentence_percentage"
        configured_goals = {
            grade: {
                "label": "Target by NOFO type",
                "operator": "at_most_by_category",
                "minimum": 10,
                "maximum": 12,
            },
            passive: {"label": "Target", "operator": "at_most", "value": 7.25},
        }
        for goals in (configured_goals, {}):
            with self.subTest(goals=goals), override_settings(
                HHS_NOFO_METRIC_GOALS=goals
            ):
                response = self.client.get(self.url())
                self.assertEqual(response.status_code, 200)
                html = BeautifulSoup(response.content, "html.parser")
                trends = json.loads(html.find(id="readability-trends-data").string)
                self.assertEqual(
                    {trend["id"]: trend["goals"] for trend in trends},
                    {
                        metric: [goals[metric]] if metric in goals else []
                        for metric in (grade, passive)
                    },
                )

    def test_bloomworks_and_staging_nofos_are_excluded(self):
        self.checkpoint()
        for group in ("bloom", "staging"):
            nofo = Nofo.objects.create(
                title=f"Synthetic {group} NOFO",
                number=f"TEST-{group}",
                opdiv="CDC",
                group=group,
            )
            self.checkpoint(nofo)
        page, rows = readability_overview_page(None)
        self.assertEqual(page.paginator.count, 1)
        self.assertEqual([row["nofo"] for row in rows], [self.nofo])
        response = self.client.get(self.url())
        self.assertContains(response, "Synthetic CDC NOFO")
        self.assertNotContains(response, "Synthetic bloom NOFO")
        self.assertNotContains(response, "Synthetic staging NOFO")
        self.assertContains(
            response, "1 NOFO with saved results during this fiscal year."
        )

    def test_exclusion_follows_current_group(self):
        self.checkpoint()
        Nofo.objects.filter(pk=self.nofo.pk).update(group="bloom")
        self.assertEqual(readability_overview_page(None)[0].paginator.count, 0)
        Nofo.objects.filter(pk=self.nofo.pk).update(group="cdc")
        self.assertEqual(readability_overview_page(None)[0].paginator.count, 1)

    def test_non_bloom_viewer_only_sees_current_group_and_cannot_override_it(self):
        self.checkpoint()
        hrsa = Nofo.objects.create(
            title="Synthetic HRSA NOFO",
            number="TEST-HRSA-001",
            opdiv="HRSA",
            group="hrsa",
        )
        self.checkpoint(hrsa)

        response = self.client.get(self.url(), {"group": "hrsa"})

        self.assertContains(response, "Synthetic CDC NOFO")
        self.assertNotContains(response, "Synthetic HRSA NOFO")
        self.assertContains(
            response, "Your reports are limited to your assigned OpDiv."
        )

    def test_central_viewer_pagination_preserves_the_selected_group(self):
        self.checkpoint()
        for index in range(50):
            nofo = Nofo.objects.create(
                title=f"Synthetic CDC {index}",
                number=f"TEST-PAGE-CDC-{index}",
                opdiv="CDC",
                group="cdc",
            )
            self.checkpoint(nofo)
        hrsa = Nofo.objects.create(
            title="Synthetic HRSA outside the filter",
            number="TEST-PAGE-HRSA",
            opdiv="HRSA",
            group="hrsa",
        )
        self.checkpoint(hrsa)
        bloom_viewer = BloomUser.objects.create_user(
            email="bloom-metrics-viewer@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        bloom_viewer.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.client.force_login(bloom_viewer)

        first = self.client.get(self.url(), {"group": "cdc"})

        self.assertContains(first, "?group=cdc&amp;page=2")
        second = self.client.get(self.url(), {"group": "cdc", "page": 2})
        self.assertContains(second, "Synthetic CDC NOFO")
        self.assertNotContains(second, "Synthetic HRSA outside the filter")

    def test_explains_exclusions_and_preservation(self):
        response = self.client.get(self.url())
        self.assertContains(
            response,
            "NOFOs in the Bloomworks or staging group are excluded",
        )
        self.assertContains(response, "How saved readability metrics are preserved")

    def test_reports_eyebrow_follows_the_back_link(self):
        response = self.client.get(self.url())
        heading = BeautifulSoup(response.content, "html.parser").h1
        eyebrow = heading.find_previous_sibling("p")

        self.assertEqual(heading.get_text(strip=True), "Saved readability metrics")
        self.assertEqual(eyebrow.get_text(strip=True), "Reports")
        self.assertEqual(
            eyebrow.find_previous_sibling("div").a.get_text(strip=True),
            "Back to usage & quality metrics",
        )

    def test_report_has_the_shared_opdiv_filter_and_fiscal_year_summary(self):
        self.checkpoint(value=200)

        response = self.client.get(self.url())
        soup = BeautifulSoup(response.content, "html.parser")

        self.assertEqual(soup.select_one("#metrics-group").get("name"), "group")
        self.assertIn("Fiscal year:", response.content.decode())
        now = timezone.now()
        expected_fiscal_year = now.year + (now.month >= 10)
        self.assertIn(
            f"FY {expected_fiscal_year} portfolio summary", response.content.decode()
        )
        self.assertIn("Typical word count", response.content.decode())
        self.assertIn("Typical Flesch-Kincaid Grade Level", response.content.decode())
        self.assertIn(
            '"label": "Flesch-Kincaid Grade Level"', response.content.decode()
        )
        self.assertIn("Monthly readability trends", response.content.decode())
        self.assertIn("Saved readability metrics by NOFO", response.content.decode())
        self.assertIn("readability-metrics-tooltip", response.content.decode())
        self.assertIn("pointer-events: none", response.content.decode())
        self.assertIn("max-width: calc(100vw - 1rem)", response.content.decode())
        self.assertIn(
            "#readability-metrics-tooltip.show { opacity: 1; pointer-events: auto; }",
            response.content.decode(),
        )
        self.assertIn(
            "#readability-metrics-tooltip { display: none !important; }",
            response.content.decode(),
        )
        self.assertIn('class="metrics-hit-target"', response.content.decode())
        self.assertIn(
            'tooltip.addEventListener("mouseenter", keepTipVisible)',
            response.content.decode(),
        )
        self.assertIn(
            'document.addEventListener("keydown", function (event)',
            response.content.decode(),
        )
        self.assertIn(
            'if (event.key === "Escape") hideTip()', response.content.decode()
        )
        self.assertIn(
            "window.innerWidth - rect.width - TOOLTIP_MARGIN", response.content.decode()
        )
        self.assertIn(
            "window.innerHeight - rect.height - TOOLTIP_MARGIN",
            response.content.decode(),
        )
        self.assertIn("<summary><span>View monthly data", response.content.decode())
        summary_cards = soup.select(".portfolio-summary > div")
        self.assertEqual(len(summary_cards), 4)
        for card in summary_cards:
            label, value, detail = card.find_all("div", recursive=False)
            self.assertIn("text-bold", label["class"])
            self.assertIn("font-heading-lg", value["class"])
            self.assertIn("line-height-sans-2", value["class"])
            self.assertIn("margin-top-05", value["class"])
            self.assertIn("text-base-dark", detail["class"])

    def test_report_respects_the_opdiv_filter_for_summary_and_rows(self):
        self.checkpoint(value=200)
        hrsa = Nofo.objects.create(
            title="Synthetic HRSA NOFO",
            number="TEST-HRSA-001",
            opdiv="HRSA",
            group="hrsa",
        )
        self.checkpoint(hrsa, value=999)
        bloom = BloomUser.objects.create_user(
            email="bloom-summary@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        bloom.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.client.force_login(bloom)

        response = self.client.get(self.url(), {"group": "cdc"})

        self.assertContains(response, "Synthetic CDC NOFO")
        self.assertNotContains(response, "Synthetic HRSA NOFO")
        # The build SHA in the page metadata can contain either number.
        soup = BeautifulSoup(response.content, "html.parser")
        for selector in (".portfolio-summary", ".scores-table tbody"):
            with self.subTest(selector=selector):
                values = list(soup.select_one(selector).stripped_strings)
                self.assertIn("200", values)
                self.assertNotIn("999", values)

    def test_permissions_and_private_response(self):
        self.checkpoint()
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertContains(response, "Synthetic CDC NOFO")
        self.assertContains(
            response, reverse("nofos:nofo_readability_history", args=[self.nofo.pk])
        )
        self.viewer.user_permissions.clear()
        self.assertEqual(self.client.get(self.url()).status_code, 403)
        admin = BloomUser.objects.create_superuser(
            email="overview-admin@example.com",
            password="testpass123",
            force_password_reset=False,
        )
        self.client.force_login(admin)
        self.assertEqual(self.client.get(self.url()).status_code, 200)
        self.client.logout()
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login", response["Location"])

    @override_config(HHS_NOFO_METRICS_ENABLED=False)
    def test_disabled_returns_404_and_retains_records(self):
        self.checkpoint()
        self.assertEqual(self.client.get(self.url()).status_code, 404)
        self.assertEqual(NofoReadabilityCheckpoint.objects.count(), 1)

    def test_archived_and_empty_states(self):
        self.assertContains(
            self.client.get(self.url()), "No saved readability results yet."
        )
        self.checkpoint()
        Nofo.objects.filter(pk=self.nofo.pk).update(archived=timezone.now().date())
        response = self.client.get(self.url())
        self.assertNotContains(response, ">Archived</div>")
        self.assertContains(response, "Synthetic CDC NOFO")

    @patch(
        "nofos.readability_history.get_metrics_package_version",
        return_value="test-package",
    )
    def test_pagination_and_bounded_projected_queries(self, _version):
        for index in range(51):
            nofo = Nofo.objects.create(
                title=f"Synthetic {index}",
                number=f"TEST-{index}",
                opdiv="CDC",
                group="cdc",
            )
            for offset in range(3):
                self.checkpoint(nofo, value=100 - offset, offset=offset)
        with CaptureQueriesContext(connection) as queries:
            page, rows = readability_overview_page(1)
        self.assertEqual(len(rows), 50)
        self.assertEqual(page.paginator.count, 51)
        self.assertEqual(len(queries), 3)
        projection_sql = queries[-1]["sql"]
        self.assertIn("ROW_NUMBER()", projection_sql)
        self.assertNotIn('"result" FROM', projection_sql)
        second, rows = readability_overview_page(2)
        self.assertEqual(len(rows), 1)
        self.assertEqual(second.number, 2)
        self.assertEqual(rows[0]["count"], 3)

    def test_overview_has_five_metrics_and_no_current_status_or_nofo_badges(self):
        from bs4 import BeautifulSoup

        self.checkpoint(complete=False)
        response = self.client.get(self.url())
        soup = BeautifulSoup(response.content, "html.parser")
        headers = [th.get_text() for th in soup.select(".scores-table thead th")]
        self.assertEqual(len(headers), 10)
        self.assertNotIn("Current status", headers)
        self.assertNotIn("Flesch Reading Ease", headers)
        self.assertIn("Change from previous save", headers)
        self.assertIn("Flesch-Kincaid Grade Level", headers)
        self.assertNotIn(
            "Some metrics unavailable", soup.select_one("tbody th").get_text()
        )
