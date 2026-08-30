"""Feedback & Learning page: shows farmer feedback history and how the
adaptive learning mechanism has adjusted recommendation weights over time."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import select

from database.database import get_session
from database.models import Feedback
from learning.adaptive_learning import get_learning_summary
from ui.common import get_current_farm, t, technical_mode


def render() -> None:
    farm = get_current_farm()
    st.title("🔄 Feedback & Adaptive Learning")
    st.caption("Recommendation → Farmer Action → Outcome → Reward → Updated Weight → Improved Future Recommendation")

    with get_session() as session:
        stmt = select(Feedback).where(Feedback.farm_id == farm.id).order_by(Feedback.created_at.desc())
        rows = session.execute(stmt).scalars().all()
        feedback_rows = [{"useful": r.useful, "followed": r.followed, "outcome": r.outcome,
                           "created_at": r.created_at, "recommendation_id": r.recommendation_id} for r in rows]

    if not feedback_rows:
        st.info("No feedback submitted yet. Give feedback on the **Recommendations** page to see adaptive "
                "learning in action here.")
        return

    c1, c2, c3 = st.columns(3)
    useful_pct = round(100 * sum(1 for r in feedback_rows if r["useful"]) / len(feedback_rows))
    followed_pct = round(100 * sum(1 for r in feedback_rows if r["followed"]) / len(feedback_rows))
    improved_pct = round(100 * sum(1 for r in feedback_rows if r["outcome"] == "improved") / len(feedback_rows))
    c1.metric(t("Found useful"), f"{useful_pct}%")
    c2.metric(t("Followed advice"), f"{followed_pct}%")
    c3.metric(t("Outcomes improved"), f"{improved_pct}%")

    st.subheader(t("📈 Learned Recommendation Weights"))
    summary = get_learning_summary(farm.id)
    if summary:
        st.plotly_chart(_weight_chart(summary), use_container_width=True)
        if technical_mode():
            st.dataframe(summary, use_container_width=True)
    else:
        st.caption("No learning history yet.")

    st.subheader(t("🗒️ Feedback History"))
    for r in feedback_rows[:20]:
        st.write(
            f"{r['created_at']:%Y-%m-%d %H:%M} — "
            f"{'👍' if r['useful'] else '👎'} · "
            f"{'Followed' if r['followed'] else 'Not followed'} · "
            f"Outcome: {r['outcome'].replace('_',' ').title()}"
        )


def _weight_chart(summary: list[dict]) -> go.Figure:
    by_type: dict[str, list[float]] = {}
    for row in reversed(summary):  # chronological
        by_type.setdefault(row["recommendation_type"], []).append(row["new_weight"])

    fig = go.Figure()
    for rtype, weights in by_type.items():
        fig.add_trace(go.Scatter(y=weights, mode="lines+markers", name=rtype.replace("_", " ").title()))
    fig.update_layout(height=320, yaxis_title="Learned weight (x confidence)", xaxis_title="Feedback event #",
                       legend=dict(orientation="h", y=-0.25))
    return fig
