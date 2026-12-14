"""
Streamlit UI Smoke & Interaction Tests using Streamlit AppTest.
Verifies all 6 modules, top navigation bar (zero sidebar), buttons, CRUD interactions,
empty states, and CSV/PDF report download features render and execute without errors.
"""

from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def test_streamlit_all_pages_and_buttons_work(tmp_path: Path, monkeypatch) -> None:
    """Exercise all 6 SpendWise modules, top navbar, buttons, and report downloads in AppTest."""
    import config

    test_db_path = tmp_path / "ui_smoke.db"
    monkeypatch.setattr(config, "DB_PATH", test_db_path)

    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    # Ensure sidebar is completely empty/unused
    assert len(at.sidebar) == 0

    # 1. Verify empty state onboarding renders on Dashboard
    assert any("Welcome to SpendWise" in m.value for m in at.markdown)

    # 2. Quick-add first transaction right from the empty Dashboard
    at.number_input[0].set_value(1250.0)
    at.text_input[0].set_value("First lunch test")
    save_btn = [b for b in at.button if b.label == "Save Transaction"][0]
    save_btn.click().run()
    assert not at.exception
    assert any("₹1,250.00" in m.value for m in at.markdown)

    # 3. Click 'Load Sample' in top utility bar to populate multi-month fictional dataset
    load_btn = [b for b in at.button if b.key == "top_load_sample"][0]
    load_btn.click().run()
    assert not at.exception

    # 4. Verify top bar month selector switches cleanly
    top_month_select = [s for s in at.selectbox if s.key == "top_month_select"][0]
    assert len(top_month_select.options) >= 3
    prev_month_code = top_month_select.options[-1].split("(")[-1].rstrip(")")
    top_month_select.set_value(prev_month_code).run()
    assert not at.exception

    newest_month_code = top_month_select.options[0].split("(")[-1].rstrip(")")
    top_month_select = [s for s in at.selectbox if s.key == "top_month_select"][0]
    top_month_select.set_value(newest_month_code).run()
    assert not at.exception

    # 5. Navigate through all 6 modules using both desktop top navbar and mobile bottom navbar
    pages = ["Dashboard", "Transactions", "Budgets", "Analytics", "Reports", "Savings Goals"]
    for page_name in pages:
        top_btn = [b for b in at.button if b.key == f"topnav_{page_name}"][0]
        top_btn.click().run()
        assert not at.exception, f"UI exception on desktop nav {page_name}: {at.exception}"

        mob_btn = [b for b in at.button if b.key == f"mobnav_{page_name}"][0]
        mob_btn.click().run()
        assert not at.exception, f"UI exception on mobile bottom nav {page_name}: {at.exception}"

    # 6. Verify Transactions Add, Update, and Delete buttons
    [b for b in at.button if b.key == "topnav_Transactions"][0].click().run()
    at.number_input[0].set_value(750.0)
    at.text_input[0].set_value("UI CRUD Coffee")
    [b for b in at.button if b.label == "Save Transaction"][0].click().run()
    assert not at.exception

    [b for b in at.button if b.label == "Update Transaction"][0].click().run()
    assert not at.exception
    [b for b in at.button if b.label == "Delete Transaction"][0].click().run()
    assert not at.exception

    # 7. Verify Budgets Create/Update button
    [b for b in at.button if b.key == "topnav_Budgets"][0].click().run()
    at.number_input[0].set_value(4200.0)
    [b for b in at.button if b.label in ("Create Budget", "Update Budget")][0].click().run()
    assert not at.exception
    assert any("₹4,200.00" in m.value for m in at.markdown)

    # 8. Verify Reports download buttons (3 CSV + 1 PDF) and ensure Save PDF copy button is removed
    [b for b in at.button if b.key == "topnav_Reports"][0].click().run()
    assert not at.exception
    download_btns = at.get("download_button")
    assert len(download_btns) == 4  # 3 CSV + 1 PDF
    for db_btn in download_btns:
        assert not db_btn.disabled, f"Download button should be enabled: {db_btn.label}"
    assert not any(b.label == "Save PDF Copy to report/generated/" for b in at.button)

    # 9. Verify Savings Goals Update button
    [b for b in at.button if b.key == "topnav_Savings Goals"][0].click().run()
    [b for b in at.button if b.label == "Update"][0].click().run()
    assert not at.exception

    # 10. Clear Data from top bar and verify empty states across Reports, Dashboard, and Analytics
    clear_btn = [b for b in at.button if b.key == "top_clear_data"][0]
    clear_btn.click().run()
    assert not at.exception

    [b for b in at.button if b.key == "topnav_Reports"][0].click().run()
    assert not at.exception
    empty_downloads = at.get("download_button")
    assert sum(1 for d in empty_downloads if d.disabled) == 3
    assert not empty_downloads[-1].disabled

    [b for b in at.button if b.key == "topnav_Dashboard"][0].click().run()
    assert not at.exception
    assert any("Welcome to SpendWise" in m.value for m in at.markdown)
    [b for b in at.button if b.key == "topnav_Analytics"][0].click().run()
    assert not at.exception
