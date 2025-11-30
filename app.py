# ============================
# UNIFIED FINANCE DASHBOARD 2.0 (FULL WORKING VERSION)
# ============================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# ----------------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------------
st.set_page_config(
    page_title="Unified Finance Dashboard",
    layout="wide",
    page_icon="📊"
)

# ----------------------------------------------------------
# HEADER
# ----------------------------------------------------------
st.markdown("""
<div style="background: linear-gradient(90deg,#053255,#0b6c85); 
            padding:25px; border-radius:12px; color:white;">
  <h1 style="text-align:center; margin:0;">📊 UNIFIED FINANCE DASHBOARD</h1>
  <p style="text-align:center; margin:4px 0 0 0; color:#d9f5ff;">
      Multi-sheet • Cleaned Data • Analytics • Portfolio • Smart Chat
  </p>
</div>
""", unsafe_allow_html=True)

# ----------------------------------------------------------
# HELPERS
# ----------------------------------------------------------
def clean_columns(df):
    df = df.copy()
    cols = [str(c).strip() for c in df.columns]
    # fix common misspellings
    cols = [c.replace("Porfolio", "Portfolio").replace("Portifolio", "Portfolio") for c in cols]
    df.columns = cols
    return df

def find_col(df, keywords):
    if df is None or df.empty:
        return None
    cols = [c.lower() for c in df.columns]
    for k in keywords:
        k = k.lower()
        for idx, c in enumerate(cols):
            if k in c:
                return df.columns[idx]
    return None

def pretty(x):
    try:
        return float(x)
    except:
        return x

def clean_df(df):
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.dropna(how="all")
    df = df.loc[:, ~df.columns.str.contains("Unnamed", case=False)]
    df = clean_columns(df)
    df = df.reset_index(drop=True)
    return df

# ----------------------------------------------------------
# LOAD FILE
# ----------------------------------------------------------
FILE = "ALL_BANKS_FINAL.xlsx"

try:
    xls = pd.ExcelFile(FILE)
except:
    st.error("❌ Excel file missing: ALL_BANKS_FINAL.xlsx\nPlace it in the folder.")
    st.stop()

sheets = xls.sheet_names

st.sidebar.header("📁 Sheet Selection")
sheet_choice = st.sidebar.selectbox("Choose sheet", ["Auto-detect"] + sheets)

# Read all sheets
all_data = {s: clean_df(pd.read_excel(FILE, sheet_name=s)) for s in sheets}

# Auto detection
def detect_sheets():
    stock_sheet = None
    port_sheet = None

    for s, df in all_data.items():
        cols = " ".join(df.columns).lower()
        if "annual" in cols or "standard deviation" in cols:
            stock_sheet = s
        if "utility" in cols or "portfolio" in s.lower():
            port_sheet = s

    return stock_sheet, port_sheet

if sheet_choice == "Auto-detect":
    stock_sheet, port_sheet = detect_sheets()
else:
    stock_sheet = sheet_choice
    port_sheet = sheet_choice

stocks_df = all_data.get(stock_sheet, pd.DataFrame())
portfolio_df = all_data.get(port_sheet, pd.DataFrame())

# ----------------------------------------------------------
# SIDEBAR FILTERS
# ----------------------------------------------------------
st.sidebar.header("⚙ Filters")

# Sector filter (if exists)
sector_col = find_col(stocks_df, ["sector"])
selected_sector = None

if sector_col:
    sectors = ["All"] + sorted(stocks_df[sector_col].astype(str).unique())
    selected_sector = st.sidebar.selectbox("Sector", sectors)

top_n = st.sidebar.slider("Top N companies", 5, 30, 10)

view = st.sidebar.radio("View", ["Combined", "Stocks Only", "Portfolio Only"])

