"""
Module 2: Transactions Page
Supports adding, editing, deleting, searching, filtering (month/date range,
type, category, payment method), and sorting income/expense records with
color-coded green income / red expense formatting.
"""

from datetime import date, timedelta
import streamlit as st

from config import PAYMENT_METHODS, TRANSACTION_TYPES
from database import SpendWiseDB
from ui.styles import get_active_palette, render_page_header, set_flash
from utils import ValidationError, format_inr


def render_transactions(db: SpendWiseDB, selected_month: str) -> None:
    """Render transaction CRUD, search, filter, and sort interface."""
    c = get_active_palette()
    render_page_header(
        "Transactions",
        "Record, search, filter, sort, edit, and delete income and expense entries.",
    )

    tab_manage, tab_add = st.tabs(["Ledger, Search & Actions", "Add New Transaction"])

    # ------------------------------------------------------------------
    # Tab 2: Add Transaction
    # ------------------------------------------------------------------
    with tab_add:
        st.subheader("Record New Transaction")
        txn_type = st.radio(
            "Transaction Type",
            options=list(TRANSACTION_TYPES),
            format_func=lambda x: x.capitalize(),
            horizontal=True,
            key="add_txn_type",
        )
        cat_df = db.get_categories(txn_type=txn_type)
        category_options = cat_df["name"].tolist() if not cat_df.empty else ["General"]

        with st.form("add_transaction_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                txn_date = st.date_input("Date", value=date.today())
            with c2:
                category = st.selectbox("Category", options=category_options)
            with c3:
                amount = st.number_input("Amount (₹)", min_value=0.0, value=0.0, step=50.0, format="%.2f")

            c4, c5 = st.columns([1, 2])
            with c4:
                payment_method = st.selectbox("Payment Method", options=list(PAYMENT_METHODS))
            with c5:
                description = st.text_input(
                    "Description",
                    placeholder="e.g., Weekly groceries, Internship stipend, Metro pass",
                    max_chars=160,
                )

            submitted = st.form_submit_button("Save Transaction", type="primary", use_container_width=True)
            if submitted:
                try:
                    with st.spinner("Saving transaction..."):
                        new_id = db.add_transaction(
                            txn_date=txn_date,
                            txn_type=txn_type,
                            category=category,
                            amount=amount,
                            payment_method=payment_method,
                            description=description,
                        )
                    set_flash(f"Transaction #{new_id} saved ({txn_type.capitalize()}: {format_inr(amount)}).")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

    # ------------------------------------------------------------------
    # Tab 1: Search, Filter, Sort, Table & Edit/Delete Actions
    # ------------------------------------------------------------------
    with tab_manage:
        f1, f2, f3, f4, f5 = st.columns([1.25, 1.0, 1.25, 1.2, 1.5])

        with f1:
            scope = st.selectbox(
                "Date Filter",
                options=[f"Month ({selected_month})", "All Dates", "Custom Date Range"],
                key="txn_scope_select",
            )
            month_filter = selected_month if scope.startswith("Month") else None

        with f2:
            type_filter = st.selectbox("Type", options=["All", "expense", "income"], key="txn_type_filter")

        all_cats_df = db.get_categories()
        cat_choices = ["All"] + (all_cats_df["name"].tolist() if not all_cats_df.empty else [])
        with f3:
            cat_filter = st.selectbox("Category", options=cat_choices, key="txn_cat_filter")

        with f4:
            method_filter = st.selectbox("Payment Method", options=["All"] + list(PAYMENT_METHODS), key="txn_method_filter")

        with f5:
            search_text = st.text_input("Search", placeholder="Search description or category...", key="txn_search")

        start_dt = None
        end_dt = None
        if scope == "Custom Date Range":
            d1, d2 = st.columns(2)
            with d1:
                start_dt = st.date_input("From Date", value=date.today() - timedelta(days=30), key="txn_from_date")
            with d2:
                end_dt = st.date_input("To Date", value=date.today(), key="txn_to_date")

        sort_col1, sort_col2 = st.columns([1.6, 3])
        with sort_col1:
            sort_option = st.selectbox(
                "Sort By",
                options=[
                    "Date (Newest First)",
                    "Date (Oldest First)",
                    "Amount (High to Low)",
                    "Amount (Low to High)",
                    "Category (A-Z)",
                ],
                key="txn_sort_option",
            )

        filtered_df = db.get_transactions(
            month=month_filter,
            txn_type=None if type_filter == "All" else type_filter,
            category=cat_filter,
            payment_method=method_filter,
            search_query=search_text,
        )

        if not filtered_df.empty and scope == "Custom Date Range" and start_dt and end_dt:
            s_iso = start_dt.isoformat()
            e_iso = end_dt.isoformat()
            filtered_df = filtered_df[(filtered_df["date"] >= s_iso) & (filtered_df["date"] <= e_iso)].copy()

        if not filtered_df.empty:
            if sort_option == "Date (Newest First)":
                filtered_df = filtered_df.sort_values(by=["date", "id"], ascending=[False, False])
            elif sort_option == "Date (Oldest First)":
                filtered_df = filtered_df.sort_values(by=["date", "id"], ascending=[True, True])
            elif sort_option == "Amount (High to Low)":
                filtered_df = filtered_df.sort_values(by="amount", ascending=False)
            elif sort_option == "Amount (Low to High)":
                filtered_df = filtered_df.sort_values(by="amount", ascending=True)
            elif sort_option == "Category (A-Z)":
                filtered_df = filtered_df.sort_values(by=["category", "date"], ascending=[True, False])

        if filtered_df.empty:
            st.markdown(
                """
                <div class="sw-empty-card">
                    <div class="sw-empty-title">No Matching Transactions</div>
                    <div class="sw-empty-desc">
                        No transactions match your current filters. Try switching to <b>All Dates</b>
                        or record a new transaction in the <b>Add New Transaction</b> tab.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        with sort_col2:
            inc_sum = float(filtered_df.loc[filtered_df["type"] == "income", "amount"].sum())
            exp_sum = float(filtered_df.loc[filtered_df["type"] == "expense", "amount"].sum())
            st.caption(
                f"Showing **{len(filtered_df)}** record(s) | "
                f"Income: **{format_inr(inc_sum)}** | Expenses: **{format_inr(exp_sum)}**"
            )

        # Clean table with green Income / red Expense styling
        display = filtered_df.copy()
        display["Amount"] = display.apply(
            lambda r: f"+{format_inr(r['amount'])}" if r["type"] == "income" else f"-{format_inr(r['amount'])}",
            axis=1,
        )
        display["Type"] = display["type"].str.capitalize()
        display["Description"] = display["description"].replace("", "-")
        display_table = display[["id", "Description", "category", "date", "payment_method", "Amount", "Type"]].rename(
            columns={
                "id": "ID",
                "category": "Category",
                "date": "Date",
                "payment_method": "Payment Method",
            }
        )

        def _style_income_expense(val: str) -> str:
            if val == "Income" or (isinstance(val, str) and val.startswith("+")):
                return f"color: {c['success']}; font-weight: 600;"
            return f"color: {c['danger']}; font-weight: 600;"

        styled_table = display_table.style.map(_style_income_expense, subset=["Amount", "Type"])
        st.dataframe(styled_table, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Actions — Edit or Delete Transaction")

        txn_options = {
            int(row["id"]): (
                f"#{int(row['id'])} | {row['date']} | {row['type'].upper()} | "
                f"{row['category']} | {format_inr(row['amount'])} | {row['description'][:35]}"
            )
            for _, row in filtered_df.iterrows()
        }
        selected_id = st.selectbox(
            "Select Transaction Record",
            options=list(txn_options.keys()),
            format_func=lambda tid: txn_options[tid],
            key="edit_select_txn_id",
        )
        record = db.get_transaction_by_id(selected_id)
        if not record:
            st.warning("Selected transaction no longer exists.")
            return

        edit_type = st.radio(
            "Edit Type",
            options=list(TRANSACTION_TYPES),
            index=list(TRANSACTION_TYPES).index(record["type"]),
            format_func=lambda x: x.capitalize(),
            horizontal=True,
            key=f"edit_type_{selected_id}",
        )
        edit_cats_df = db.get_categories(txn_type=edit_type)
        edit_cat_list = edit_cats_df["name"].tolist() if not edit_cats_df.empty else [record["category"]]
        if record["category"] not in edit_cat_list:
            edit_cat_list.append(record["category"])

        method_list = list(PAYMENT_METHODS)
        if record["payment_method"] not in method_list:
            method_list.append(record["payment_method"])

        with st.form(f"edit_txn_form_{selected_id}"):
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                new_date = st.date_input("Date", value=date.fromisoformat(record["date"]))
            with ec2:
                new_category = st.selectbox(
                    "Category",
                    options=edit_cat_list,
                    index=edit_cat_list.index(record["category"]),
                )
            with ec3:
                new_amount = st.number_input(
                    "Amount (₹)",
                    min_value=0.0,
                    value=float(record["amount"]),
                    step=50.0,
                    format="%.2f",
                )

            ec4, ec5 = st.columns([1, 2])
            with ec4:
                new_method = st.selectbox(
                    "Payment Method",
                    options=method_list,
                    index=method_list.index(record["payment_method"]),
                )
            with ec5:
                new_desc = st.text_input("Description", value=record["description"], max_chars=160)

            b_save, b_del = st.columns(2)
            with b_save:
                save_clicked = st.form_submit_button("Update Transaction", type="primary", use_container_width=True)
            with b_del:
                delete_clicked = st.form_submit_button("Delete Transaction", use_container_width=True)

            if save_clicked:
                try:
                    with st.spinner("Updating transaction..."):
                        db.update_transaction(
                            txn_id=selected_id,
                            txn_date=new_date,
                            txn_type=edit_type,
                            category=new_category,
                            amount=new_amount,
                            payment_method=new_method,
                            description=new_desc,
                        )
                    set_flash(f"Transaction #{selected_id} updated.")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

            if delete_clicked:
                with st.spinner("Deleting transaction..."):
                    deleted = db.delete_transaction(selected_id)
                if deleted:
                    set_flash(f"Transaction #{selected_id} deleted.", icon="🗑️")
                    st.rerun()
                else:
                    st.error("Could not delete transaction.")
