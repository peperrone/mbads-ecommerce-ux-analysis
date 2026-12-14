"""Streaming audit for the October 2019 REES46 event CSV."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
CSV = ROOT / "2019-Oct.csv" / "2019-Oct.csv"
CHUNK = 1_000_000
P = 14
REGS = 1 << P
MASK = REGS - 1
registers = {"user_id": np.zeros(REGS, dtype=np.uint8), "user_session": np.zeros(REGS, dtype=np.uint8)}
id_hashes = {k: [] for k in registers}
outcome_hashes = {k: [] for k in ("cart", "purchase", "remove_from_cart")}
events, nulls = Counter(), Counter()
rows = 0
bad_price = negative_price = bad_time = chunk_duplicate_rows = 0
min_time = max_time = None
columns = ["event_time", "event_type", "product_id", "category_id", "category_code", "brand", "price", "user_id", "user_session"]
last_hash = None

def hll_add(reg, values):
    x = values.to_numpy(dtype=np.uint64, copy=False)
    idx = (x & MASK).astype(np.int64)
    w = x >> P
    # Count leading zeros in the remaining 64-P bits.
    bits = 64 - P
    z = np.where(w == 0, bits + 1, bits - np.floor(np.log2(np.maximum(w, 1))).astype(np.int64))
    np.maximum.at(reg, idx, z)

def hll_count(reg):
    alpha = 0.7213 / (1 + 1.079 / REGS)
    inv = np.exp2(-reg.astype(np.float64)).sum()
    est = alpha * REGS * REGS / inv
    zeros = int((reg == 0).sum())
    if est <= 2.5 * REGS and zeros:
        est = REGS * np.log(REGS / zeros)
    return int(round(est))

reader = pd.read_csv(CSV, chunksize=CHUNK, dtype={c:"string" for c in columns}, keep_default_na=True, na_values=[""])
for i, df in enumerate(reader, 1):
    rows += len(df)
    events.update(df["event_type"].fillna("<NULL>").value_counts().to_dict())
    for c in columns:
        nulls[c] += int(df[c].isna().sum())
    price = pd.to_numeric(df["price"], errors="coerce")
    bad_price += int(price.isna().sum())
    negative_price += int((price < 0).sum())
    dt = pd.to_datetime(df["event_time"], utc=True, errors="coerce")
    bad_time += int(dt.isna().sum())
    lo, hi = dt.min(), dt.max()
    if pd.notna(lo) and (min_time is None or lo < min_time): min_time = lo
    if pd.notna(hi) and (max_time is None or hi > max_time): max_time = hi

    for col in ("user_id", "user_session"):
        s = df[col].dropna()
        hv = pd.util.hash_pandas_object(s, index=False).astype("uint64")
        hll_add(registers[col], hv)
        id_hashes[col].append(hv.unique())
    sess = df["user_session"]
    for event in outcome_hashes:
        hv = pd.util.hash_pandas_object(sess[df["event_type"].eq(event).fillna(False)].dropna(), index=False).astype("uint64")
        outcome_hashes[event].append(hv.unique())

    rowhv = pd.util.hash_pandas_object(df, index=False).astype("uint64")
    dup = int(rowhv.duplicated().sum())
    if last_hash is not None and len(rowhv) and rowhv.iloc[0] == last_hash:
        dup += 1
    chunk_duplicate_rows += dup
    last_hash = int(rowhv.iloc[-1]) if len(rowhv) else last_hash
    print(json.dumps({"chunk":i,"rows_processed":rows}), flush=True)

def merge_unique(arrays):
    if not arrays:
        return np.array([], dtype=np.uint64)
    return np.unique(np.concatenate(arrays))

ids = {k: merge_unique(v) for k, v in id_hashes.items()}
outcomes = {k: merge_unique(v) for k, v in outcome_hashes.items()}
cart, purchase, remove = (outcomes[k] for k in ("cart", "purchase", "remove_from_cart"))
summary = {
    "file_bytes": CSV.stat().st_size,
    "rows": rows,
    "columns": columns,
    "event_counts": dict(events),
    "null_counts": dict(nulls),
    "bad_or_missing_price": bad_price,
    "negative_price": negative_price,
    "bad_or_missing_timestamp": bad_time,
    "min_utc": str(min_time), "max_utc": str(max_time),
    "distinct_users_hll_estimate": hll_count(registers["user_id"]),
    "distinct_sessions_hll_estimate": hll_count(registers["user_session"]),
    "sessions_with_cart_exact_by_64bit_hash": int(len(outcomes["cart"])),
    "sessions_with_purchase_exact_by_64bit_hash": int(len(purchase)),
    "sessions_with_remove_exact_by_64bit_hash": int(len(remove)),
    "sessions_cart_and_purchase_exact_by_64bit_hash": int(len(np.intersect1d(cart, purchase, assume_unique=True))),
    "sessions_cart_no_purchase_exact_by_64bit_hash": int(len(cart) - len(np.intersect1d(cart, purchase, assume_unique=True))),
    "within_chunk_duplicate_rows_exact_plus_boundary": chunk_duplicate_rows,
    "duplicate_check_note": "Exact row duplicates checked within each 1M-row chunk and across adjacent chunk boundary; whole-file duplicate hashes are not retained. Session ID metrics use 64-bit fingerprints (negligible collision risk). Distinct user/session totals use HLL estimates (~0.8% nominal relative error).",
}
(ROOT / "audit_oct_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
print("FINAL", json.dumps(summary, ensure_ascii=False), flush=True)
