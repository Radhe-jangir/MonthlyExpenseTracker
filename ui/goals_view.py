"""
Module 6: Savings Goals Page
Create, edit, fund, track, and delete financial savings goals with visual
completion progress, remaining amounts, and motivating empty states.
"""

from datetime import date, timedelta
import html
import sqlite3
import streamlit as st

from analytics import calculate_goals_progress
from database import SpendWiseDB
from ui.styles import (
    get_active_palette,
    render_kpi_card,
    render_page_header,
    set_flash,
)
from utils import ValidationError, format_inr


def render_savings_goals(db: SpendWiseDB) -> None:
    """Render savings goals management and progress tracking."""
    c = get_active_palette()
    render_page_header(
        "Savings Goals",
        "Set financial targets, record deposits, and track completion progress over time.",
    )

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
        st.markdown(
            """
            <div class="sw-empty-card">
                <div class="sw-empty-title">Start Building Your First Savings Milestone</div>
                <div class="sw-empty-desc">
                    Whether it is an emergency reserve, a laptop upgrade, or an exam fund,
                    expand <b>Create New Savings Goal</b> above to track every rupee toward your target.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Summary KPIs for Goals
    total_target = float(goals_df["target_amount"].sum())
    total_saved = float(goals_df["current_amount"].sum())
    total_rem = float(goals_df["remaining_amount"].sum())
    overall_pct = round(min((total_saved / total_target) * 100.0, 100.0), 1) if total_target > 0 else 0.0

    gk1, gk2, gk3, gk4 = st.columns(4)
    with gk1:
        render_kpi_card("Total Targets", format_inr(total_target), f"{len(goals_df)} active goal(s)", c["accent_primary"], "🏆")
    with gk2:
        render_kpi_card("Current Savings", format_inr(total_saved), "Across all goals", c["success"], "💰")
    with gk3:
        render_kpi_card("Remaining to Save", format_inr(total_rem), "Total shortfall", c["warning"], "⏳")
    with gk4:
        render_kpi_card("Overall Completion", f"{overall_pct:.1f}%", "Weighted progress", c["accent_secondary"], "📊")

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    for _, row in goals_df.iterrows():
        pct = float(row["progress_pct"])
        status = row["status"]
        days_left = int(row["days_remaining"])

        if status == "Completed":
            badge_cls = "sw-badge-ok"
            bar_color = c["success"]
        elif status == "Overdue":
            badge_cls = "sw-badge-danger"
            bar_color = c["danger"]
        else:
            badge_cls = "sw-badge-warn" if days_left <= 30 else "sw-badge-ok"
            bar_color = c["accent_primary"]

        days_label = (
            "Goal reached"
            if status == "Completed"
            else f"{abs(days_left)} day(s) overdue"
            if days_left < 0
            else f"{days_left} day(s) left"
        )

        col_info, col_actions = st.columns([3.8, 2.2])
        with col_info:
            st.markdown(
                f"""
                <div class="sw-panel">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
                        <span style="font-weight:700; font-size:1.05rem; color:{c['text_primary']};">
                            {html.escape(str(row['name']))}
                        </span>
                        <span class="sw-badge {badge_cls}">{html.escape(status)} &bull; {pct:.1f}%</span>
                    </div>
                    <div style="background-color:{c['bg_primary']}; border-radius:999px; height:10px; overflow:hidden; margin-bottom:0.55rem;">
                        <div style="width:{min(pct, 100.0):.1f}%; background-color:{bar_color}; height:100%; border-radius:999px;"></div>
                    </div>
                    <div style="display:flex; flex-wrap:wrap; justify-content:space-between; gap:0.5rem; font-size:0.84rem; color:{c['text_secondary']};">
                        <span>Current Savings: <b style="color:{c['text_primary']};">{format_inr(row['current_amount'])}</b> / {format_inr(row['target_amount'])}</span>
                        <span>Deadline: {row['deadline']} ({html.escape(days_label)})</span>
                    </div>
                    <div style="font-size:0.82rem; color:{c['text_secondary']}; margin-top:0.35rem;">
                        Remaining: <b style="color:{c['text_primary']};">{format_inr(row['remaining_amount'])}</b> {('• ' + html.escape(row['notes'])) if row['notes'] else ''}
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
                    upd = st.form_submit_button("Update", type="primary", use_container_width=True)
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

            with st.expander("Edit Goal Details", expanded=False):
                with st.form(f"edit_full_goal_{int(row['id'])}"):
                    eg_name = st.text_input("Name", value=str(row["name"]), key=f"eg_name_{int(row['id'])}")
                    eg_target = st.number_input(
                        "Target (₹)",
                        min_value=0.0,
                        value=float(row["target_amount"]),
                        step=500.0,
                        format="%.2f",
                        key=f"eg_target_{int(row['id'])}",
                    )
                    eg_dead = st.date_input(
                        "Deadline",
                        value=date.fromisoformat(str(row["deadline"])),
                        key=f"eg_dead_{int(row['id'])}",
                    )
                    eg_notes = st.text_input("Notes", value=str(row["notes"]), key=f"eg_notes_{int(row['id'])}")
                    if st.form_submit_button("Save Goal Changes", use_container_width=True):
                        try:
                            with st.spinner("Saving goal details..."):
                                db.update_savings_goal(
                                    goal_id=int(row["id"]),
                                    name=eg_name,
                                    target_amount=eg_target,
                                    current_amount=float(row["current_amount"]),
                                    deadline=eg_dead,
                                    notes=eg_notes,
                                )
                            set_flash(f"Goal '{eg_name}' updated.")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Another savings goal already uses this name.")
                        except ValidationError as exc:
                            st.error(str(exc))
