
import streamlit as st
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

from nse_preopen_data import fetch_nse_preopen
from preopen_scanner import get_top_stocks

st.set_page_config(
    page_title="AI Pre-Open Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 AI PRE-OPEN SCANNER")
st.caption("NSE Pre-Open | AI Combined Ranking")

ist = ZoneInfo("Asia/Kolkata")
now = datetime.now(ist)

st.info(
    f"Market Time: {now.strftime('%d-%m-%Y %H:%M:%S')}"
)

if st.button("🔄 Fetch Pre-Open Data", type="primary"):

    with st.spinner("Fetching NSE data..."):

        df = fetch_nse_preopen()

        if df.empty:
            st.error(
                "NSE data unavailable. "
                "Please retry later."
            )

        else:
            ranked = get_top_stocks(df, 20)

            st.success(
                f"Received {len(df)} NSE records"
            )

            st.subheader("🏆 Top 20 AI Ranked Stocks")

            display_cols = [
                "rank",
                "symbol",
                "bid_qty",
                "ask_qty",
                "bid_ask_ratio",
                "indicative_price",
                "indicative_volume",
                "ai_score"
            ]

            available = [
                c for c in display_cols
                if c in ranked.columns
            ]

            st.dataframe(
                ranked[available],
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download Ranking CSV",
                ranked.to_csv(index=False),
                file_name="preopen_ranking.csv",
                mime="text/csv"
            )

else:
    st.warning(
        "Press Fetch Pre-Open Data to start scanning."
    )

st.caption(
    "Data availability depends on NSE website access. "
    "This scanner does not execute trades."
)
