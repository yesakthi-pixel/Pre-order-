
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

    empty_df = pd.DataFrame()

    try:
        session = requests.Session()
        session.headers.update(HEADERS)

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
            return empty_df, "Invalid NSE response"

        records = []

        for item in rows:

            if not isinstance(item, dict):
                continue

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

            ladder = market.get("preopen") or []

            if not isinstance(ladder, list):
                ladder = []

            bid_qty = to_number(
                market.get("totalBuyQuantity")
            )

            ask_qty = to_number(
                market.get("totalSellQuantity")
            )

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
                [
                    to_number(x.get("price"))
                    for x in bid_levels
                ],
                default=0
            )

            best_ask = min(
                [
                    to_number(x.get("price"))
                    for x in ask_levels
                ],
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
            return empty_df, "NSE returned zero valid records"

        df = pd.DataFrame(records)

        df = df.drop_duplicates(
            subset=["symbol"]
        ).reset_index(drop=True)

        return df, "SUCCESS"

    except requests.exceptions.HTTPError as e:
        return empty_df, f"NSE HTTP Error: {e}"

    except requests.exceptions.RequestException as e:
        return empty_df, f"NSE Network Error: {e}"

    except (ValueError, TypeError, KeyError) as e:
        return empty_df, f"NSE Data Error: {e}"

    except Exception as e:
        return empty_df, f"Unexpected Error: {e}"
