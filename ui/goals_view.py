"""
Module 6: Savings Goals Tracker
Tracks target savings goals, current saved amounts, deadlines, and visual progress.
"""

from datetime import date, timedelta
import html
import sqlite3
import streamlit as st

from analytics import calculate_goals_progress
from config import COLORS
from database import SpendWiseDB
from ui.styles import render_page_header, set_flash
from utils import ValidationError, format_inr


def render_savings_goals(db: SpendWiseDB) -> None:
    """Render savings goals management and progress tracking."""
    render_page_header("Savings Goals")

    with st.expander("Create New Savings Goal", expanded=False):
        with st.form("add_goal_form", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1.2])
            with c1:
                g_name = st.text_input("Goal Name", placeholder="e.g., Emergency Fund, New Laptop")
            with c2:
                g_target = st.number_input("Target Amount (₹)", min_value=0.0, value=25000.0, step=500.0, format="%.2f")
            with c3:
                g_current = st.number_input("Current Saved (₹)", min_value=0.0, value=0.0, step=500.0, format="%.2f")
            with c4:
                g_deadline = st.date_input("Deadline", value=date.today() + timedelta(days=90))

            g_notes = st.text_input("Notes (Optional)", placeholder="Brief description of this goal")
            if st.form_submit_button("Add Savings Goal", type="primary", use_container_width=True):
                try:
                    with st.spinner("Creating savings goal..."):
                        db.add_savings_goal(g_name, g_target, g_current, g_deadline, g_notes)
                    set_flash(f"Savings goal '{g_name}' created.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("A savings goal with this name already exists.")
                except ValidationError as exc:
                    st.error(str(exc))

    raw_goals = db.get_savings_goals()
    goals_df = calculate_goals_progress(raw_goals)

    if goals_df.empty:
        st.info("No savings goals configured yet. Expand 'Create New Savings Goal' above to add one.")
        return

    for _, row in goals_df.iterrows():
        pct = float(row["progress_pct"])
        status = row["status"]
        days_left = int(row["days_remaining"])

        if status == "Completed":
            badge_cls = "sw-badge-ok"
            bar_color = COLORS["success"]
        elif status == "Overdue":
            badge_cls = "sw-badge-danger"
            bar_color = COLORS["danger"]
        else:
            badge_cls = "sw-badge-warn" if days_left <= 30 else "sw-badge-ok"
            bar_color = COLORS["chart_expense"]

        days_label = (
            "Goal reached"
            if status == "Completed"
            else f"{abs(days_left)} day(s) overdue"
            if days_left < 0
            else f"{days_left} day(s) left"
        )

        col_info, col_actions = st.columns([4, 2])
        with col_info:
            st.markdown(
                f"""
                <div class="sw-panel">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
                        <span style="font-weight:600; font-size:1.02rem; color:{COLORS['text_primary']};">
                            {html.escape(str(row['name']))}
                        </span>
                        <span class="sw-badge {badge_cls}">{html.escape(status)} &bull; {pct:.1f}%</span>
                    </div>
                    <div style="background-color:#000000; border-radius:999px; height:10px; overflow:hidden; margin-bottom:0.5rem;">
                        <div style="width:{min(pct, 100.0):.1f}%; background-color:{bar_color}; height:100%; border-radius:999px;"></div>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.84rem; color:{COLORS['text_secondary']};">
                        <span>Saved: <b style="color:{COLORS['text_primary']};">{format_inr(row['current_amount'])}</b> / {format_inr(row['target_amount'])}</span>
                        <span>Deadline: {row['deadline']} ({html.escape(days_label)})</span>
                    </div>
                    <div style="font-size:0.8rem; color:{COLORS['text_secondary']}; margin-top:0.3rem;">
                        Remaining: {format_inr(row['remaining_amount'])} {('• ' + html.escape(row['notes'])) if row['notes'] else ''}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_actions:
            with st.form(f"update_goal_{int(row['id'])}"):
                new_saved = st.number_input(
                    "Update Saved Amount (₹)",
                    min_value=0.0,
                    value=float(row["current_amount"]),
                    step=500.0,
                    format="%.2f",
                    key=f"goal_amt_{int(row['id'])}",
                )
                u_col, d_col = st.columns(2)
                with u_col:
                    upd = st.form_submit_button("Update", use_container_width=True)
                with d_col:
                    rem = st.form_submit_button("Delete", use_container_width=True)

                if upd:
                    try:
                        with st.spinner("Updating savings goal..."):
                            db.update_savings_goal(
                                goal_id=int(row["id"]),
                                name=str(row["name"]),
                                target_amount=float(row["target_amount"]),
                                current_amount=new_saved,
                                deadline=str(row["deadline"]),
                                notes=str(row["notes"]),
                            )
                        set_flash(f"Updated '{row['name']}' saved amount.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))
                if rem:
                    with st.spinner("Deleting savings goal..."):
                        db.delete_savings_goal(int(row["id"]))
                    set_flash(f"Deleted savings goal '{row['name']}'.", icon="🗑️")
                    st.rerun()
