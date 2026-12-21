
import streamlit as st
import pandas as pd

from datetime import datetime, time
from zoneinfo import ZoneInfo

from nse_preopen_data import fetch_nse_preopen
from preopen_scanner import (
    get_top_stocks,
    get_rejected_stocks
)


st.set_page_config(
    page_title="AI PRE-OPEN SCANNER",
    page_icon="📈",
    layout="wide"
)

IST = ZoneInfo("Asia/Kolkata")


def market_status():

    now = datetime.now(IST)

    if now.weekday() >= 5:
        return "MARKET CLOSED"

    current = now.time()

    if time(9, 0) <= current < time(9, 10):
        return "PRE-OPEN ORDER COLLECTION"

    if time(9, 10) <= current < time(9, 15):
        return "MATCHING / BUFFER"

    if time(9, 15) <= current <= time(15, 30):
        return "NORMAL MARKET"

    return "MARKET CLOSED"


st.title("📈 AI PRE-OPEN SCANNER V1.3")

st.caption(
    "NSE | Data Quality | Smart Ranking | Trend Analysis"
)

now = datetime.now(IST)

c1, c2, c3 = st.columns(3)

c1.metric(
    "INDIA TIME",
    now.strftime("%H:%M:%S")
)

c2.metric(
    "MARKET STATUS",
    market_status()
)

c3.metric(
    "EXCHANGE",
    "NSE"
)

st.divider()

st.subheader("PRE-OPEN SCANNER")

top_n = st.selectbox(
    "Top Stocks",
    [10, 20, 30, 50],
    index=1
)

if st.button(
    "FETCH NSE DATA",
    type="primary",
    use_container_width=True
):

    with st.spinner("Fetching NSE data..."):

        df, message = fetch_nse_preopen()

        if df.empty:

            st.error(message)

            st.session_state.pop(
                "raw_data", None
            )

            st.session_state.pop(
                "ranked_data", None
            )

        else:

            ranked = get_top_stocks(
                df,
                top_n=len(df)
            )

            rejected = get_rejected_stocks(df)

            st.session_state["raw_data"] = df
            st.session_state["ranked_data"] = ranked
            st.session_state["rejected_data"] = rejected

            st.session_state["fetch_time"] = (
                datetime.now(IST)
            )

            st.success(
                f"NSE records received: {len(df)}"
            )


if "ranked_data" in st.session_state:

    ranked = st.session_state["ranked_data"]

    rejected = st.session_state["rejected_data"]

    fetch_time = st.session_state["fetch_time"]

    st.divider()

    st.subheader("DATA QUALITY REPORT")

    a, b, c = st.columns(3)

    a.metric(
        "Total Records",
        len(st.session_state["raw_data"])
    )

    b.metric(
        "Valid Stocks",
        len(ranked)
    )

    c.metric(
        "Rejected Records",
        len(rejected)
    )

    st.caption(
        "Retrieval time: "
        + fetch_time.strftime("%d-%m-%Y %H:%M:%S IST")
    )

    if market_status() != "PRE-OPEN ORDER COLLECTION":
        st.warning(
            "Pre-open session is not active. "
            "Fetched data must not be treated as live "
            "pre-open data."
        )

    st.divider()

    st.subheader("TOP AI RANKED STOCKS")

    top = ranked.head(top_n).copy()

    columns = [
        "rank",
        "symbol",
        "bid_qty",
        "ask_qty",
        "bid_ask_ratio",
        "indicative_price",
        "indicative_volume",
        "change_rupees",
        "change_percent",
        "uptrend_score",
        "downtrend_score",
        "trend_signal",
        "gap_signal",
        "ai_score"
    ]

    columns = [
        col for col in columns
        if col in top.columns
    ]

    st.dataframe(
        top[columns].round(2),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("TREND ANALYSIS")

    for _, stock in top.head(10).iterrows():

        with st.expander(
            f"#{int(stock['rank'])} "
            f"{stock['symbol']} | "
            f"{stock['trend_signal']}"
        ):

            a, b, c = st.columns(3)

            a.metric(
                "UPTREND SCORE",
                f"{stock['uptrend_score']:.1f}%"
            )

            b.metric(
                "DOWNTREND SCORE",
                f"{stock['downtrend_score']:.1f}%"
            )

            c.metric(
                "AI SCORE",
                f"{stock['ai_score']:.1f}/100"
            )

            x, y, z = st.columns(3)

            x.metric(
                "CHANGE ₹",
                f"₹{stock['change_rupees']:.2f}"
            )

            y.metric(
                "CHANGE %",
                f"{stock['change_percent']:.2f}%"
            )

            z.metric(
                "GAP",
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

    st.subheader("REJECTED DATA")

    if rejected.empty:

        st.success("No invalid records found.")

    else:

        st.warning(
            f"{len(rejected)} records excluded "
            "from AI ranking."
        )

        st.dataframe(
            rejected[
                [
                    "symbol",
                    "bid_qty",
                    "ask_qty",
                    "indicative_volume",
                    "data_quality"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    csv = ranked.head(top_n).to_csv(index=False)

    st.download_button(
        "DOWNLOAD TOP STOCKS CSV",
        csv,
        "AI_Preopen_V1_3.csv",
        "text/csv",
        use_container_width=True
    )

    rejected_csv = rejected.to_csv(index=False)

    st.download_button(
        "DOWNLOAD REJECTED DATA CSV",
        rejected_csv,
        "AI_Preopen_Rejected.csv",
        "text/csv",
        use_container_width=True
    )

    st.caption(
        "Trend scores are heuristic indicators, "
        "not validated probabilities. "
        "No automatic trading is performed."
    )

else:

    st.info(
        "Press FETCH NSE DATA to start scanning."
    )


st.divider()

st.caption(
    "AI PRE-OPEN SCANNER V1.3 | NSE Data"
)
