"""Proactive Alerts page: prioritized (High/Medium/Low) alerts generated
from the current digital twin state."""
from __future__ import annotations

import streamlit as st
from sqlalchemy import select

from database.database import get_session
from database.models import Alert
from ui.common import ensure_twin, get_current_farm, risk_badge, t

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def render() -> None:
    farm = get_current_farm()
    st.title("🚨 Alerts")

    c1, c2 = st.columns([3, 1])
    with c2:
        if st.button("🔄 Check for new alerts"):
            ensure_twin(force_refresh=True)
            st.rerun()

    with get_session() as session:
        stmt = select(Alert).where(Alert.farm_id == farm.id).order_by(Alert.created_at.desc()).limit(50)
        alerts = session.execute(stmt).scalars().all()
        alerts = sorted(alerts, key=lambda a: (PRIORITY_ORDER.get(a.priority, 3), -a.created_at.timestamp()))
        alerts = [{"id": a.id, "priority": a.priority, "category": a.category,
                   "message": a.message, "is_read": a.is_read, "created_at": a.created_at} for a in alerts]

    if not alerts:
        st.success("No alerts - everything looks normal.")
        return

    for a in alerts:
        col1, col2 = st.columns([5, 1])
        with col1:
            st.markdown(
                f'<div class="farmtwin-card">{risk_badge(a["priority"])} '
                f'<span style="font-size:0.78rem;color:#5b6b5b;">{a["created_at"]:%Y-%m-%d %H:%M} · {a["category"].title()}</span>'
                f'<h4 style="margin-top:6px;">{t(a["message"])}</h4></div>',
                unsafe_allow_html=True,
            )
        with col2:
            if not a["is_read"] and st.button("Mark read", key=f"read_{a['id']}"):
                _mark_read(a["id"])
                st.rerun()


def _mark_read(alert_id: int) -> None:
    with get_session() as session:
        alert = session.get(Alert, alert_id)
        if alert:
            alert.is_read = True
