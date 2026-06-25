from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROCESSED_DIR = Path("data/processed")

GROUP_COLORS = {
    "PPE": "#1f77b4",
    "EPP": "#1f77b4",
    "S_D": "#d62728",
    "RENEW": "#ff7f0e",
    "VERTS_ALE": "#2ca02c",
    "GREENS_EFA": "#2ca02c",
    "GUE_NGL": "#8c564b",
    "THE_LEFT": "#8c564b",
    "ECR": "#17becf",
    "ID": "#9467bd",
    "PFE": "#9467bd",
    "ESN": "#7f7f7f",
    "NI": "#bcbd22",
}

POSITION_COLORS = {
    "FOR": "#2ca02c",
    "AGAINST": "#d62728",
    "ABSTENTION": "#ffbf00",
    "DID_NOT_VOTE": "#bdbdbd",
    "UNKNOWN": "#eeeeee",
}


def load_processed() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    required = ["mep_layout.csv", "votes.csv", "member_votes.csv", "vote_stats.csv"]
    missing = [name for name in required if not (PROCESSED_DIR / name).exists()]
    if missing:
        st.error(
            "Processed data missing. Run this first from the project root:\n\n"
            "python -m src.build_dataset"
        )
        st.stop()

    layout = pd.read_csv(PROCESSED_DIR / "mep_layout.csv")
    votes = pd.read_csv(PROCESSED_DIR / "votes.csv")
    member_votes = pd.read_csv(PROCESSED_DIR / "member_votes.csv")
    vote_stats = pd.read_csv(PROCESSED_DIR / "vote_stats.csv")
    return layout, votes, member_votes, vote_stats


def vote_label(row: pd.Series) -> str:
    date = str(row.get("timestamp", ""))[:10]
    title = row.get("display_title") or row.get("procedure_title") or "Untitled vote"
    return f"{date} — {title} [#{row['id']}]"


def main() -> None:
    st.set_page_config(page_title="EU Parliament Hemicycle Explorer", layout="wide")

    layout, votes, member_votes, vote_stats = load_processed()

    st.title("EU Parliament Hemicycle Explorer")
    st.caption("Prototype: stylized hemicycle, MEP metrics, and roll-call vote coloring.")

    with st.sidebar:
        st.header("Controls")
        mode = st.radio("Color mode", ["Political group", "Selected vote"])

        selected_vote_id = None
        selected_vote_row = None

        if mode == "Selected vote":
            votes_for_select = votes.copy()
            if "is_main" in votes_for_select.columns:
                main_votes = votes_for_select[votes_for_select["is_main"].astype(str).str.lower().isin(["true", "1"])]
                if len(main_votes) > 0:
                    votes_for_select = main_votes

            votes_for_select = votes_for_select.sort_values("timestamp", ascending=False).head(500)
            labels = {vote_label(row): int(row["id"]) for _, row in votes_for_select.iterrows()}
            selected_label = st.selectbox("Vote", list(labels.keys()))
            selected_vote_id = labels[selected_label]
            selected_vote_row = votes[votes["id"] == selected_vote_id].iloc[0]

    plot_df = layout.copy()

    if mode == "Selected vote" and selected_vote_id is not None:
        selected_votes = member_votes[member_votes["vote_id"] == selected_vote_id][["member_id", "position"]]
        plot_df = plot_df.merge(selected_votes, on="member_id", how="left")
        plot_df["position"] = plot_df["position"].fillna("UNKNOWN")
        color_col = "position"
        color_map = POSITION_COLORS
        legend_title = "Vote position"
    else:
        color_col = "group_code"
        color_map = GROUP_COLORS
        legend_title = "Political group"

    left, right = st.columns([3, 1])

    with left:
        fig = px.scatter(
            plot_df,
            x="x",
            y="y",
            color=color_col,
            color_discrete_map=color_map,
            hover_name="full_name",
            hover_data={
                "member_id": True,
                "country_code": True,
                "group_label": True,
                "attendance_rate": ":.1%",
                "rebellion_index": ":.1%",
                "x": False,
                "y": False,
            },
            custom_data=["member_id"],
        )
        fig.update_traces(marker=dict(symbol="square", size=10, line=dict(width=0.4, color="black")))
        fig.update_layout(
            height=760,
            showlegend=True,
            legend_title_text=legend_title,
            xaxis=dict(visible=False),
            yaxis=dict(visible=False, scaleanchor="x", scaleratio=1),
            margin=dict(l=10, r=10, t=10, b=10),
            plot_bgcolor="white",
        )

        selection = st.plotly_chart(
            fig,
            use_container_width=True,
            on_select="rerun",
            selection_mode="points",
        )

    with right:
        if mode == "Selected vote" and selected_vote_id is not None:
            st.subheader("Vote stats")
            st.write(f"**Vote ID:** {selected_vote_id}")
            if selected_vote_row is not None:
                st.write(f"**Date:** {str(selected_vote_row.get('timestamp', ''))[:10]}")
                st.write(f"**Title:** {selected_vote_row.get('display_title') or 'Untitled vote'}")

            stats_row = vote_stats[vote_stats["vote_id"] == selected_vote_id]
            if len(stats_row) > 0:
                sr = stats_row.iloc[0]
                st.metric("FOR", int(sr["FOR"]))
                st.metric("AGAINST", int(sr["AGAINST"]))
                st.metric("ABSTENTION", int(sr["ABSTENTION"]))
                st.metric("DID NOT VOTE", int(sr["DID_NOT_VOTE"]))
        else:
            st.subheader("Dataset summary")
            st.metric("MEPs shown", len(plot_df))
            st.metric("Mean attendance", f"{plot_df['attendance_rate'].mean():.1%}")
            st.metric("Mean rebellion", f"{plot_df['rebellion_index'].mean():.1%}")

        st.divider()
        st.subheader("Selected MEP")

        selected_member_id = None
        try:
            points = selection["selection"]["points"]
            if points:
                selected_member_id = int(points[0]["customdata"][0])
        except Exception:
            selected_member_id = None

        # Fallback selector because click selection support depends on Streamlit version/browser.
        names = plot_df.sort_values("full_name")[["member_id", "full_name"]].dropna()
        fallback_label_map = {f"{row.full_name} [{int(row.member_id)}]": int(row.member_id) for row in names.itertuples()}
        fallback = st.selectbox("Or search/select a MEP", ["—"] + list(fallback_label_map.keys()))
        if fallback != "—":
            selected_member_id = fallback_label_map[fallback]

        if selected_member_id is not None:
            mep = plot_df[plot_df["member_id"] == selected_member_id].iloc[0]
            st.write(f"**{mep['full_name']}**")
            st.write(f"Country: `{mep['country_code']}`")
            st.write(f"Group: `{mep['group_label']}`")
            st.metric("Attendance", f"{mep['attendance_rate']:.1%}")
            st.metric("Abstention rate", f"{mep['abstention_rate']:.1%}")
            st.metric("Rebellion index", f"{mep['rebellion_index']:.1%}")
            st.metric("Group loyalty", f"{mep['group_loyalty']:.1%}")
        else:
            st.info("Click a square or select a MEP from the dropdown.")


if __name__ == "__main__":
    main()
