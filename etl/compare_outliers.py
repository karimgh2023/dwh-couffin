"""Why not IQR? Compares both outlier methods: python -m etl.compare_outliers

IQR uses one interval per product for the whole period, so it also rejects real
seasonal peaks. Our method compares each price with its neighbours in time.
"""
import pandas as pd

from . import extract, transform


def main():
    df = extract.prices()
    df["type"] = df["type"].str.strip()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["type", "date"]).reset_index(drop=True)
    iqr_flags = pd.Series(False, index=df.index)
    our_flags = pd.Series(False, index=df.index)

    for col in transform.PRICE_COLS:
        price = df[col].where(df[col] > 0).astype(float)
        by_product = price.groupby(df["type"])
        q1, q3 = by_product.transform("quantile", 0.25), by_product.transform("quantile", 0.75)
        margin = 1.5 * (q3 - q1)
        iqr_flags |= (price < q1 - margin) | (price > q3 + margin)
        our_flags |= transform.is_typo(price, df["type"])

    both = iqr_flags & our_flags
    print(f"Rows rejected by IQR        : {iqr_flags.sum()}")
    print(f"Rows rejected by our method : {our_flags.sum()}")
    print(f"Rejected by both            : {both.sum()}")
    print("\nRejected by IQR only, by product:")
    print(df.loc[iqr_flags & ~our_flags, "type"].value_counts().to_string())
    print("\nTyping errors that IQR misses:")
    missed = df.loc[our_flags & ~iqr_flags, ["date", "type"] + transform.PRICE_COLS]
    print(missed.to_string(index=False) if len(missed) else "none")


if __name__ == "__main__":
    main()
