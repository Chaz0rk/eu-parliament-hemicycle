import pandas as pd

from src.metrics import compute_mep_metrics, get_group_line


def test_group_line_excludes_did_not_vote_and_finds_plurality():
    member_votes = pd.DataFrame(
        [
            {"vote_id": 1, "member_id": 1, "group_code": "A", "position": "FOR"},
            {"vote_id": 1, "member_id": 2, "group_code": "A", "position": "FOR"},
            {"vote_id": 1, "member_id": 3, "group_code": "A", "position": "AGAINST"},
            {"vote_id": 1, "member_id": 4, "group_code": "A", "position": "DID_NOT_VOTE"},
        ]
    )

    result = get_group_line(member_votes)

    assert len(result) == 1
    assert result.iloc[0]["group_position"] == "FOR"
    assert result.iloc[0]["group_position_count"] == 2
    assert result.iloc[0]["group_participated_count"] == 3


def test_group_line_tie_creates_no_group_position():
    member_votes = pd.DataFrame(
        [
            {"vote_id": 1, "member_id": 1, "group_code": "A", "position": "FOR"},
            {"vote_id": 1, "member_id": 2, "group_code": "A", "position": "AGAINST"},
        ]
    )

    result = get_group_line(member_votes)

    assert len(result) == 0


def test_rebellion_index():
    member_votes = pd.DataFrame(
        [
            {"vote_id": 1, "member_id": 1, "group_code": "A", "country_code": "ITA", "position": "FOR"},
            {"vote_id": 1, "member_id": 2, "group_code": "A", "country_code": "ITA", "position": "FOR"},
            {"vote_id": 1, "member_id": 3, "group_code": "A", "country_code": "ITA", "position": "AGAINST"},
            {"vote_id": 2, "member_id": 1, "group_code": "A", "country_code": "ITA", "position": "AGAINST"},
            {"vote_id": 2, "member_id": 2, "group_code": "A", "country_code": "ITA", "position": "AGAINST"},
            {"vote_id": 2, "member_id": 3, "group_code": "A", "country_code": "ITA", "position": "FOR"},
        ]
    )
    members = pd.DataFrame(
        [
            {"id": 1, "first_name": "A", "last_name": "One", "country_code": "ITA"},
            {"id": 2, "first_name": "B", "last_name": "Two", "country_code": "ITA"},
            {"id": 3, "first_name": "C", "last_name": "Three", "country_code": "ITA"},
        ]
    )

    metrics = compute_mep_metrics(member_votes, members)
    mep_3 = metrics[metrics["member_id"] == 3].iloc[0]

    assert mep_3["rebellions"] == 2
    assert mep_3["rebellion_denominator"] == 2
    assert mep_3["rebellion_index"] == 1.0
