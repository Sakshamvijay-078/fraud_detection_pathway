#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Infinite online retrainer for fraud detection models.

- Reads analyst decisions from a JSONL file (one JSON object per line).
- For each new transaction_id:
    * Builds features using:
        - JSON fields (highest priority)
        - user.csv (account-level features)
        - enriched_transaction.csv (transaction-level fallback)
    * Creates a river feature dict (x_river).
    * Makes predictions with OZA, HAT, HST.
    * Uses these predictions as inputs to the META model.
    * Updates all online models (OZA, HAT, HST, META) exactly once.
- Keeps track of processed transaction_ids so we never retrain twice.
- Runs forever until interrupted (Ctrl + C).
"""

import os
import time
import json
import pickle
import pandas as pd


JSON_FEEDBACK_PATH = "/backend/data/analyst_decisions.json"
ENRICHED_TXN_PATH = "/output/enriched_stream/enriched_transactions.csv"
USER_PATH = "data/user_data/user_past_data.csv"
MERCHANT_PATH = "data/merchant_data/merchant_data.csv"  # currently not used for river features

OZA_PATH = "trained_models/oza_model_2.pkl"
HAT_PATH = "trained_models/hat_model_2.pkl"
META_PATH = "trained_models/meta_model_2.pkl"
HST_PATH = "trained_models/hst_model_2.pkl"

PROCESSED_IDS_PATH = "processed_ids.txt"
SAVE_EVERY = 50
POLL_INTERVAL_SEC = 5


river_feature_cols = [
    "transaction_amount",
    "mode_of_payment",
    "from_location",
    "to_location",
    "currency",
    "payment_route",
    "merchant_id",
    "merchant_category",
    "user_age",
    "user_city",
    "user_state",
    "user_country",
    "account_open_since",
    "velocity_transaction_per_hour",
    "velocity_transaction_per_24h",
    "avg_transaction_amount",
    "primary_device",
    "secondary_device",
    "peak_time_range",
    "total_transactions",
]


lgb_numeric_cols = []


def row_to_river_dict(row: pd.Series) -> dict:
    """
    Convert a Pandas Series row into a dictionary for River models.

    - For columns in river_feature_cols:
        * If column is also in lgb_numeric_cols -> float
        * Else -> string
    - Missing numeric -> 0.0
    - Missing categorical -> ""
    """
    x = {}
    for c in river_feature_cols:
        if c in row and pd.notna(row[c]):
            if c in lgb_numeric_cols:
                try:
                    x[c] = float(row[c])
                except Exception:
                    x[c] = 0.0
            else:
                x[c] = str(row[c])
        else:
            x[c] = 0.0 if c in lgb_numeric_cols else ""
    return x


def decision_to_label(decision: str) -> int:
    """
    Map analyst_decision (string) to label y in {0,1}.
    """
    if decision is None:
        return 0
    d = str(decision).strip().lower()
    fraud_like = {"rejected", "declined", "blocked", "fraud", "chargeback"}
    return 1 if d in fraud_like else 0


print("Loading base CSVs...")

df_txn = pd.read_csv(ENRICHED_TXN_PATH)
df_user = pd.read_csv(USER_PATH)
df_merchant = pd.read_csv(MERCHANT_PATH)

# Indexes for fast lookup
if "transaction_id" in df_txn.columns:
    df_txn = df_txn.set_index("transaction_id")
else:
    raise ValueError("enriched_transaction.csv must contain column 'transaction_id'")

if "account_id" in df_user.columns:
    df_user = df_user.set_index("account_id")
else:
    raise ValueError("user.csv must contain column 'account_id'")

if "merchant_id" in df_merchant.columns:
    df_merchant = df_merchant.set_index("merchant_id")
else:
    raise ValueError("merchants.csv must contain column 'merchant_id'")

print("✓ CSVs loaded and indexed.")


# infer which fields are numeric from df_txn and df_user
numeric_candidates = set()
for df in [df_txn, df_user]:
    for col, dtype in df.dtypes.items():
        if pd.api.types.is_numeric_dtype(dtype):
            numeric_candidates.add(col)

lgb_numeric_cols = [c for c in river_feature_cols if c in numeric_candidates]

print("Numeric feature columns inferred:", lgb_numeric_cols)


print("Loading online models from pickle...")

with open(OZA_PATH, "rb") as f:
    oza = pickle.load(f)
with open(HAT_PATH, "rb") as f:
    hat = pickle.load(f)
with open(META_PATH, "rb") as f:
    meta = pickle.load(f)
with open(HST_PATH, "rb") as f:
    hst = pickle.load(f)

print("✓ Models loaded.")


# =============== PROCESSED TRANSACTION IDs ===================

processed_ids = set()

if os.path.exists(PROCESSED_IDS_PATH):
    with open(PROCESSED_IDS_PATH, "r") as f:
        for line in f:
            tid = line.strip()
            if tid:
                processed_ids.add(tid)
    print(f"Loaded {len(processed_ids)} processed transaction_ids from {PROCESSED_IDS_PATH}.")
else:
    print("No existing processed_ids file. Starting fresh.")


def mark_processed(txn_id: str):
    """Persist that this transaction_id has been used for training."""
    processed_ids.add(txn_id)
    with open(PROCESSED_IDS_PATH, "a") as f:
        f.write(txn_id + "\n")


def build_feature_series_from_sources(rec: dict) -> pd.Series:
    """
    Build a pd.Series with EXACTLY the keys in `river_feature_cols` using:

    Priority:
      1) JSON fields (maximum use from JSON)
      2) user.csv (account-level features)
      3) enriched_transaction.csv (fallback for overlapping columns)
    """
    txn_id = rec.get("transaction_id")
    account_id = rec.get("account_id")
    merchant_id = rec.get("merchant_id")

    base_txn = {}
    user_feats = {}

    # Transaction row from enriched_transaction.csv as fallback
    if txn_id in df_txn.index:
        base_txn = df_txn.loc[txn_id].to_dict()
    else:
        print(f" transaction_id {txn_id} not found in enriched_transaction.csv. Relying on JSON + user.csv.")

    # User features from user.csv
    if account_id in df_user.index:
        u = df_user.loc[account_id].to_dict()
        user_feats = {
            "user_age": u.get("age"),
            "user_city": u.get("city"),
            "user_state": u.get("state"),
            "user_country": u.get("country"),
            "account_open_since": u.get("account_open_since"),
            "velocity_transaction_per_hour": u.get("velocity_transaction_per_hour"),
            "velocity_transaction_per_24h": u.get("velocity_transaction_per_24h"),
            "avg_transaction_amount": u.get("avg_transaction_amount"),
            "primary_device": u.get("primary_device"),
            "secondary_device": u.get("secondary_device"),
            "peak_time_range": u.get("peak_time_range"),
            "total_transactions": u.get("total_transactions"),
        }
    else:
        print(f" account_id {account_id} not found in user.csv for txn {txn_id}.")

    # (Optional) Merchant features (not currently used in river_feature_cols)
    if merchant_id is not None and str(merchant_id).lower() not in {"nan", "none", "n/a", ""}:
        if merchant_id not in df_merchant.index:
            print(f" merchant_id {merchant_id} not found in merchants.csv for txn {txn_id}.")

    # Start merged dict with CSV-based data
    merged = {}
    merged.update(base_txn)
    merged.update(user_feats)

    # JSON fields override everything for overlapping keys
    json_to_river_keys = [
        "transaction_amount",
        "mode_of_payment",
        "from_location",
        "to_location",
        "currency",
        "payment_route",
        "merchant_id",
        "merchant_category",
    ]
    for k in json_to_river_keys:
        if k in rec and rec[k] is not None:
            merged[k] = rec[k]

    # Normalize merchant_id "nan" to empty string
    if "merchant_id" in merged and str(merged["merchant_id"]).lower() == "nan":
        merged["merchant_id"] = ""

    # Build filtered dict with exactly river_feature_cols
    filtered = {k: merged.get(k, None) for k in river_feature_cols}
    return pd.Series(filtered)


print("\nStarting infinite retraining loop...")
print(f"Watching JSON feedback file: {JSON_FEEDBACK_PATH}\n")

update_count = 0

while True:
    try:
        # If feedback file not present yet, just wait
        if not os.path.exists(JSON_FEEDBACK_PATH):
            time.sleep(POLL_INTERVAL_SEC)
            continue

        new_examples = []

        # Read the entire JSONL each iteration, filter out txns already processed
        with open(JSON_FEEDBACK_PATH, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    print(" Skipping invalid JSON line:", line[:200])
                    continue

                txn_id = rec.get("transaction_id")
                if not txn_id:
                    print(" JSON without transaction_id, skipping.")
                    continue

                if txn_id in processed_ids:
                    continue

                new_examples.append(rec)

        if not new_examples:
            time.sleep(POLL_INTERVAL_SEC)
            continue

        # Process each new JSON record exactly once
        for rec in new_examples:
            txn_id = rec["transaction_id"]
            account_id = rec.get("account_id")

            # 1) Determine label y from analyst_decision
            y = decision_to_label(rec.get("analyst_decision"))

            if account_id is None:
                print(f"⚠️ No account_id for txn {txn_id}. Skipping.")
                mark_processed(txn_id)
                continue

            # 2) Build feature Series and river dict
            full_row = build_feature_series_from_sources(rec)
            x_river = row_to_river_dict(full_row)
            x_hst = {k: v for k, v in x_river.items() if isinstance(v, (int, float))}

            # 3) Make predictions (before learning) for meta features
            try:
                oza_p = oza.predict_proba_one(x_river).get(1, 0.5)
            except Exception:
                oza_p = 0.5

            try:
                hat_p = hat.predict_proba_one(x_river).get(1, 0.5)
            except Exception:
                hat_p = 0.5

            try:
                hst_score = hst.score_one(x_hst)
            except Exception:
                hst_score = 0.0

            meta_x = {
                "oza_p": float(oza_p),
                "hat_p": float(hat_p),
                "hst_score": float(hst_score),
            }

            # 4) Online learning step (incremental retraining)
            try:
                oza.learn_one(x_river, y)
            except Exception as e:
                print(f" OZA learn_one failed for txn {txn_id}: {e}")

            try:
                hat.learn_one(x_river, y)
            except Exception as e:
                print(f" HAT learn_one failed for txn {txn_id}: {e}")

            try:
                hst.learn_one(x_hst)
            except Exception as e:
                print(f" HST learn_one failed for txn {txn_id}: {e}")

            try:
                meta.learn_one(meta_x, y)
            except Exception as e:
                print(f" META learn_one failed for txn {txn_id}: {e}")

            # 5) Mark processed so this txn is never used again
            mark_processed(txn_id)

            update_count += 1
            if update_count % 10 == 0:
                print(f"✓ Processed {update_count} feedback events so far. Last txn: {txn_id}, y={y}")

            # 6) Periodically save models
            if update_count % SAVE_EVERY == 0:
                print("Saving updated models to disk...")
                with open(OZA_PATH, "wb") as f:
                    pickle.dump(oza, f)
                with open(HAT_PATH, "wb") as f:
                    pickle.dump(hat, f)
                with open(META_PATH, "wb") as f:
                    pickle.dump(meta, f)
                with open(HST_PATH, "wb") as f:
                    pickle.dump(hst, f)
                print("✓ Models saved.")

        # Wait a bit before reading the JSONL file again
        time.sleep(POLL_INTERVAL_SEC)

    except KeyboardInterrupt:
        print("\nReceived KeyboardInterrupt. Exiting retraining loop gracefully...")
        print("Saving models one last time...")
        with open(OZA_PATH, "wb") as f:
            pickle.dump(oza, f)
        with open(HAT_PATH, "wb") as f:
            pickle.dump(hat, f)
        with open(META_PATH, "wb") as f:
            pickle.dump(meta, f)
        with open(HST_PATH, "wb") as f:
            pickle.dump(hst, f)
        print("Done. Bye!")
        break

    except Exception as e:
        # Any unexpected error: log and keep going so it stays "infinite"
        print(f" Unexpected error in main loop: {e}")
        time.sleep(POLL_INTERVAL_SEC)
