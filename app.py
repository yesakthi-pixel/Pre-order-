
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
st.caption(
    "NSE Pre-Open | AI Ranking | Trend Analysis"
)

ist = ZoneInfo("Asia/Kolkata")
now = datetime.now(ist)

st.info(
    f"Market Time: {now.strftime('%d-%m-%Y %H:%M:%S')}"
)

if st.button("🔄 FETCH LIVE PRE-OPEN DATA"):

    with st.spinner("Analysing NSE market data..."):

        df = fetch_nse_preopen()

        if df.empty:
            st.error(
                "NSE data unavailable. Please retry."
            )

        else:
            ranked = get_top_stocks(df, 20)

            st.success(
                f"Successfully received {len(df)} records"
            )

            st.subheader("🏆 TOP 20 AI RANKED STOCKS")

            display_cols = [
                "rank",
                "symbol",
                "bid_qty",
                "ask_qty",
                "bid_ask_ratio",
                "indicative_price",
                "indicative_volume",
                "change_rupees",
                "change_percent",
                "uptrend_chance",
                "downtrend_chance",
                "trend_signal",
                "ai_score"
            ]

            available = [
                c for c in display_cols
                if c in ranked.columns
            ]

            st.dataframe(
                ranked[available].round(2),
                use_container_width=True,
                hide_index=True
            )

            st.subheader("📊 TREND ANALYSIS")

            for _, stock in ranked.head(5).iterrows():

                with st.expander(
                    f"{int(stock['rank'])}. "
                    f"{stock['symbol']} - "
                    f"{stock.get('trend_signal', 'NEUTRAL')}"
                ):

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "Uptrend Chance",
                        f"{stock['uptrend_chance']:.1f}%"
                    )

                    c2.metric(
                        "Downtrend Chance",
                        f"{stock['downtrend_chance']:.1f}%"
                    )

                    c3.metric(
                        "Expected IEP Change",
                        f"₹{stock['change_rupees']:.2f}",
                        f"{stock['change_percent']:.2f}%"
                    )

                    st.write(
                        f"AI Score: {stock['ai_score']:.2f}/100"
                    )

            st.download_button(
                "📥 Download AI Ranking CSV",
                ranked.to_csv(index=False),
                file_name="AI_Preopen_Ranking.csv",
                mime="text/csv"
            )

st.divider()

st.caption(
    "AI Pre-Open Scanner | NSE Data | "
    "Predictions are indicative, not guaranteed."
)
