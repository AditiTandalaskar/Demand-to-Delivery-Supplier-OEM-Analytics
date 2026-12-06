"""
Data quality checks.

Each check returns (passed, message). run_checks() prints every result and
stops the pipeline if any check fails, so a bad number never reaches the
database or the dashboard.
"""

import pandas as pd


def check_unique(df, keys, name):
    """Uniqueness: exactly one row per key combination (e.g. one row per maker per month)."""
    dupes = df.duplicated(subset=keys).sum()
    return dupes == 0, f"[{name}] unique on {keys}: {dupes} duplicate rows"


def check_no_missing_values(df, columns, name):
    """Completeness: no empty cells in the columns that matter."""
    missing = int(df[columns].isna().sum().sum())
    return missing == 0, f"[{name}] missing values in {columns}: {missing}"


def check_non_negative(df, column, name):
    """Validity: counts can never be below zero."""
    negatives = int((df[column] < 0).sum())
    return negatives == 0, f"[{name}] negative values in '{column}': {negatives}"


def check_continuous_months(df, group_col, date_col, name):
    """Completeness: every group has every month between its first and last month, with no gaps."""
    gaps = []
    for group, part in df.groupby(group_col):
        months = pd.period_range(part[date_col].min(), part[date_col].max(), freq="M")
        have = set(part[date_col].dt.to_period("M"))
        missing = [str(m) for m in months if m not in have]
        if missing:
            gaps.append(f"{group}: {missing}")
    return not gaps, f"[{name}] month gaps: {gaps if gaps else 'none'}"


def check_totals_match(month_sum, file_total, name):
    """Reconciliation: the sum of the 12 month columns equals the file's own TOTAL column."""
    diff = int((month_sum - file_total).abs().sum())
    return diff == 0, f"[{name}] month columns vs file TOTAL column: difference {diff}"


def run_checks(results):
    """Print every check; raise an error if any failed."""
    failed = [msg for ok, msg in results if not ok]
    for ok, msg in results:
        print(("PASS  " if ok else "FAIL  ") + msg)
    if failed:
        raise ValueError(f"{len(failed)} data check(s) failed. Fix the data before going on.")
    print(f"All {len(results)} checks passed.")
