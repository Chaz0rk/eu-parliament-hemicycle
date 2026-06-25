from __future__ import annotations

import pandas as pd

from src.config import BASE_URL


REQUIRED_COLUMNS = {
    "members": {"id", "first_name", "last_name", "country_code"},
    "groups": {"code", "label", "short_label"},
    "group_memberships": {"member_id", "group_code", "term", "start_date", "end_date"},
    "votes": {"id", "timestamp", "display_title", "count_for", "count_against", "count_abstention", "count_did_not_vote"},
    "member_votes": {"vote_id", "member_id", "position", "country_code", "group_code"},
}


def stable_csv_url(name: str) -> str:
    return f"{BASE_URL}/{name}.csv.gz"


def load_csv(name: str) -> pd.DataFrame:
    """Load one HowTheyVote CSV export via its stable latest-release URL."""
    url = stable_csv_url(name)
    df = pd.read_csv(url, compression="gzip")
    validate_columns(df, name)
    return df


def validate_columns(df: pd.DataFrame, name: str) -> None:
    required = REQUIRED_COLUMNS.get(name)
    if not required:
        return

    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Dataset '{name}' is missing required columns: {sorted(missing)}. "
            f"Available columns: {list(df.columns)}"
        )


def load_all() -> dict[str, pd.DataFrame]:
    names = ["members", "groups", "group_memberships", "votes", "member_votes"]
    return {name: load_csv(name) for name in names}
