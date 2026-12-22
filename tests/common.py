"""Common methods used across tests for Clicky."""

from datetime import date as date_
from typing import Any

from pyclicky import Report, ReportDate, ReportItem

from custom_components.clicky.const import REPORT_TYPES


def _make_report(value: Any, report_type: str = "dummy") -> Report:
    """Build a minimal single-value Report for tests."""
    return Report(
        type=report_type,
        dates=[
            ReportDate(
                start=date_(2026, 8, 4),
                end=date_(2026, 8, 4),
                items=[ReportItem(title=None, value=value)],
            )
        ],
    )


def _make_empty_report(report_type: str = "dummy") -> Report:
    """Build a Report without any dates, whose value is None."""
    return Report(type=report_type, dates=[])


def _make_reports(values: dict[str, Any] | None = None) -> dict[str, Report]:
    """Build the result of ClickyClient.query_many for every report type.

    `values` maps Clicky report types to values. A value of None produces an
    empty report; types that are left out get a value of 1.
    """
    values = values or {}
    reports = {}
    for report_type in REPORT_TYPES.values():
        value = values.get(report_type, 1)
        reports[report_type] = (
            _make_empty_report(report_type)
            if value is None
            else _make_report(value, report_type)
        )
    return reports
