"""Accept the stream and make it ready for fraud detection UDF"""
import pathway as pw
import logging
import os
import pickle
import pandas as pd
import lightgbm as lgb
from datetime import datetime
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global model variables
MODELS = {}
NUMERIC_COLS = [
    "transaction_amount", "velocity_transaction_per_hour", "velocity_transaction_per_24h",
    "avg_transaction_amount", "highest_payment_done", "second_highest_payment_done",
    "total_transactions", "user_age"
]
CAT_COLS = ["mode_of_payment", "currency", "payment_route", "merchant_category",
            "user_city", "user_state", "user_country", "primary_device",
            "secondary_device", "peak_time_range"]

CONF_HIGH = float(os.getenv("CONF_HIGH", 0.95))
CONF_LOW = float(os.getenv("CONF_LOW", 0.05))
FINAL_THRESHOLD = float(os.getenv("FINAL_THRESHOLD", 0.5))

def _load_models():
    """Load models once globally at module import"""
    global MODELS
    try:
        MODELS["oza"] = pickle.load(open(os.getenv("OZA_PATH", "trained_models/oza_model_2.pkl"), "rb"))
        MODELS["hat"] = pickle.load(open(os.getenv("HAT_PATH", "trained_models/hat_model_2.pkl"), "rb"))
        MODELS["meta"] = pickle.load(open(os.getenv("META_PATH", "trained_models/meta_model_2.pkl"), "rb"))
        MODELS["hst"] = pickle.load(open(os.getenv("HST_PATH", "trained_models/hst_model_2.pkl"), "rb"))
        MODELS["heavy"] = lgb.Booster(model_file=os.getenv("HEAVY_PATH", "trained_models/heavy_model_lgb_2.txt"))
        logger.info("✓ All 5 models loaded globally")
        print("✓ All 5 models loaded globally")
    except Exception as e:
        print(f"Model load failed → RULE-BASED: {e}")
        logger.warning(f"Model load failed → RULE-BASED: {e}")
        MODELS = None

# Load models....
_load_models()


@pw.udf
def predict_fraud(*args) -> tuple[int, float, str, str]:
    """
    PATHWAY GLOBAL UDF - 100 TPS READY
    args: (numeric1, numeric2, ..., cat1, cat2, ...)
    Returns: (label, score, path_used, timestamp)
    """
    # Map args to features using GLOBAL column lists
    features = dict(zip(NUMERIC_COLS + CAT_COLS, args))
    try:
        if not MODELS:
            score = _rule_based_score(features)
            return (int(score > 0.5), float(score), "rules", datetime.now().isoformat())
        
        # Prepare River features
        x_river = {}
        for k in NUMERIC_COLS:
            val = features.get(k, 0.0)
            x_river[k] = float(val) if val is not None else 0.0
        
        for k in CAT_COLS:
            x_river[k] = str(features.get(k, ""))
        
        x_hst = {k: float(v) for k, v in x_river.items() if k in NUMERIC_COLS}
        
        # River predictions
        oza_p = MODELS["oza"].predict_proba_one(x_river).get(1, 0.5)
        hat_p = MODELS["hat"].predict_proba_one(x_river).get(1, 0.5)
        hst_score = MODELS["hst"].score_one(x_hst)
        
        # Meta prediction
        meta_features = {"oza_p": float(oza_p), "hat_p": float(hat_p), "hst_score": float(hst_score)}
        meta_p = MODELS["meta"].predict_proba_one(meta_features).get(1, 0.5)
        
        # Decision logic
        final_score = float(meta_p)
        used_path = "meta"
        pred_label = 0
        
        if meta_p >= CONF_HIGH:
            pred_label = 1
            used_path = "meta_high"

        elif meta_p <= CONF_LOW:
            pred_label = 0 
            used_path = "meta_low"

        else:
            # LightGBM escalation
            lgb_data = pd.DataFrame({k: [v] for k, v in x_river.items()})
            if "user_age" in lgb_data.columns:
                lgb_data.drop(columns=["user_age"], inplace=True)
            for c in CAT_COLS:
                if c in lgb_data.columns:
                    lgb_data[c] = lgb_data[c].astype("category")
            
            heavy_p = float(MODELS["heavy"].predict(lgb_data)[0])
            final_score = (meta_p + heavy_p) / 2.0
            used_path = "escalated"
            pred_label = 1 if final_score >= FINAL_THRESHOLD else 0
        
        return (pred_label, final_score, used_path, datetime.now().isoformat())
    
    except Exception as e:
        logger.error(f"UDF prediction error: {e}")
        return (0, 0.0, "error", datetime.now().isoformat())

def _rule_based_score(features) -> float:
    """
    Simple rule-based fallback.
    Uses only columns that actually exist in the streaming schema.
    """
    try:
        # Safe converter
        def _to_float(x, default=0.0):
            try:
                return float(x)
            except (TypeError, ValueError):
                return default

        # Config for simple rules
        HIGH_AMOUNT = features.get("avg_transaction_amount", 0.0) * 3.0 + 1000.0
        VELOCITY_HOURLY = 10.0
        VELOCITY_DAILY = 30.0
        RISK_MERCHANT_CATEGORIES = {"4829", "6051", "7995"}  # crypto / transfers / gambling (if coded)

        risk_points = 0

        # Extract only existing fields
        amt = _to_float(features.get("transaction_amount"))
        v_hour = _to_float(features.get("total_transactions")) 
        v_day = _to_float(features.get("velocity_transaction_per_24h"))
        merchant_cat = str(features.get("merchant_category", "")).strip()

        # 1. High absolute amount
        if amt >= HIGH_AMOUNT:
            risk_points += 1

        # 2. High hourly velocity
        if v_hour > VELOCITY_HOURLY:
            risk_points += 1

        # 3. High daily velocity
        if v_day*24.0 > VELOCITY_DAILY:
            risk_points += 1

        # 4. Risky merchant category (if codes are used)
        if merchant_cat in RISK_MERCHANT_CATEGORIES:
            risk_points += 1

        # Map risk_points (0–5) → score in [0.1, 1.0]
        # 0 rules → 0.1 (low but non-zero), 5 rules → ~1.0
        base = 0.1
        per_rule = (1.0 - base) / 5.0
        score = base + per_rule * risk_points
        score = max(0.0, min(1.0, score))

        return float(score)

    except Exception as e:
        logger.error(f"Rule-based scoring error: {e}")
        # Conservative neutral-ish fallback
        return 0.3



# Export for pipeline import
FraudUDF = predict_fraud
