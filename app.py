
import streamlit as st
import pandas as pd

from datetime import datetime, time
from zoneinfo import ZoneInfo

from nse_preopen_data import fetch_nse_preopen
from preopen_scanner import get_top_stocks


st.set_page_config(
    page_title="AI PRE-OPEN SCANNER",
    page_icon="📈",
    layout="wide"
)


IST = ZoneInfo("Asia/Kolkata")


def market_status():

    now = datetime.now(IST)
    current = now.time()

    weekday = now.weekday() < 5

    if not weekday:
        return "WEEKEND / MARKET CLOSED"

    if time(9, 0) <= current <= time(9, 10):
        return "PRE-OPEN WINDOW"

    if time(9, 10) < current < time(9, 15):
        return "PRE-OPEN MATCHING / BUFFER"

    if time(9, 15) <= current <= time(15, 30):
        return "NORMAL MARKET"

    return "MARKET CLOSED"


st.title("📈 AI PRE-OPEN SCANNER V1.1")

st.caption(
    "NSE All Stocks | AI Ranking | "
    "Bid / Ask | Trend Analysis"
)

now = datetime.now(IST)

c1, c2, c3 = st.columns(3)

c1.metric(
    "INDIAN MARKET TIME",
    now.strftime("%H:%M:%S")
)

c2.metric(
    "MARKET STATUS",
    market_status()
)

c3.metric(
    "SCAN COVERAGE",
    "NSE ALL STOCKS"
)

st.divider()

st.subheader("🔎 PRE-OPEN SCANNER")

top_n = st.selectbox(
    "Number of stocks",
    [10, 20, 30, 50],
    index=1
)

if st.button(
    "🔄 FETCH NSE PRE-OPEN DATA",
    type="primary",
    use_container_width=True
):

    with st.spinner("Connecting to NSE..."):

        df, message = fetch_nse_preopen()

        if df.empty:

            st.error(message)

            st.session_state.pop(
                "ranked_data", None
            )

        else:

            ranked = get_top_stocks(
                df,
                top_n=len(df)
            )

            st.session_state["ranked_data"] = ranked
            st.session_state["fetch_time"] = (
                datetime.now(IST)
            )

            st.session_state["source_message"] = message

            st.success(
                f"NSE records received: {len(df)}"
            )


if "ranked_data" in st.session_state:

    ranked = st.session_state["ranked_data"]

    fetch_time = st.session_state["fetch_time"]

    st.divider()

    st.subheader("🏆 TOP AI RANKED STOCKS")

    st.caption(
        "Last fetched: "
        + fetch_time.strftime("%d-%m-%Y %H:%M:%S")
    )

    current_status = market_status()

    if current_status not in [
        "PRE-OPEN WINDOW"
    ]:
        st.warning(
            "Pre-open session is not currently active. "
            "These records may be an earlier snapshot. "
            "Do not treat them as live trading signals."
        )

    # Top 20
    top = ranked.head(top_n).copy()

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
        "gap_signal",
        "ai_score"
    ]

    available = [
        col for col in display_cols
        if col in top.columns
    ]

    st.dataframe(
        top[available].round(2),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("📊 TREND ANALYSIS")

    for _, stock in top.head(10).iterrows():

        symbol = stock.get("symbol", "UNKNOWN")

        trend = stock.get(
            "trend_signal", "NEUTRAL"
        )

        with st.expander(
            f"#{int(stock['rank'])} {symbol} | {trend}"
        ):

            a, b, c = st.columns(3)

            a.metric(
                "Uptrend Score",
                f"{stock['uptrend_chance']:.1f}%"
            )

            b.metric(
                "Downtrend Score",
                f"{stock['downtrend_chance']:.1f}%"
            )

            c.metric(
                "AI Ranking Score",
                f"{stock['ai_score']:.1f}/100"
            )

            x, y, z = st.columns(3)

            x.metric(
                "IEP Change",
                f"₹{stock['change_rupees']:.2f}"
            )

            y.metric(
                "Change %",
                f"{stock['change_percent']:.2f}%"
            )

            z.metric(
                "Gap Signal",
                stock["gap_signal"]
            )

            st.write(
                f"Bid Quantity: {stock['bid_qty']:,.0f}"
            )

            st.write(
                f"Ask Quantity: {stock['ask_qty']:,.0f}"
            )

            st.write(
                f"Bid / Ask Ratio: "
                f"{stock['bid_ask_ratio']:.2f}"
            )

    st.divider()

    st.subheader("📥 DOWNLOAD REPORT")

    csv = ranked.head(top_n).to_csv(index=False)

    st.download_button(
        "Download Top Stocks CSV",
        data=csv,
        file_name="AI_Preopen_Top_Stocks.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.caption(
        "Uptrend/Downtrend percentages are heuristic "
        "directional scores, not statistically validated "
        "probabilities or guaranteed forecasts."
    )

else:

    st.info(
        "Press FETCH NSE PRE-OPEN DATA to begin."
    )

    st.write(
        "Pre-open data is intended for the morning "
        "auction session."
    )


st.divider()

st.caption(
    "AI PRE-OPEN SCANNER | Version 1.1 | "
    "NSE data source | Not investment advice"
)
