import streamlit as st
import pandas as pd
import numpy as np

# =========================
# DATABASE
# =========================
from KJ_Database import Kraus_jeans  # merged Fresh & EOSS dictionary

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(page_title="Kraus Jeans Payment Working", layout="wide")

st.markdown(
    "<h1 style='text-align:center;color:red;font-weight:bold;'>Kraus Jeans Payment Working</h1>",
    unsafe_allow_html=True
)

# =========================
# FILE UPLOAD
# =========================
uploaded_file = st.file_uploader("Upload Kraus Jeans Excel File", type=["xlsx"])

if uploaded_file:
    df = pd.read_excel(uploaded_file)

    # =========================
    # DATE
    # =========================
    if "newdate" in df.columns:
        df["newdate"] = pd.to_datetime(df["newdate"], errors="coerce")

    # =========================
    # SIDEBAR FILTERS
    # =========================
    st.sidebar.header("Filters")

    party_list = sorted(df["TERTIARYNAMEfromDSR"].dropna().unique())
    selected_party = st.sidebar.selectbox("Select Party", ["All"] + party_list)

    st.sidebar.markdown("### Enter Date (DD-MM-YYYY)")
    from_date_str = st.sidebar.text_input("From Date")
    to_date_str = st.sidebar.text_input("To Date")

    view_summary = st.sidebar.checkbox("Show Summary", True)
    view_report = st.sidebar.checkbox("Show Full Report", True)

    from_date = to_date = None
    try:
        if from_date_str:
            from_date = pd.to_datetime(from_date_str, format="%d-%m-%Y")
        if to_date_str:
            to_date = pd.to_datetime(to_date_str, format="%d-%m-%Y")
    except:
        st.sidebar.error("❌ Date format must be DD-MM-YYYY")

    # =========================
    # CALCULATION FUNCTION
    # =========================
    def calculate(df):
        df = df.copy()
        df["Qty"] = pd.to_numeric(df.get("Qty", 0), errors="coerce").fillna(0)

        # -------- BASE MARGIN --------
        merged_db = Kraus_jeans.get("Active_kraus_jeans", {})

        def get_base_margin(row):
            party = str(row.get("TERTIARYNAMEfromDSR", "")).strip()
            remark = str(row.get("Remark", "")).strip().upper()
            store_data = merged_db.get(party, {"Fresh":0, "EOSS":0})

            if remark == "FRESH":
                return float(store_data.get("Fresh", 0))
            elif remark == "EOSS":
                return float(store_data.get("EOSS", 0))
            return 0.0

        df["BASE MARGIN %"] = df.apply(get_base_margin, axis=1)
        df["BASE MARGIN FACTOR"] = df["BASE MARGIN %"]

        # -------- BASIC VALUES --------
        df["MRP VALUE"] = pd.to_numeric(df.get("TotalMRP", 0), errors="coerce").fillna(0)
        df["DISC AMT"] = pd.to_numeric(df.get("TotalMRP", 0), errors="coerce") - pd.to_numeric(df.get("RealisedValue", 0), errors="coerce")
        df.loc[df["DISC AMT"].abs() < 10, "DISC AMT"] = 0
        df["NET AMT"] = df["MRP VALUE"] - df["DISC AMT"]

        # -------- CALCULATION COLUMNS --------
        calc_cols = ["GST AMT", "MARGIN AMT", "FACTOR(MRP)", "AMOUNT(MRP-FACTOR)", "INPUT", "PAYABLE", "billed amt"]
        df[calc_cols] = 0.0

        # Stock masks
        stock = df.get("Stock remark", "").astype(str).str.upper()
        old_mask = stock == "OLD"
        new_mask = stock == "NEW"
        valid_mask = old_mask | new_mask

        
        # ---------- GST ----------
        def gst_calc(row):
           net_amt = row["NET AMT"]

        # FIX: negative / return qty handle
           qty = abs(row["Qty"]) if row["Qty"] != 0 else 1

           per_piece = abs(net_amt) / qty

           if per_piece >= 2625:
               gst = 18 * abs(net_amt) / 118   # 18% slab
           else:
               gst = 5 * abs(net_amt) / 105    # 5% slab

       # FIX: maintain sign of NET AMT
           return gst if net_amt >= 0 else -gst


        df.loc[valid_mask, "GST AMT"] = df.loc[valid_mask].apply(gst_calc, axis=1)
        
        
   
        
        
        # -------- GST --------
        #df.loc[valid_mask, "GST AMT"] = np.where(
            #df.loc[valid_mask, "NET AMT"].abs() >= 2625,
            #df.loc[valid_mask, "NET AMT"] * 18 / 118,
            #df.loc[valid_mask, "NET AMT"] * 5 / 105
        #)

        
        # ---------- MARGIN ----------
        df.loc[valid_mask, "MARGIN AMT"] = (
            df.loc[valid_mask, "NET AMT"]
            * df.loc[valid_mask, "BASE MARGIN %"] / 100
        )

        # ---------- FACTOR ----------
        def get_factor(row):
            base = row["BASE MARGIN FACTOR"]
            stock = str(row.get("Stock remark", "")).upper()

            # 🔹 Base margin hamesha FRESH se lo
            party = str(row.get("TERTIARYNAMEfromDSR", "")).strip()
            party_data = Kraus_jeans.get("Active_kraus_jeans", {}).get(party, {})
            base = party_data.get("Fresh", np.nan)

            check = abs(row["old MRP sum"]) if stock == "OLD" else abs(row["MRP VALUE"])

            if stock == "OLD":
                return base + (10.71 if check >= 1000 else 4.76)
            else:
                return base + (15.25 if check >= 2625 else 4.76)

        df.loc[valid_mask, "FACTOR(MRP)"] = df.loc[valid_mask].apply(get_factor, axis=1)

          
        
        # -------- MARGIN --------
        #df.loc[valid_mask, "MARGIN AMT"] = df.loc[valid_mask, "NET AMT"] * df.loc[valid_mask, "BASE MARGIN %"] / 100

        # -------- FACTOR --------
        #df.loc[valid_mask, "FACTOR(MRP)"] = df.loc[valid_mask, "BASE MARGIN FACTOR"]

        # -------- AMOUNT --------
        old_mrp = pd.to_numeric(df.get("old MRP sum", 0), errors="coerce").fillna(0)
        df.loc[old_mask, "AMOUNT(MRP-FACTOR)"] = old_mrp.loc[old_mask] * (1 - df.loc[old_mask, "FACTOR(MRP)"] / 100)
        df.loc[new_mask, "AMOUNT(MRP-FACTOR)"] = df.loc[new_mask, "MRP VALUE"] * (1 - df.loc[new_mask, "FACTOR(MRP)"] / 100)

        # -------- INPUT TAX --------
        qty_old = df.loc[old_mask, "Qty"].replace(0, np.nan)
        qty_new = df.loc[new_mask, "Qty"].replace(0, np.nan)

        df.loc[old_mask, "INPUT"] = np.where(
            (df.loc[old_mask, "AMOUNT(MRP-FACTOR)"] / qty_old).abs() >= 1000,
            df.loc[old_mask, "AMOUNT(MRP-FACTOR)"] * 0.12,
            df.loc[old_mask, "AMOUNT(MRP-FACTOR)"] * 0.05
        )

        df.loc[new_mask, "INPUT"] = np.where(
            (df.loc[new_mask, "AMOUNT(MRP-FACTOR)"] / qty_new).abs() >= 2500,
            df.loc[new_mask, "AMOUNT(MRP-FACTOR)"] * 0.18,
            df.loc[new_mask, "AMOUNT(MRP-FACTOR)"] * 0.05
        )

        # -------- PAYABLE --------
        df.loc[valid_mask, "PAYABLE"] = df.loc[valid_mask, "NET AMT"] - df.loc[valid_mask, "GST AMT"] - df.loc[valid_mask, "MARGIN AMT"] + df.loc[valid_mask, "INPUT"]
        df.loc[valid_mask, "billed amt"] = df.loc[valid_mask, "AMOUNT(MRP-FACTOR)"] + df.loc[valid_mask, "INPUT"]

        return df.round(2)

    # =========================
    # FILTER APPLY
    # =========================
    df_f = df.copy()

    if selected_party != "All":
        df_f = df_f[df_f["TERTIARYNAMEfromDSR"] == selected_party]

    if from_date and to_date and "newdate" in df_f.columns:
        df_f = df_f[(df_f["newdate"] >= from_date) & (df_f["newdate"] <= to_date)]

    final_df = calculate(df_f)
    num_cols = final_df.select_dtypes(include="number").columns

    # =========================
    # SUMMARY
    # =========================
    if view_summary:
        st.subheader("Summary Report")
        summary = final_df.groupby("Stock remark")[num_cols].sum().reset_index()
        st.dataframe(summary, use_container_width=True)

    # =========================
    # FULL REPORT
    # =========================
    if view_report:
        st.subheader("Full Report")
        st.dataframe(final_df, use_container_width=True)

        st.subheader("Grand Total")
        st.dataframe(final_df[num_cols].sum().to_frame().T, use_container_width=True)