# ----------------------------------------------------------
# STOCKS SECTION
# ----------------------------------------------------------
if view in ["Combined", "Stocks Only"]:

    st.markdown("## 📈 Stock Analytics")

    if stocks_df.empty:
        st.info("⚠ No stock sheet found.")
    else:
        df = stocks_df.copy()

        # Apply sector filter
        if selected_sector and selected_sector != "All":
            df = df[df[sector_col] == selected_sector]

        # Identify important columns
        company_col = df.columns[0]
        return_col = find_col(df, ["annual"])
        risk_col = find_col(df, ["standard deviation", "risk"])
        cpoint_col = find_col(df, ["cpoint"])
        alpha_col = find_col(df, ["alpha"])

        # Clean company names
        df = df[df[company_col].notna()]
        df = df[df[company_col].astype(str).str.strip() != ""]
        df = df.reset_index(drop=True)

        # ---------------- KPIs ----------------
        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Max Annual Return", f"{pretty(df[return_col].max()):.4f}" if return_col else "N/A")
        c2.metric("Min Risk", f"{pretty(df[risk_col].min()):.4f}" if risk_col else "N/A")
        c3.metric("Avg Cpoint", f"{pretty(df[cpoint_col].mean()):.4f}" if cpoint_col else "N/A")
        c4.metric("Companies", len(df))

        # ---------------- TABLE ----------------
        st.markdown("### 🏆 Top Companies")
        st.dataframe(df.sort_values(return_col, ascending=False).head(top_n))

        # ---------------- RISK vs RETURN ----------------
        st.markdown("### 🎯 Risk vs Return (Interactive)")

        # FIX: Bubble size must be positive
        bubble_size = None
        if cpoint_col and cpoint_col in df.columns:
            bubble_size = df[cpoint_col].abs() + 0.001

        fig = px.scatter(
            df,
            x=risk_col,
            y=return_col,
            hover_name=company_col,
            color=cpoint_col if cpoint_col else None,
            size=bubble_size,
            title="Risk vs Return (fixed bubble size)",
            template="plotly_white"
        )
        st.plotly_chart(fig, use_container_width=True)

        # ---------------- 3D CHART ----------------
        if return_col and risk_col and alpha_col:
            st.markdown("### 🚀 3D Risk / Return / Alpha")
            fig3 = px.scatter_3d(
                df,
                x=return_col,
                y=risk_col,
                z=alpha_col,
                color=cpoint_col if cpoint_col else None,
                hover_name=company_col
            )
            st.plotly_chart(fig3, use_container_width=True)

        # ---------------- BAR CHART ----------------
        st.markdown("### ⭐ Top Returns (Bar)")
        fig_bar = px.bar(
            df.sort_values(return_col, ascending=False).head(top_n),
            x=company_col,
            y=return_col,
            color=return_col,
            title="Top Returns",
            template="plotly_white"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        # ---------------- HEATMAP ----------------
        st.markdown("### 🔥 Correlation Heatmap")
        numcols = df.select_dtypes(include=[np.number]).columns
        if len(numcols) >= 2:
            corr = df[numcols].corr()
            fig_heat = px.imshow(corr, text_auto=True, color_continuous_scale="RdBu")
            st.plotly_chart(fig_heat, use_container_width=True)

        # ---------------- COMPANY PROFILE ----------------
        st.markdown("### 🧾 Company Profile")

        comp_select = st.selectbox("Choose company", ["--"] + df[company_col].astype(str).tolist())

        if comp_select != "--":
            row = df[df[company_col] == comp_select].iloc[0]
            st.info("\n".join([f"**{c}:** {row[c]}" for c in df.columns]))

# ----------------------------------------------------------
# PORTFOLIO SECTION
# ----------------------------------------------------------
if view in ["Combined", "Portfolio Only"]:

    st.markdown("## 💼 Portfolio Analytics")

    if portfolio_df.empty:
        st.info("⚠ No portfolio sheet detected.")
    else:
        p = portfolio_df.copy()

        ret = find_col(p, ["portfolio return"])
        risk = find_col(p, ["portfolio risk"])
        util = find_col(p, ["utility"])
        weight_col = find_col(p, ["weight"])

        c1, c2, c3 = st.columns(3)

        if ret: c1.metric("Portfolio Return", f"{pretty(p[ret].iloc[0]):.6f}")
        if risk: c2.metric("Portfolio Risk", f"{pretty(p[risk].iloc[0]):.6f}")

        if util:
            c3.metric("Utility", f"{pretty(p[util].iloc[0]):.6f}")
        else:
            # compute utility
            try:
                val = float(p[ret].iloc[0]) / float(p[risk].iloc[0])
                c3.metric("Utility (computed)", f"{val:.6f}")
            except:
                c3.metric("Utility", "N/A")

        st.markdown("### 📋 Raw Portfolio Data")
        st.dataframe(p)

        # PIE CHART
        if weight_col:
            st.markdown("### 🥧 Allocation Pie Chart")
            fig_pie = px.pie(
                p,
                names=p.columns[0],
                values=weight_col,
                title="Portfolio Weights"
            )
            st.plotly_chart(fig_pie, use_container_width=True)

# ----------------------------------------------------------
# SMART CHAT
# ----------------------------------------------------------
st.markdown("---")
st.markdown("### 🤖 Smart Chat (Company Reports)")

question = st.text_input("Ask something (e.g. MARUTI, highest return, lowest risk):")

if st.button("Ask"):
    q = question.lower().strip()
    found = False

    # Look for company
    if not stocks_df.empty:
        comp_col = stocks_df.columns[0]
        for c in stocks_df[comp_col].astype(str):
            if c.lower() in q:
                row = stocks_df[stocks_df[comp_col] == c].iloc[0]
                st.success("\n".join([f"**{col}:** {row[col]}" for col in stocks_df.columns]))
                found = True
                break

    # Highest return
    if not found and "highest" in q and "return" in q:
        rc = find_col(stocks_df, ["annual"])
        if rc:
            r = stocks_df.sort_values(rc, ascending=False).iloc[0]
            st.success(f"Highest return: **{r[comp_col]}** → {r[rc]:.4f}")
            found = True

    # Lowest risk
    if not found and "lowest" in q and "risk" in q:
        rc = find_col(stocks_df, ["standard deviation", "risk"])
        if rc:
            r = stocks_df.sort_values(rc, ascending=True).iloc[0]
            st.success(f"Lowest risk: **{r[comp_col]}** → {r[rc]:.4f}")
            found = True

    if not found:
        st.warning("Try: 'MARUTI', 'highest return', 'lowest risk', or a company name.")

# ----------------------------------------------------------
# FOOTER
# ----------------------------------------------------------
st.markdown("---")
st.caption(f"Dashboard generated • {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
