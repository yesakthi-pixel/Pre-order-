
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
        return "PRE-OPEN"

    if time(9, 10) <= current < time(9, 15):
        return "MATCHING / BUFFER"

    if time(9, 15) <= current <= time(15, 30):
        return "NORMAL MARKET"

    return "MARKET CLOSED"


st.title("📈 AI PRE-OPEN SCANNER V1.4")

st.caption(
    "NSE | Smart Ranking | Data Quality | Trend Analysis"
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

top_n = st.selectbox(
    "Top Stocks",
    [10, 20, 30, 50],
    index=1
)


if st.button(
    "🔄 FETCH NSE DATA",
    type="primary",
    width="stretch"
):

    try:

        with st.spinner("Fetching NSE data..."):

            result = fetch_nse_preopen()

            if (
                not isinstance(result, tuple)
                or len(result) != 2
            ):
                st.error(
                    "Invalid NSE function response. "
                    "Check nse_preopen_data.py."
                )

            else:

                df, message = result

                if df is None or df.empty:

                    st.error(str(message))

                    for key in [
                        "raw_data",
                        "ranked_data",
                        "rejected_data"
                    ]:
                        st.session_state.pop(key, None)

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
                        f"Received {len(df)} NSE records"
                    )

    except Exception as e:

        st.error(
            f"Scanner Error: {type(e).__name__}: {e}"
        )


if "raw_data" in st.session_state:

    raw = st.session_state["raw_data"]
    ranked = st.session_state["ranked_data"]
    rejected = st.session_state["rejected_data"]

    st.divider()

    st.subheader("📋 DATA QUALITY REPORT")

    a, b, c = st.columns(3)

    a.metric("Total Records", len(raw))
    b.metric("Valid Stocks", len(ranked))
    c.metric("Rejected Stocks", len(rejected))

    st.caption(
        "Retrieved: "
        + st.session_state["fetch_time"].strftime(
            "%d-%m-%Y %H:%M:%S IST"
        )
    )

    if market_status() != "PRE-OPEN":
        st.warning(
            "Pre-open session is not active. "
            "This data may be a previous or non-live snapshot."
        )

    st.divider()

    st.subheader("🏆 TOP AI RANKED STOCKS")

    if ranked.empty:

        st.warning(
            "No stocks passed the data-quality filters. "
            "Check the Rejected Data section."
        )

    else:

        top = ranked.head(top_n).copy()

        display_columns = [
            "rank",
            "symbol",
            "company",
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

        display_columns = [
            col for col in display_columns
            if col in top.columns
        ]

        st.dataframe(
            top[display_columns].round(2),
            width="stretch",
            hide_index=True
        )

        st.divider()

        st.subheader("📊 TREND ANALYSIS")

        for _, stock in top.head(10).iterrows():

            rank = int(stock.get("rank", 0))
            symbol = stock.get("symbol", "UNKNOWN")
            signal = stock.get("trend_signal", "NEUTRAL")

            with st.expander(
                f"#{rank} {symbol} | {signal}"
            ):

                a, b, c = st.columns(3)

                a.metric(
                    "UPTREND SCORE",
                    f"{stock.get('uptrend_score', 50):.1f}%"
                )

                b.metric(
                    "DOWNTREND SCORE",
                    f"{stock.get('downtrend_score', 50):.1f}%"
                )

                c.metric(
                    "AI SCORE",
                    f"{stock.get('ai_score', 0):.1f}/100"
                )

                x, y, z = st.columns(3)

                x.metric(
                    "CHANGE ₹",
                    f"₹{stock.get('change_rupees', 0):.2f}"
                )

                y.metric(
                    "CHANGE %",
                    f"{stock.get('change_percent', 0):.2f}%"
                )

                z.metric(
                    "GAP",
                    stock.get("gap_signal", "FLAT")
                )

                st.write(
                    f"Bid Quantity: {stock.get('bid_qty', 0):,.0f}"
                )

                st.write(
                    f"Ask Quantity: {stock.get('ask_qty', 0):,.0f}"
                )

                st.write(
                    f"Bid / Ask Ratio: "
                    f"{stock.get('bid_ask_ratio', 0):.2f}"
                )

    st.divider()

    st.subheader("⚠️ REJECTED DATA")

    if rejected.empty:

        st.success("No rejected records.")

    else:

        st.warning(
            f"{len(rejected)} stocks excluded from ranking."
        )

        reject_columns = [
            "symbol",
            "bid_qty",
            "ask_qty",
            "indicative_volume",
            "data_quality"
        ]

        st.dataframe(
            rejected[reject_columns],
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "DOWNLOAD REJECTED CSV",
            rejected.to_csv(index=False),
            "Rejected_Stocks.csv",
            "text/csv",
            width="stretch"
        )

    st.divider()

    st.download_button(
        "📥 DOWNLOAD AI RANKING CSV",
        ranked.head(top_n).to_csv(index=False),
        "AI_Preopen_V1_4.csv",
        "text/csv",
        width="stretch"
    )

    st.caption(
        "Trend scores are heuristic indicators, "
        "not validated probabilities. "
        "No automatic trades are executed."
    )

else:

    st.info(
        "Press FETCH NSE DATA to start scanning."
    )


st.divider()

st.caption(
    "AI PRE-OPEN SCANNER V1.4 | NSE Data"
)
