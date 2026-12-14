from datetime import date

import pytest

from app.finance.schedule import monthly_equivalent_cents, next_occurrence, occurrences

D = date


def test_once_counts_only_after_its_date():
    assert occurrences("once", D(2026, 5, 1), None, D(2026, 12, 1)) == [D(2026, 5, 1)]
    assert occurrences("once", D(2027, 5, 1), None, D(2026, 12, 1)) == []


def test_fortnightly_steps_fourteen_days_until_end():
    dates = occurrences("fortnightly", D(2026, 11, 6), D(2026, 12, 5), D(2027, 1, 1))
    assert dates == [D(2026, 11, 6), D(2026, 11, 20), D(2026, 12, 4)]


def test_month_end_dates_use_each_months_last_day():
    dates = occurrences("monthly", D(2026, 1, 31), None, D(2026, 4, 30))
    assert dates == [D(2026, 1, 31), D(2026, 2, 28), D(2026, 3, 31), D(2026, 4, 30)]


def test_half_yearly_and_yearly_schedules():
    assert occurrences("half_yearly", D(2025, 3, 15), None, D(2026, 12, 1)) == [
        D(2025, 3, 15), D(2025, 9, 15), D(2026, 3, 15), D(2026, 9, 15)]
    assert occurrences("yearly", D(2024, 2, 29), None, D(2026, 12, 1)) == [
        D(2024, 2, 29), D(2025, 2, 28), D(2026, 2, 28)]


@pytest.mark.parametrize(("frequency", "start", "end", "today", "expected"), [
    ("once", D(2026, 1, 1), None, D(2026, 12, 14), None),
    ("once", D(2027, 1, 1), None, D(2026, 12, 14), D(2027, 1, 1)),
    ("weekly", D(2026, 12, 1), None, D(2026, 12, 14), D(2026, 12, 15)),
    ("fortnightly", D(2026, 11, 30), None, D(2026, 12, 14), D(2026, 12, 14)),
    ("quarterly", D(2026, 1, 10), None, D(2026, 12, 14), D(2027, 1, 10)),
    ("yearly", D(2025, 7, 1), None, D(2026, 12, 14), D(2027, 7, 1)),
    ("monthly", D(2026, 1, 5), D(2026, 12, 1), D(2026, 12, 14), None),
])
def test_next_occurrence(frequency, start, end, today, expected):
    assert next_occurrence(frequency, start, end, today) == expected


def test_monthly_equivalent():
    assert monthly_equivalent_cents("fortnightly", 50000) == 108333
    assert monthly_equivalent_cents("weekly", 1200) == 5200
    assert monthly_equivalent_cents("half_yearly", 60000) == 10000
    assert monthly_equivalent_cents("yearly", 120000) == 10000
    assert monthly_equivalent_cents("once", 99900) == 0
