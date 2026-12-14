"""Repeat schedules: when a recurring amount falls due and what it costs per month."""

import calendar
from datetime import date, timedelta
from typing import Literal

Frequency = Literal["once", "weekly", "fortnightly", "monthly", "quarterly", "half_yearly", "yearly"]

DAY_STEPS = {"weekly": 7, "fortnightly": 14}
MONTH_STEPS = {"monthly": 1, "quarterly": 3, "half_yearly": 6, "yearly": 12}
PAYMENTS_PER_YEAR = {"weekly": 52, "fortnightly": 26, "monthly": 12, "quarterly": 4, "half_yearly": 2, "yearly": 1}


def _add_months(start: date, months: int) -> date:
    """Keep the start day where the month has it, otherwise use the month's last day (31 Jan -> 28 Feb)."""
    year, month = divmod(start.month - 1 + months, 12)
    year += start.year
    return date(year, month + 1, min(start.day, calendar.monthrange(year, month + 1)[1]))


def occurrences(frequency: Frequency, start: date, end: date | None, until: date) -> list[date]:
    """Every due date from start up to and including the earlier of end and until."""
    last = min(end, until) if end else until
    if frequency == "once":
        return [start] if start <= last else []
    dates, step = [], 0
    while True:
        if frequency in DAY_STEPS:
            current = start + timedelta(days=DAY_STEPS[frequency] * step)
        else:
            current = _add_months(start, MONTH_STEPS[frequency] * step)
        if current > last:
            return dates
        dates.append(current)
        step += 1


def next_occurrence(frequency: Frequency, start: date, end: date | None, today: date) -> date | None:
    """The first due date on or after today, or None when the schedule has finished."""
    if start >= today:
        return start if end is None or start <= end else None
    if frequency == "once":
        return None
    if frequency in DAY_STEPS:
        days = DAY_STEPS[frequency]
        upcoming = start + timedelta(days=-(-(today - start).days // days) * days)
    else:
        step = MONTH_STEPS[frequency]
        months = (today.year - start.year) * 12 + today.month - start.month
        upcoming = _add_months(start, months // step * step)
        if upcoming < today:
            upcoming = _add_months(start, (months // step + 1) * step)
    return upcoming if end is None or upcoming <= end else None


def monthly_equivalent_cents(frequency: Frequency, amount_cents: int) -> int:
    """The average monthly cost of a repeating amount; a one-off amount has none."""
    if frequency == "once":
        return 0
    return round(amount_cents * PAYMENTS_PER_YEAR[frequency] / 12)
