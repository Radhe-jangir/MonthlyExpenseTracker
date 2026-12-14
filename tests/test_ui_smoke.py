"""
Streamlit UI Smoke & End-to-End Interaction Tests using Streamlit AppTest.
Verifies the Landing Page, Dark/Light theme toggle, personalized Login,
desktop top navbar, mobile bottom navbar, all 6 modules, CRUD actions,
safe Clear Data confirmation, empty states, and CSV/PDF exports.
"""

from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def test_streamlit_landing_themes_and_all_modules(tmp_path: Path, monkeypatch) -> None:
    """Exercise Landing Page, Theme Toggle, Navigation, CRUD, and Downloads in AppTest."""
    import config

    test_db_path = tmp_path / "ui_smoke.db"
    monkeypatch.setattr(config, "DB_PATH", test_db_path)

    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=25)
    at.run()
    assert not at.exception
    assert len(at.sidebar) == 0

    # 1. Verify Landing Page renders hero headline & toggle Dark -> Light -> Dark
    assert any("Take Control of Your Money" in m.value for m in at.markdown)
    [b for b in at.button if b.key == "landing_theme_toggle"][0].click().run()
    assert not at.exception
    assert at.session_state["theme_mode"] == "light"
    [b for b in at.button if b.key == "landing_theme_toggle"][0].click().run()
    assert not at.exception
    assert at.session_state["theme_mode"] == "dark"

    # 2. Test Landing Login box -> personalized Dashboard greeting
    [b for b in at.button if b.key == "landing_login_btn"][0].click().run()
    assert not at.exception
    [t for t in at.text_input if t.key == "login_name_input"][0].set_value("Radhe")
    [b for b in at.button if b.label == "Continue to Dashboard"][0].click().run()
    assert not at.exception
    assert any("Radhe" in m.value for m in at.markdown)

    # 3. Verify empty Dashboard onboarding & quick-add first transaction
    assert any("Welcome to Your SpendWise Command Center" in m.value for m in at.markdown)
    at.number_input[0].set_value(1250.0)
    at.text_input[0].set_value("First lunch test")
    [b for b in at.button if b.label == "Save Transaction"][0].click().run()
    assert not at.exception
    assert any("₹1,250.00" in m.value for m in at.markdown)

    # 4. Load Sample dataset from top bar & test Month Selector & dismissible alert close button
    [b for b in at.button if b.key == "top_load_sample"][0].click().run()
    assert not at.exception

    close_btns = [b for b in at.button if (b.key or "").startswith("close_alert_")]
    assert len(close_btns) >= 1
    first_close_key = close_btns[0].key
    close_btns[0].click().run()
    assert not at.exception
    assert not any(b.key == first_close_key for b in at.button)

    top_month_select = [s for s in at.selectbox if s.key == "top_month_select"][0]
    assert len(top_month_select.options) >= 3
    prev_month_code = top_month_select.options[-1].split("(")[-1].rstrip(")")
    top_month_select.set_value(prev_month_code).run()
    assert not at.exception

    newest_month_code = top_month_select.options[0].split("(")[-1].rstrip(")")
    [s for s in at.selectbox if s.key == "top_month_select"][0].set_value(newest_month_code).run()
    assert not at.exception

    # 5. Toggle theme inside App workspace
    [b for b in at.button if b.key == "app_theme_toggle"][0].click().run()
    assert not at.exception
    assert at.session_state["theme_mode"] == "light"
    [b for b in at.button if b.key == "app_theme_toggle"][0].click().run()
    assert not at.exception
    assert at.session_state["theme_mode"] == "dark"

    # 6. Navigate all 6 modules via Desktop Top Navbar and Mobile Bottom Navbar
    pages = ["Dashboard", "Transactions", "Budgets", "Analytics", "Reports", "Savings Goals"]
    for page_name in pages:
        [b for b in at.button if b.key == f"topnav_{page_name}"][0].click().run()
        assert not at.exception, f"UI exception on desktop nav {page_name}: {at.exception}"

        [b for b in at.button if b.key == f"mobnav_{page_name}"][0].click().run()
        assert not at.exception, f"UI exception on mobile nav {page_name}: {at.exception}"

    # 7. Transactions CRUD (Add, Update, Delete)
    [b for b in at.button if b.key == "topnav_Transactions"][0].click().run()
    at.number_input[0].set_value(750.0)
    at.text_input[1].set_value("UI CRUD Coffee")
    [b for b in at.button if b.label == "Save Transaction"][0].click().run()
    assert not at.exception

    [b for b in at.button if b.label == "Update Transaction"][0].click().run()
    assert not at.exception
    [b for b in at.button if b.label == "Delete Transaction"][0].click().run()
    assert not at.exception

    # 8. Budgets Create/Update
    [b for b in at.button if b.key == "topnav_Budgets"][0].click().run()
    at.number_input[0].set_value(4200.0)
    [b for b in at.button if b.label in ("Create Budget", "Update Budget")][0].click().run()
    assert not at.exception
    assert any("₹4,200.00" in m.value for m in at.markdown)

    # 9. Reports PDF & CSV downloads
    [b for b in at.button if b.key == "topnav_Reports"][0].click().run()
    assert not at.exception
    download_btns = at.get("download_button")
    assert len(download_btns) == 4
    for db_btn in download_btns:
        assert not db_btn.disabled, f"Download button should be enabled: {db_btn.label}"

    # 10. Savings Goals Update
    [b for b in at.button if b.key == "topnav_Savings Goals"][0].click().run()
    [b for b in at.button if b.label == "Update"][0].click().run()
    assert not at.exception

    # 11. Safe Clear Data Confirmation (Cancel then Confirm)
    [b for b in at.button if b.key == "top_clear_data"][0].click().run()
    assert not at.exception
    [b for b in at.button if b.key == "confirm_clear_no"][0].click().run()
    assert not at.exception

    [b for b in at.button if b.key == "top_clear_data"][0].click().run()
    [b for b in at.button if b.key == "confirm_clear_yes"][0].click().run()
    assert not at.exception

    # Verify empty states across Reports, Dashboard, Analytics, Budgets, Goals
    [b for b in at.button if b.key == "topnav_Reports"][0].click().run()
    empty_downloads = at.get("download_button")
    assert sum(1 for d in empty_downloads if d.disabled) == 3
    assert not empty_downloads[0].disabled  # PDF download remains enabled

    for p in ("Dashboard", "Analytics", "Budgets", "Savings Goals"):
        [b for b in at.button if b.key == f"topnav_{p}"][0].click().run()
        assert not at.exception
