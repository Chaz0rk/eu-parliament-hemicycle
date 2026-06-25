from __future__ import annotations

import pandas as pd

from src.config import PROCESSED_DIR
from src.layout import build_hemicycle_layout
from src.load_data import load_all
from src.metrics import (
    compute_mep_metrics,
    compute_vote_stats,
    current_group_memberships,
    filter_current_term_votes,
)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading HowTheyVote exports...")
    data = load_all()

    members = data["members"]
    groups = data["groups"]
    group_memberships = data["group_memberships"]
    votes = data["votes"]
    member_votes = data["member_votes"]

    print("Filtering to current parliamentary term...")
    current_votes, current_member_votes = filter_current_term_votes(votes, member_votes)

    print("Computing metrics...")
    metrics = compute_mep_metrics(current_member_votes, members)
    vote_stats = compute_vote_stats(current_member_votes)

    print("Preparing current MEP layout...")
    active_memberships = current_group_memberships(group_memberships)
    active_members = (
        active_memberships.merge(metrics, on="member_id", how="left")
        .merge(groups[["code", "label", "short_label"]], left_on="group_code", right_on="code", how="left")
    )

    # Replace missing metric values with neutral/explicit values for display.
    metric_cols = [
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
    for col in metric_cols:
        if col in active_members.columns:
            active_members[col] = active_members[col].fillna(0)

    # Ensure names/countries exist even if metrics were absent.
    member_identity = members[["id", "first_name", "last_name", "country_code"]].rename(columns={"id": "member_id"})
    member_identity["identity_full_name"] = (
        member_identity["first_name"].fillna("") + " " + member_identity["last_name"].fillna("")
    ).str.strip()

    active_members = active_members.merge(member_identity[["member_id", "identity_full_name", "country_code"]], on="member_id", how="left", suffixes=("", "_identity"))
    active_members["full_name"] = active_members["full_name"].replace("", pd.NA).fillna(active_members["identity_full_name"])
    active_members["country_code"] = active_members["country_code"].fillna(active_members["country_code_identity"])
    active_members["group_label"] = active_members["short_label"].fillna(active_members["label"]).fillna(active_members["group_code"])

    layout = build_hemicycle_layout(active_members)

    print("Saving processed CSVs...")
    current_votes.to_csv(PROCESSED_DIR / "votes.csv", index=False)
    current_member_votes.to_csv(PROCESSED_DIR / "member_votes.csv", index=False)
    metrics.to_csv(PROCESSED_DIR / "mep_metrics.csv", index=False)
    vote_stats.to_csv(PROCESSED_DIR / "vote_stats.csv", index=False)
    layout.to_csv(PROCESSED_DIR / "mep_layout.csv", index=False)

    print("Done.")
    print(f"Saved files in: {PROCESSED_DIR}")
    print(f"Votes: {len(current_votes):,}")
    print(f"Member-vote rows: {len(current_member_votes):,}")
    print(f"MEPs in layout: {len(layout):,}")


if __name__ == "__main__":
    main()
