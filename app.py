
import streamlit as st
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

    if now.weekday() >= 5:
        return "MARKET CLOSED"

    current = now.time()

    if time(9, 0) <= current <= time(9, 10):
        return "PRE-OPEN"

    if time(9, 10) < current < time(9, 15):
        return "MATCHING / BUFFER"

    if time(9, 15) <= current <= time(15, 30):
        return "NORMAL MARKET"

    return "MARKET CLOSED"


st.title("📈 AI PRE-OPEN SCANNER V1.2")

now = datetime.now(IST)

c1, c2, c3 = st.columns(3)

c1.metric("INDIA TIME", now.strftime("%H:%M:%S"))
c2.metric("MARKET STATUS", market_status())
c3.metric("MARKET", "NSE")

st.divider()

top_n = st.selectbox(
    "Top Stocks",
    [10, 20, 30, 50],
    index=1
)

if st.button(
    "FETCH NSE PRE-OPEN DATA",
    type="primary",
    use_container_width=True
):

    try:

        with st.spinner("Connecting to NSE..."):

            result = fetch_nse_preopen()

            if not isinstance(result, tuple) or len(result) != 2:
                st.error(
                    "Invalid data function response. "
                    "Check nse_preopen_data.py version."
                )
            else:

                df, message = result

                if df is None or df.empty:
                    st.error(str(message))

                else:

                    ranked = get_top_stocks(
                        df,
                        top_n=len(df)
                    )

                    st.session_state["ranked_data"] = ranked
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


if "ranked_data" in st.session_state:

    ranked = st.session_state["ranked_data"]

    st.subheader("TOP AI RANKED STOCKS")

    st.caption(
        "Last fetched: "
        + st.session_state["fetch_time"].strftime(
            "%d-%m-%Y %H:%M:%S"
        )
    )

    if market_status() != "PRE-OPEN":
        st.warning(
            "Pre-open is not active. "
            "Displayed data may be a non-live snapshot."
        )

    top = ranked.head(top_n).copy()

    columns = [
        "rank", "symbol",
        "bid_qty", "ask_qty",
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

    columns = [
        c for c in columns if c in top.columns
    ]

    st.dataframe(
        top[columns].round(2),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("TREND ANALYSIS")

    for _, stock in top.head(10).iterrows():

        with st.expander(
            f"#{int(stock.get('rank', 0))} "
            f"{stock.get('symbol', 'UNKNOWN')} | "
            f"{stock.get('trend_signal', 'NEUTRAL')}"
        ):

            a, b, c = st.columns(3)

            a.metric(
                "UPTREND",
                f"{stock.get('uptrend_chance', 50):.1f}%"
            )

            b.metric(
                "DOWNTREND",
                f"{stock.get('downtrend_chance', 50):.1f}%"
            )

            c.metric(
                "AI SCORE",
                f"{stock.get('ai_score', 0):.1f}"
            )

            x, y = st.columns(2)

            x.metric(
                "CHANGE ₹",
                f"₹{stock.get('change_rupees', 0):.2f}"
            )

            y.metric(
                "CHANGE %",
                f"{stock.get('change_percent', 0):.2f}%"
            )

    st.download_button(
        "DOWNLOAD CSV",
        ranked.head(top_n).to_csv(index=False),
        "AI_Preopen_Ranking.csv",
        "text/csv"
    )

    st.caption(
        "Trend percentages are heuristic scores, "
        "not validated statistical probabilities."
    )


st.divider()

st.caption(
    "AI PRE-OPEN SCANNER | NSE DATA | V1.2"
)
