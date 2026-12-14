"""
Streamlit UI Smoke & Interaction Tests using Streamlit AppTest.
Verifies all 6 modules, buttons, CRUD interactions, empty states,
and CSV/PDF report download/save features render and execute without errors.
"""

from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def test_streamlit_all_pages_and_buttons_work(tmp_path: Path, monkeypatch) -> None:
    """Exercise all 6 SpendWise modules, buttons, and report downloads in AppTest."""
    import config

    test_db_path = tmp_path / "ui_smoke.db"
    test_report_dir = tmp_path / "generated_reports"
    monkeypatch.setattr(config, "DB_PATH", test_db_path)
    monkeypatch.setattr(config, "REPORT_OUTPUT_DIR", test_report_dir)

    at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception

    # 1. Verify empty state onboarding renders on Dashboard
    assert any("Welcome to SpendWise" in m.value for m in at.markdown)

    # 2. Quick-add first transaction right from the empty Dashboard
    at.number_input[0].set_value(1250.0)
    at.text_input[0].set_value("First lunch test")
    save_btn = [b for b in at.button if b.label == "Save Transaction"][0]
    save_btn.click().run()
    assert not at.exception
    assert any("₹1,250.00" in m.value for m in at.markdown)

    # 3. Click 'Load Sample' in sidebar to populate multi-month fictional dataset
    load_btn = [b for b in at.sidebar.button if b.label == "Load Sample"][0]
    load_btn.click().run()
    assert not at.exception

    # 4. Verify inline dashboard month selector switches cleanly
    dash_month_select = [s for s in at.selectbox if s.key == "dashboard_month_select"][0]
    assert len(dash_month_select.options) >= 3
    prev_month_code = dash_month_select.options[-1].split("(")[-1].rstrip(")")
    dash_month_select.set_value(prev_month_code).run()
    assert not at.exception

    # Switch back to newest month for remaining checks
    newest_month_code = dash_month_select.options[0].split("(")[-1].rstrip(")")
    dash_month_select = [s for s in at.selectbox if s.key == "dashboard_month_select"][0]
    dash_month_select.set_value(newest_month_code).run()
    assert not at.exception

    # 5. Navigate through all 6 modules
    pages = ["Dashboard", "Transactions", "Budgets", "Analytics", "Reports", "Savings Goals"]
    for page_name in pages:
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception, f"UI exception on page {page_name}: {at.exception}"

    # 6. Verify Transactions Add, Update, and Delete buttons
    at.sidebar.radio[0].set_value("Transactions").run()
    at.number_input[0].set_value(750.0)
    at.text_input[0].set_value("UI CRUD Coffee")
    [b for b in at.button if b.label == "Save Transaction"][0].click().run()
    assert not at.exception

    # Update & Delete the newly added transaction in Tab 2
    [b for b in at.button if b.label == "Update Transaction"][0].click().run()
    assert not at.exception
    [b for b in at.button if b.label == "Delete Transaction"][0].click().run()
    assert not at.exception

    # 7. Verify Budgets Create/Update button
    at.sidebar.radio[0].set_value("Budgets").run()
    at.number_input[0].set_value(4200.0)
    [b for b in at.button if b.label in ("Create Budget", "Update Budget")][0].click().run()
    assert not at.exception
    assert any("₹4,200.00" in m.value for m in at.markdown)

    # 8. Verify Reports download buttons and Save PDF button
    at.sidebar.radio[0].set_value("Reports").run()
    assert not at.exception
    download_btns = at.get("download_button")
    assert len(download_btns) == 4  # 3 CSV + 1 PDF
    for db_btn in download_btns:
        assert not db_btn.disabled, f"Download button should be enabled: {db_btn.label}"

    save_pdf_btn = [b for b in at.button if b.label == "Save PDF Copy to report/generated/"][0]
    save_pdf_btn.click().run()
    assert not at.exception
    saved_pdfs = list(test_report_dir.glob("*.pdf"))
    assert len(saved_pdfs) == 1
    assert saved_pdfs[0].read_bytes().startswith(b"%PDF-")

    # 9. Verify Savings Goals Update button
    at.sidebar.radio[0].set_value("Savings Goals").run()
    [b for b in at.button if b.label == "Update"][0].click().run()
    assert not at.exception

    # 10. Clear Data and verify empty states across Dashboard, Analytics, Budgets, and Reports
    clear_btn = [b for b in at.sidebar.button if b.label == "Clear Data"][0]
    clear_btn.click().run()
    assert not at.exception

    at.sidebar.radio[0].set_value("Reports").run()
    assert not at.exception
    empty_downloads = at.get("download_button")
    # First 3 CSV buttons disabled when empty; PDF download still enabled for empty monthly statement
    assert sum(1 for d in empty_downloads if d.disabled) == 3
    assert not empty_downloads[-1].disabled

    at.sidebar.radio[0].set_value("Dashboard").run()
    assert not at.exception
    assert any("Welcome to SpendWise" in m.value for m in at.markdown)
    at.sidebar.radio[0].set_value("Analytics").run()
    assert not at.exception
