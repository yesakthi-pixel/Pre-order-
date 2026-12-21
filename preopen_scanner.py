
import pandas as pd
import numpy as np


def calculate_preopen_score(df):

    df = df.copy()

    required = [
        "symbol",
        "bid_qty",
        "ask_qty",
        "indicative_volume",
        "indicative_price",
        "previous_close"
    ]

    for col in required:
        if col not in df.columns:
            df[col] = 0

    numeric_cols = required[1:]

    for col in numeric_cols:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        ).fillna(0)

    # Bid / Ask Ratio
    df["bid_ask_ratio"] = np.where(
        df["ask_qty"] > 0,
        df["bid_qty"] / df["ask_qty"],
        np.nan
    )

    # Bid Imbalance
    total = df["bid_qty"] + df["ask_qty"]

    df["bid_imbalance"] = np.where(
        total > 0,
        (df["bid_qty"] - df["ask_qty"]) / total * 100,
        0
    )

    # Price Change
    df["price_change_pct"] = np.where(
        df["previous_close"] > 0,
        (df["indicative_price"] /
         df["previous_close"] - 1) * 100,
        0
    )

    def score(series):
        return series.rank(pct=True).fillna(0) * 100

    df["volume_score"] = score(
        df["indicative_volume"]
    )

    df["bid_score"] = score(df["bid_qty"])

    df["ratio_score"] = score(
        df["bid_ask_ratio"]
    )

    df["imbalance_score"] = score(
        df["bid_imbalance"]
    )

    df["price_score"] = score(
        df["price_change_pct"]
    )

    # Combined Ranking
    df["ai_score"] = (
        df["volume_score"] * 0.25 +
        df["bid_score"] * 0.25 +
        df["ratio_score"] * 0.20 +
        df["imbalance_score"] * 0.20 +
        df["price_score"] * 0.10
    )

    df = df.sort_values(
        "ai_score",
        ascending=False
    ).reset_index(drop=True)

    df["rank"] = range(1, len(df) + 1)

    return df


def get_top_stocks(df, top_n=20):

    ranked = calculate_preopen_score(df)

    return ranked.head(top_n)
