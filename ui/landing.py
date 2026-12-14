"""
Public-Facing SaaS Landing Page for SpendWise.
Features a sticky blurred navbar, hero with live/sample dashboard preview,
6 feature cards, 3-step workflow, benefits, interactive FAQ, final CTA, and footer.
"""

from datetime import date
import html
import pandas as pd
import plotly.express as px
import streamlit as st

from analytics import calculate_expense_by_category, calculate_monthly_kpis
from config import APP_NAME, APP_TAGLINE, CHART_PALETTE
from database import SpendWiseDB
from ui.styles import apply_plotly_theme, get_active_palette, get_active_theme, set_flash
from utils import current_month_str, format_inr


def _enter_app(target_page: str = "Dashboard") -> None:
    st.session_state["view_mode"] = "app"
    st.session_state["nav_page"] = target_page


def _toggle_theme() -> None:
    curr = get_active_theme()
    st.session_state["theme_mode"] = "light" if curr == "dark" else "dark"


def render_landing_page(db: SpendWiseDB) -> None:
    """Render the complete SpendWise SaaS landing page."""
    c = get_active_palette()
    theme_mode = get_active_theme()
    toggle_label = "☀️ Light" if theme_mode == "dark" else "🌙 Dark"

    # ------------------------------------------------------------------
    # 1. Sticky Glassmorphic Navbar
    # ------------------------------------------------------------------
    with st.container(key="landing_sticky_nav"):
        n_brand, n_links, n_theme, n_login, n_cta = st.columns([1.4, 2.8, 0.9, 0.9, 1.2])
        with n_brand:
            st.markdown(
                f"<div style='display:flex; align-items:center; gap:0.55rem; padding-top:0.3rem;'>"
                f"<span style='display:inline-flex; align-items:center; justify-content:center; width:30px; height:30px; "
                f"border-radius:8px; background:{c['accent_primary']}; color:#FFFFFF; font-weight:800; font-size:0.95rem;'>₹</span>"
                f"<span style='font-size:1.2rem; font-weight:700; color:{c['text_primary']}; letter-spacing:-0.02em;'>{APP_NAME}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
        with n_links:
            st.markdown(
                """
                <div class="sw-nav-links">
                    <a href="#features">Features</a>
                    <a href="#how-it-works">How It Works</a>
                    <a href="#benefits">Benefits</a>
                    <a href="#faq">FAQ</a>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with n_theme:
            st.button(toggle_label, key="landing_theme_toggle", use_container_width=True, on_click=_toggle_theme)
        with n_login:
            if st.button("Login", key="landing_login_btn", use_container_width=True):
                st.session_state["show_login_box"] = not st.session_state.get("show_login_box", False)
        with n_cta:
            st.button(
                "Get Started",
                key="landing_nav_cta",
                type="primary",
                use_container_width=True,
                on_click=_enter_app,
                args=("Dashboard",),
            )

    # Optional inline Workspace Profile / Login Box (non-intrusive, local-first)
    if st.session_state.get("show_login_box", False):
        with st.container(border=True):
            st.markdown(f"**Workspace Sign-In** — Personalize your local {APP_NAME} dashboard")
            lc1, lc2, lc3 = st.columns([2.2, 1.2, 1])
            with lc1:
                name_input = st.text_input(
                    "Your Name (optional)",
                    value=st.session_state.get("user_display_name", ""),
                    placeholder="e.g., Radhe, Priya, Student Demo",
                    key="login_name_input",
                )
            with lc2:
                st.markdown("<div style='height:1.7rem;'></div>", unsafe_allow_html=True)
                if st.button("Continue to Dashboard", type="primary", use_container_width=True):
                    cleaned = name_input.strip()
                    st.session_state["user_display_name"] = cleaned
                    st.session_state["show_login_box"] = False
                    set_flash(f"Welcome{', ' + cleaned if cleaned else ''}!")
                    _enter_app("Dashboard")
                    st.rerun()
            with lc3:
                st.markdown("<div style='height:1.7rem;'></div>", unsafe_allow_html=True)
                if st.button("Cancel", key="login_cancel_btn", use_container_width=True):
                    st.session_state["show_login_box"] = False
                    st.rerun()

    # ------------------------------------------------------------------
    # 2. Hero Section + Right-Side Dashboard Preview
    # ------------------------------------------------------------------
    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)
    hero_left, hero_right = st.columns([1.15, 1.05], gap="large")

    with hero_left:
        st.markdown(
            f"""
            <div class="sw-hero-badge">Personal Finance Command Center • INR (₹)</div>
            <h1 class="sw-hero-h1">Take Control of Your Money. Build Better Financial Habits.</h1>
            <p class="sw-hero-sub">
                Track your spending, manage monthly budgets, and achieve your savings goals with one
                simple personal finance dashboard.
            </p>
            """,
            unsafe_allow_html=True,
        )

        cta1, cta2, _ = st.columns([1.2, 1.3, 1.2])
        with cta1:
            if st.button("Get Started", key="hero_get_started", type="primary", use_container_width=True):
                _enter_app("Dashboard")
                st.rerun()
        with cta2:
            if st.button("Explore Dashboard", key="hero_explore_dash", use_container_width=True):
                if not db.has_any_data():
                    with st.spinner("Loading demo workspace..."):
                        db.seed_sample_data(reference_date=date.today(), replace_existing=True)
                    set_flash("Loaded sample workspace to explore!")
                _enter_app("Dashboard")
                st.rerun()

        st.markdown(
            f"""
            <div style="display:flex; flex-wrap:wrap; gap:1.2rem; margin-top:1.35rem; color:{c['text_secondary']}; font-size:0.84rem;">
                <span>&#10003; Local SQLite Persistence</span>
                <span>&#10003; 80% &amp; 100% Budget Alerts</span>
                <span>&#10003; CSV &amp; PDF Statements</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with hero_right:
        # Compute live figures if DB has records; otherwise show clearly labelled sample preview
        all_txns = db.get_transactions()
        curr_month = current_month_str()
        if not all_txns.empty:
            kpis = calculate_monthly_kpis(all_txns, curr_month)
            cat_df = calculate_expense_by_category(all_txns, month=curr_month)
            preview_badge = "Live Workspace Preview"
        else:
            kpis = {
                "total_income": 38000.0,
                "total_expenses": 23340.0,
                "net_balance": 14660.0,
                "savings_rate": 38.6,
                "has_income": True,
            }
            cat_df = pd.DataFrame(
                [
                    {"category": "Rent & Housing", "total_amount": 9500.0},
                    {"category": "Food & Dining", "total_amount": 3450.0},
                    {"category": "Groceries", "total_amount": 2550.0},
                    {"category": "Shopping", "total_amount": 2100.0},
                    {"category": "Education", "total_amount": 1950.0},
                ]
            )
            preview_badge = "Sample Preview (Fictional INR)"

        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.7rem;">
                    <span style="font-weight:700; font-size:0.95rem; color:{c['text_primary']};">{APP_NAME} Overview</span>
                    <span class="sw-badge sw-badge-ok">{html.escape(preview_badge)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            pm1, pm2 = st.columns(2)
            with pm1:
                st.markdown(
                    f"<div class='sw-kpi-card' style='padding:0.75rem;'>"
                    f"<div class='sw-kpi-label'>Monthly Income</div>"
                    f"<div class='sw-kpi-value' style='font-size:1.25rem; color:{c['success']};'>{format_inr(kpis['total_income'])}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            with pm2:
                st.markdown(
                    f"<div class='sw-kpi-card' style='padding:0.75rem;'>"
                    f"<div class='sw-kpi-label'>Total Expenses</div>"
                    f"<div class='sw-kpi-value' style='font-size:1.25rem; color:{c['danger']};'>{format_inr(kpis['total_expenses'])}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
            pm3, pm4 = st.columns(2)
            with pm3:
                st.markdown(
                    f"<div class='sw-kpi-card' style='padding:0.75rem;'>"
                    f"<div class='sw-kpi-label'>Net Balance</div>"
                    f"<div class='sw-kpi-value' style='font-size:1.25rem;'>{format_inr(kpis['net_balance'])}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            with pm4:
                rate_str = f"{kpis['savings_rate']:.1f}%" if kpis["has_income"] else "0.0%"
                st.markdown(
                    f"<div class='sw-kpi-card' style='padding:0.75rem;'>"
                    f"<div class='sw-kpi-label'>Savings Rate</div>"
                    f"<div class='sw-kpi-value' style='font-size:1.25rem; color:{c['accent_secondary']};'>{rate_str}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            if not cat_df.empty:
                fig_prev = px.pie(
                    cat_df,
                    names="category",
                    values="total_amount",
                    hole=0.58,
                    color_discrete_sequence=CHART_PALETTE,
                )
                fig_prev.update_traces(
                    textposition="inside",
                    textinfo="percent",
                    insidetextfont=dict(color="#FFFFFF", size=11),
                    hovertemplate="<b>%{label}</b><br>₹%{value:,.2f}<extra></extra>",
                )
                apply_plotly_theme(fig_prev, height=225, theme_mode=theme_mode)
                fig_prev.update_layout(margin=dict(l=8, r=8, t=12, b=8))
                st.plotly_chart(fig_prev, use_container_width=True)

    # ------------------------------------------------------------------
    # 3. Features Section
    # ------------------------------------------------------------------
    st.markdown("<div id='features' style='height: 2.2rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sw-section-kicker">Core Capabilities</div>
        <h2 class="sw-section-heading">Everything You Need to Master Personal Finance</h2>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)

    features = [
        ("💳", "Expense Tracking", "Log daily expenses by category and payment method in seconds with instant validation."),
        ("💰", "Income Management", "Record stipends, salaries, and freelance earnings separately without skewing expenses."),
        ("🎯", "Monthly Budget Planning", "Set category limits and get proactive alerts at 80% warning and 100% exceeded."),
        ("📊", "Financial Analytics", "Visualize monthly spending trends, category shares, averages, and month-over-month shifts."),
        ("📄", "Monthly Reports", "Export clean UTF-8 CSV spreadsheets and formatted ReportLab A4 PDF statements anytime."),
        ("🏆", "Savings Goals", "Set target amounts and deadlines, track deposits, and monitor completion progress visually."),
    ]
    for row_start in (0, 3):
        cols = st.columns(3, gap="medium")
        for idx, (icon, title, desc) in enumerate(features[row_start : row_start + 3]):
            with cols[idx]:
                st.markdown(
                    f"""
                    <div class="sw-feature-card">
                        <div class="sw-feature-icon">{icon}</div>
                        <div class="sw-feature-title">{html.escape(title)}</div>
                        <div class="sw-feature-desc">{html.escape(desc)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # 4. How It Works
    # ------------------------------------------------------------------
    st.markdown("<div id='how-it-works' style='height: 2rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sw-section-kicker">Simple Workflow</div>
        <h2 class="sw-section-heading">How SpendWise Works</h2>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)

    steps = [
        ("1", "Add Your Transactions", "Enter income and expense records with date, category, payment method, and notes."),
        ("2", "Monitor Your Spending", "Watch live KPIs, category breakdowns, and automatic 80% / 100% budget alerts update."),
        ("3", "Achieve Your Financial Goals", "Spot leaks with analytics, export monthly PDF reports, and fund your savings targets."),
    ]
    s_cols = st.columns(3, gap="medium")
    for idx, (num, title, desc) in enumerate(steps):
        with s_cols[idx]:
            st.markdown(
                f"""
                <div class="sw-feature-card">
                    <div class="sw-step-num">{num}</div>
                    <div class="sw-feature-title">{html.escape(title)}</div>
                    <div class="sw-feature-desc">{html.escape(desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------------
    # 5. Benefits Section
    # ------------------------------------------------------------------
    st.markdown("<div id='benefits' style='height: 2.2rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sw-section-kicker">Why Students &amp; Individuals Choose SpendWise</div>
        <h2 class="sw-section-heading">Built for Clarity and Consistency</h2>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)

    benefits = [
        ("🔍", "Understand Where Your Money Goes", "See exact INR totals per category and payment method without messy spreadsheets."),
        ("🛡️", "Avoid Unnecessary Spending", "Early 80% budget warnings help you adjust discretionary spending before the month ends."),
        ("📈", "Track Monthly Financial Progress", "Compare income, expenses, and savings rate month over month with clear deltas."),
        ("🌱", "Build Consistent Savings Habits", "Turn surplus cash into measurable progress toward your emergency fund or laptop goal."),
    ]
    b_cols = st.columns(2, gap="medium")
    for idx, (icon, title, desc) in enumerate(benefits):
        with b_cols[idx % 2]:
            st.markdown(
                f"""
                <div class="sw-panel">
                    <div style="display:flex; gap:0.85rem; align-items:flex-start;">
                        <div class="sw-feature-icon" style="margin-bottom:0; flex-shrink:0;">{icon}</div>
                        <div>
                            <div class="sw-feature-title">{html.escape(title)}</div>
                            <div class="sw-feature-desc">{html.escape(desc)}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------------
    # 6. FAQ Section
    # ------------------------------------------------------------------
    st.markdown("<div id='faq' style='height: 2rem;'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sw-section-kicker">Common Questions</div>
        <h2 class="sw-section-heading">Frequently Asked Questions</h2>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

    faqs = [
        (
            "What is SpendWise and who is it designed for?",
            "SpendWise is an independent personal finance dashboard designed for students, young professionals, and individuals to track INR income, expenses, monthly budgets, and savings goals.",
        ),
        (
            "Where is my financial data stored?",
            "All records are stored locally in a structured SQLite database (data/spendwise.db) using parameterized queries and strict validation checks. Your entries persist across page refreshes.",
        ),
        (
            "Are the pre-loaded sample numbers real?",
            "No. The optional demonstration dataset contains purely fictional INR transactions labelled [Sample]. You can load it for testing or clear it at any time with confirmation.",
        ),
        (
            "How do budget warnings work?",
            "For every monthly category budget, SpendWise computes actual category expenses divided by the budget limit. It triggers a warning at 80% utilisation and an exceeded alert at 100%+.",
        ),
        (
            "Can I export my monthly financial statements?",
            "Yes. The Reports page lets you export filtered monthly or full-ledger CSV files as well as formatted A4 PDF monthly statements generated with ReportLab.",
        ),
    ]
    for question, answer in faqs:
        with st.expander(question):
            st.write(answer)

    # ------------------------------------------------------------------
    # 7. Final CTA Banner
    # ------------------------------------------------------------------
    st.markdown(
        f"""
        <div class="sw-cta-banner">
            <h2 style="font-size:1.9rem; font-weight:800; color:{c['text_primary']}; margin:0 0 0.5rem 0;">
                Your Financial Journey Starts Here.
            </h2>
            <p style="color:{c['text_secondary']}; margin:0 auto 0 auto; max-width:520px; font-size:0.96rem;">
                Open the command center, record your first transaction, and stay ahead of every monthly budget.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, cta_mid, _ = st.columns([1.4, 1.2, 1.4])
    with cta_mid:
        if st.button("Start Tracking for Free", key="landing_final_cta", type="primary", use_container_width=True):
            _enter_app("Dashboard")
            st.rerun()

    # ------------------------------------------------------------------
    # 8. Footer (No invented social links or contact details)
    # ------------------------------------------------------------------
    st.markdown(
        f"""
        <div class="sw-footer">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:1rem;">
                <div>
                    <strong style="color:{c['text_primary']}; font-size:1rem;">{APP_NAME}</strong>
                    <span style="margin-left:0.6rem;">{APP_TAGLINE}</span>
                </div>
                <div style="display:flex; flex-wrap:wrap; gap:1.2rem;">
                    <a href="#features" style="color:{c['text_secondary']}; text-decoration:none;">Features</a>
                    <a href="#how-it-works" style="color:{c['text_secondary']}; text-decoration:none;">About</a>
                    <a href="#faq" style="color:{c['text_secondary']}; text-decoration:none;">Privacy Policy (Local SQLite)</a>
                    <a href="https://www.linkedin.com/in/radheshyamsuthar/" style="color:{c['text_secondary']}; text-decoration:none;">Contact (Academic Project)</a>
                </div>
            </div>
            <div style="margin-top:0.75rem; font-size:0.78rem;">
                &copy; 2026 {APP_NAME}. Independent BCA Computer Science Educational Prototype.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
