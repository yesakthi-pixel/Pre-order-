
import requests
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo


NSE_URL = (
    "https://www.nseindia.com/api/"
    "market-data-pre-open?key=ALL"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 "
        "Safari/537.36"
    ),
    "Accept": "application/json",
    "Referer": "https://www.nseindia.com/"
}


def to_number(value):
    try:
        if value is None:
            return 0.0

        if isinstance(value, str):
            value = value.replace(",", "").strip()

        return float(value)
    except (ValueError, TypeError):
        return 0.0


def fetch_nse_preopen():

    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        session.get(
            "https://www.nseindia.com/",
            timeout=15
        )

        response = session.get(
            NSE_URL,
            timeout=25
        )

        response.raise_for_status()

        payload = response.json()
        rows = payload.get("data", [])

        if not isinstance(rows, list):
            raise ValueError("Unexpected NSE data format")

        records = []

        for item in rows:

            meta = item.get("metadata") or {}
            detail = item.get("detail") or {}
            market = detail.get("preOpenMarket") or {}

            if not isinstance(meta, dict):
                continue

            if not isinstance(market, dict):
                continue

            symbol = meta.get("symbol", "")

            if not symbol:
                continue

            # Pre-open price ladder
            ladder = market.get("preopen") or []

            if not isinstance(ladder, list):
                ladder = []

            bid_qty = to_number(
                market.get("totalBuyQuantity")
            )

            ask_qty = to_number(
                market.get("totalSellQuantity")
            )

            # Calculate quantities from ladder if totals absent
            if bid_qty == 0:
                bid_qty = sum(
                    to_number(x.get("buyQty"))
                    for x in ladder
                    if isinstance(x, dict)
                )

            if ask_qty == 0:
                ask_qty = sum(
                    to_number(x.get("sellQty"))
                    for x in ladder
                    if isinstance(x, dict)
                )

            # Best visible bid and ask prices
            bid_levels = [
                x for x in ladder
                if isinstance(x, dict)
                and to_number(x.get("buyQty")) > 0
            ]

            ask_levels = [
                x for x in ladder
                if isinstance(x, dict)
                and to_number(x.get("sellQty")) > 0
            ]

            best_bid = max(
                [to_number(x.get("price")) for x in bid_levels],
                default=0
            )

            best_ask = min(
                [to_number(x.get("price")) for x in ask_levels],
                default=0
            )

            records.append({
                "symbol": symbol,
                "company": meta.get("companyName", ""),
                "bid_qty": bid_qty,
                "ask_qty": ask_qty,
                "best_bid": best_bid,
                "best_ask": best_ask,
                "indicative_price": to_number(
                    market.get("IEP")
                ),
                "indicative_volume": to_number(
                    market.get("totalTradedVolume")
                ),
                "previous_close": to_number(
                    meta.get("previousClose")
                )
            })

        if not records:
            return pd.DataFrame(), "No NSE records found"

        df = pd.DataFrame(records)

        df = df.drop_duplicates(
            subset=["symbol"]
        )

        return df, "SUCCESS"

    except requests.exceptions.HTTPError as e:
        return pd.DataFrame(), f"NSE HTTP Error: {e}"

    except requests.exceptions.RequestException as e:
        return pd.DataFrame(), f"NSE Network Error: {e}"

    except (ValueError, TypeError, KeyError) as e:
        return pd.DataFrame(), f"NSE Data Error: {e}"

    except Exception as e:
        return pd.DataFrame(), f"Unexpected Error: {e}"
