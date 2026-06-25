from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import CURRENT_TERM_START_DATE, VALID_VOTE_POSITIONS


def filter_current_term_votes(votes: pd.DataFrame, member_votes: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Keep votes from the current EP term start date onward."""
    votes = votes.copy()
    votes["timestamp"] = pd.to_datetime(votes["timestamp"], errors="coerce", utc=True)
    current_votes = votes[votes["timestamp"] >= pd.Timestamp(CURRENT_TERM_START_DATE, tz="UTC")].copy()
    current_member_votes = member_votes[member_votes["vote_id"].isin(current_votes["id"])].copy()
    return current_votes, current_member_votes


def get_group_line(member_votes: pd.DataFrame) -> pd.DataFrame:
    """
    Compute each political group's plurality position in each vote.

    DID_NOT_VOTE is excluded because it is not an active voting position.
    If there is a tie for first place, no group line is assigned for that vote/group.
    """
    mv = member_votes[
        member_votes["position"].isin(VALID_VOTE_POSITIONS)
        & member_votes["group_code"].notna()
    ].copy()

    counts = (
        mv.groupby(["vote_id", "group_code", "position"], dropna=False)
        .size()
        .reset_index(name="position_count")
    )

    group_totals = (
        counts.groupby(["vote_id", "group_code"], dropna=False)["position_count"]
        .sum()
        .reset_index(name="group_participated_count")
    )

    max_counts = (
        counts.groupby(["vote_id", "group_code"], dropna=False)["position_count"]
        .max()
        .reset_index(name="max_position_count")
    )

    winners = counts.merge(max_counts, on=["vote_id", "group_code"])
    winners = winners[winners["position_count"] == winners["max_position_count"]].copy()

    n_winners = (
        winners.groupby(["vote_id", "group_code"], dropna=False)
        .size()
        .reset_index(name="n_winners")
    )

    winners = winners.merge(n_winners, on=["vote_id", "group_code"])
    winners = winners[winners["n_winners"] == 1].copy()
    winners = winners.merge(group_totals, on=["vote_id", "group_code"])

    winners["group_cohesion"] = winners["position_count"] / winners["group_participated_count"]

    return winners.rename(
        columns={
            "position": "group_position",
            "position_count": "group_position_count",
        }
    )[
        [
            "vote_id",
            "group_code",
            "group_position",
            "group_position_count",
            "group_participated_count",
            "group_cohesion",
        ]
    ]


def compute_mep_metrics(member_votes: pd.DataFrame, members: pd.DataFrame) -> pd.DataFrame:
    group_line = get_group_line(member_votes)

    mv = member_votes.merge(group_line, on=["vote_id", "group_code"], how="left")

    mv["participated"] = mv["position"].isin(VALID_VOTE_POSITIONS)
    mv["did_not_vote"] = mv["position"].eq("DID_NOT_VOTE")
    mv["abstained"] = mv["position"].eq("ABSTENTION")

    mv["eligible_for_rebellion"] = mv["participated"] & mv["group_position"].notna()
    mv["rebel_against_group"] = mv["eligible_for_rebellion"] & mv["position"].ne(mv["group_position"])

    summary = (
        mv.groupby("member_id")
        .agg(
            total_recorded_votes=("vote_id", "count"),
            participated_votes=("participated", "sum"),
            did_not_vote=("did_not_vote", "sum"),
            abstentions=("abstained", "sum"),
            rebellion_denominator=("eligible_for_rebellion", "sum"),
            rebellions=("rebel_against_group", "sum"),
        )
        .reset_index()
    )

    summary["attendance_rate"] = safe_div(summary["participated_votes"], summary["total_recorded_votes"])
    summary["abstention_rate"] = safe_div(summary["abstentions"], summary["participated_votes"])
    summary["rebellion_index"] = safe_div(summary["rebellions"], summary["rebellion_denominator"])
    summary["group_loyalty"] = 1 - summary["rebellion_index"]

    member_names = members[["id", "first_name", "last_name", "country_code"]].copy()
    member_names = member_names.rename(columns={"id": "member_id"})
    member_names["full_name"] = (member_names["first_name"].fillna("") + " " + member_names["last_name"].fillna("")).str.strip()

    result = summary.merge(member_names, on="member_id", how="left")

    ordered_cols = [
        "member_id",
        "full_name",
        "country_code",
        "total_recorded_votes",
        "participated_votes",
        "did_not_vote",
        "attendance_rate",
        "abstentions",
        "abstention_rate",
        "rebellion_denominator",
        "rebellions",
        "rebellion_index",
        "group_loyalty",
    ]

    return result[ordered_cols].sort_values("rebellion_index", ascending=False)


def compute_vote_stats(member_votes: pd.DataFrame) -> pd.DataFrame:
    stats = (
        member_votes.groupby(["vote_id", "position"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    for col in ["FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE"]:
        if col not in stats.columns:
            stats[col] = 0

    stats["total"] = stats[["FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE"]].sum(axis=1)
    stats["participated"] = stats[["FOR", "AGAINST", "ABSTENTION"]].sum(axis=1)

    return stats[["vote_id", "FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE", "participated", "total"]]


def current_group_memberships(group_memberships: pd.DataFrame) -> pd.DataFrame:
    gm = group_memberships.copy()
    latest_term = gm["term"].max()
    active = gm[(gm["term"] == latest_term) & (gm["end_date"].isna())].copy()
    return active[["member_id", "group_code", "term", "start_date", "end_date"]]


def safe_div(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    denominator = denominator.replace(0, np.nan)
    return numerator / denominator
