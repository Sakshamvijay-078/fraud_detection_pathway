import os
import json
import logging
from dotenv import load_dotenv
from typing import List, Any
from datetime import datetime
from pydantic import BaseModel
from llama_cpp import Llama

load_dotenv()

# ----------------------------
# Logging
# ----------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ----------------------------
# Configuration
# ----------------------------
MODEL_PATH = "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"

# Folder where app.py lives
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INPUT_TRANSACTIONS_FILE = os.path.join(BASE_DIR, "fraud_with_deviation.json")
OUTPUT_REPORTS_FILE = os.path.join(BASE_DIR, "..", "frontend", "public", "fraud_reports.json")

os.environ["OMP_NUM_THREADS"] = "4"

logger.info("Loading quantized TinyLlama model (GGUF)...")

llm = None
try:
    llm = Llama(
        model_path=MODEL_PATH,
        n_ctx=2048,
        n_threads=4,
        n_gpu_layers=0,
        verbose=False,
        n_batch=512,
    )
    logger.info("✓ Model loaded successfully!")
except Exception as e:
    logger.error(f"Failed to load model: {e}")
    llm = None

# ----------------------------
# Helper: robust float parser
# ----------------------------
def _to_float(value: Any, default: float = 0.0) -> float:
    """
    Convert various string/number formats to float.
    Handles values like 4857.88, "95.2%", "0.0%", "nan", "".
    """
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        v = value.strip()
        if v.endswith("%"):
            v = v[:-1]  # remove trailing %
        if v.lower() in {"nan", ""}:
            return default
        try:
            return float(v)
        except ValueError:
            return default
    return default

# ----------------------------
# Domain models (existing internal schema)
# ----------------------------
class Deviation(BaseModel):
    attribute_name: str
    current_value: float
    historical_avg: float
    deviation_score: float
    threshold_exceeded: str
    severity: str

class UserDetails(BaseModel):
    account_type: str
    location: str

class TransactionInput(BaseModel):
    tx_id: str
    user_id: str
    timestamp: str
    amount: float
    currency: str
    merchant_id: str
    merchant_category: str
    fraud_score: float
    user_details: UserDetails
    deviations: List[Deviation]

# ----------------------------
# New payload models (your JSON structure)
# ----------------------------
class NewDeviation(BaseModel):
    user_id: str
    attribute_name: str
    attribute_type: str
    current_value: Any          # float or str
    historical_avg: Any         # float or str
    historical_std: Any         # float or str
    deviation_type: str
    deviation_score: float
    deviation_amount: Any       # float or str
    deviation_percent: Any      # float or str like "95.2%"
    threshold: float
    threshold_exceeded: str
    severity: str

class NewTransaction(BaseModel):
    transaction_id: str
    account_id: str
    transaction_time: str
    transaction_amount: float
    mode_of_payment: str
    from_location: str
    to_location: str
    currency: str
    payment_route: str
    merchant_id: str
    merchant_category: str
    predicted_label: int
    final_score: float
    deviation: List[NewDeviation]

# ----------------------------
# Mapping: NewTransaction -> TransactionInput
# ----------------------------
def map_new_to_old(tx: NewTransaction) -> TransactionInput:
    user_details = UserDetails(
        account_type="savings",
        location=tx.from_location
    )

    deviations: List[Deviation] = []
    for d in tx.deviation:
        hist_avg = _to_float(d.historical_avg, default=0.0)
        dev_percent = _to_float(d.deviation_percent, default=0.0)

        deviations.append(
            Deviation(
                attribute_name=d.attribute_name,
                current_value=dev_percent,                 # numeric deviation strength
                historical_avg=hist_avg,
                deviation_score=d.deviation_score,
                threshold_exceeded=d.threshold_exceeded.lower(),  # "Yes"/"No" -> "yes"/"no"
                severity=d.severity.lower()                       # "CRITICAL" -> "critical"
            )
        )

    return TransactionInput(
        tx_id=tx.transaction_id,
        user_id=tx.account_id,
        timestamp=tx.transaction_time,
        amount=tx.transaction_amount,
        currency=tx.currency,
        merchant_id=tx.merchant_id,
        merchant_category=tx.merchant_category,
        fraud_score=tx.final_score,
        user_details=user_details,
        deviations=deviations
    )

# ----------------------------
# Core risk engine (same as your API logic)
# ----------------------------
def calculate_risk_metrics(transaction: TransactionInput):
    critical_count = sum(1 for d in transaction.deviations if d.severity == "critical")
    high_count = sum(1 for d in transaction.deviations if d.severity == "high")
    medium_count = sum(1 for d in transaction.deviations if d.severity == "medium")

    if transaction.fraud_score >= 0.85 or critical_count >= 2:
        risk_level = "CRITICAL"
        risk_score = 95
    elif transaction.fraud_score >= 0.70 or critical_count >= 1:
        risk_level = "HIGH"
        risk_score = 80
    elif transaction.fraud_score >= 0.50 or high_count >= 2:
        risk_level = "MEDIUM"
        risk_score = 60
    else:
        risk_level = "LOW"
        risk_score = 30

    deviation_details = []
    for d in transaction.deviations:
        if d.historical_avg > 0:
            deviation_pct = ((d.current_value - d.historical_avg) / d.historical_avg) * 100
        else:
            deviation_pct = 999 if d.current_value > 0 else 0

        deviation_details.append(
            {
                "attribute": d.attribute_name,
                "current": d.current_value,
                "average": d.historical_avg,
                "deviation_percent": round(deviation_pct, 1),
                "severity": d.severity,
            }
        )

    return {
        "risk_level": risk_level,
        "risk_score": risk_score,
        "critical_count": critical_count,
        "high_count": high_count,
        "medium_count": medium_count,
        "deviation_details": deviation_details,
    }

def generate_llm_narrative(transaction: TransactionInput, metrics: dict) -> str:
    if llm is None:
        return "Automated analysis unavailable. Manual review required."

    try:
        top_deviations = sorted(
            metrics["deviation_details"],
            key=lambda x: (
                x["severity"] == "critical",
                x["severity"] == "high",
                abs(x["deviation_percent"]),
            ),
            reverse=True,
        )[:2]

        deviation_context = " and ".join(
            [
                f"{d['attribute']} shows {abs(d['deviation_percent']):.0f}% deviation from baseline"
                for d in top_deviations
            ]
        )

        prompt = (
            f"A {transaction.currency} {transaction.amount} transaction at "
            f"{transaction.merchant_category} merchant in {transaction.user_details.location}. "
            f"Fraud score: {transaction.fraud_score}. {deviation_context}.\n\n"
            "Write 1 clear sentence explaining why this is suspicious:"
        )

        formatted_prompt = f"""<|system|>
You are a fraud analyst. Write ONE clear sentence only.</s>
<|user|>
{prompt}</s>
<|assistant|>
"""

        response = llm(
            formatted_prompt,
            max_tokens=60,
            temperature=0.7,
            top_p=0.9,
            repeat_penalty=1.3,
            stop=["</s>", "\n", "<|user|>"],
            echo=False,
        )

        explanation = response["choices"][0]["text"].strip()
        explanation = explanation.replace("Response:", "").replace("1.", "").strip()
        if len(explanation) < 15:
            explanation = (
                "Transaction exhibits unusual patterns inconsistent with user's historical behavior, "
                f"triggering {metrics['critical_count'] + metrics['high_count']} high-severity alerts."
            )

        return explanation

    except Exception as e:
        logger.error(f"LLM Error: {e}")
        return (
            "Unusual transaction pattern detected with "
            f"{metrics['critical_count']} critical and {metrics['high_count']} "
            "high-severity deviations from baseline behavior."
        )

def determine_action(risk_level: str, fraud_score: float) -> dict:
    actions = {
        "CRITICAL": {
            "immediate": "BLOCK TRANSACTION",
            "next_steps": "Immediate manual review required. Contact user for verification.",
            "timeline": "Within 15 minutes",
        },
        "HIGH": {
            "immediate": "HOLD FOR REVIEW",
            "next_steps": "Manual review by fraud analyst required before processing.",
            "timeline": "Within 2 hours",
        },
        "MEDIUM": {
            "immediate": "FLAG FOR MONITORING",
            "next_steps": "Enhanced monitoring for next 7 days. Review if additional alerts occur.",
            "timeline": "Within 24 hours",
        },
        "LOW": {
            "immediate": "ALLOW WITH MONITORING",
            "next_steps": "Standard monitoring. No immediate action required.",
            "timeline": "Routine review",
        },
    }
    return actions.get(risk_level, actions["MEDIUM"])

# ----------------------------
# JSON load/save helpers
# ----------------------------
def load_transactions(path: str) -> List[NewTransaction]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Input file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [NewTransaction(**item) for item in data]

def load_existing_reports(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Expecting {tx_id: report, ...}
    if isinstance(data, dict):
        return data
    # If file is a list, convert to dict by transaction id
    reports_by_id = {}
    for r in data:
        tx_id = r.get("transaction", {}).get("id")
        if tx_id:
            reports_by_id[tx_id] = r
    return reports_by_id

def save_reports(path: str, reports_by_id: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(reports_by_id, f, indent=2)

# ----------------------------
# Batch processing logic
# ----------------------------
def generate_reports_batch():
    if llm is None:
        raise RuntimeError("LLM model not loaded; cannot generate reports")

    logger.info(f"Reading transactions from {INPUT_TRANSACTIONS_FILE}")
    transactions = load_transactions(INPUT_TRANSACTIONS_FILE)

    logger.info(f"Loading existing reports from {OUTPUT_REPORTS_FILE} (if any)")
    reports_db = load_existing_reports(OUTPUT_REPORTS_FILE)

    new_count = 0
    for tx in transactions:
        tx_id = tx.transaction_id
        if tx_id in reports_db:
            logger.info(f"Skipping {tx_id}: report already exists")
            continue

        logger.info(f"Generating report for {tx_id}")
        normalized = map_new_to_old(tx)
        metrics = calculate_risk_metrics(normalized)
        narrative = generate_llm_narrative(normalized, metrics)
        action_plan = determine_action(metrics["risk_level"], normalized.fraud_score)

        report = {
            "report_id": f"FR-{normalized.tx_id}",
            "generated_at": datetime.now().isoformat(),
            "analyzed_by": "Automated Fraud Detection System v3.0",
            "transaction": {
                "id": normalized.tx_id,
                "user_id": normalized.user_id,
                "timestamp": normalized.timestamp,
                "amount": normalized.amount,
                "currency": normalized.currency,
                "merchant": normalized.merchant_category,
                "location": normalized.user_details.location,
            },
            "risk_assessment": {
                "risk_level": metrics["risk_level"],
                "risk_score": metrics["risk_score"],
                "fraud_probability": normalized.fraud_score,
                "confidence": "HIGH" if metrics["critical_count"] >= 1 else "MEDIUM",
            },
            "analysis": {
                "summary": narrative,
                "alerts_triggered": {
                    "critical": metrics["critical_count"],
                    "high": metrics["high_count"],
                    "medium": metrics["medium_count"],
                },
                "key_deviations": [
                    {
                        "factor": d["attribute"],
                        "current_value": d["current"],
                        "baseline_value": d["average"],
                        "deviation": f"{d['deviation_percent']:+.1f}%",
                        "severity": d["severity"],
                    }
                    for d in metrics["deviation_details"][:3]
                ],
            },
            "recommendations": {
                "immediate_action": action_plan["immediate"],
                "next_steps": action_plan["next_steps"],
                "review_timeline": action_plan["timeline"],
            },
            "metadata": {
                "model": "TinyLlama-Q4_K_M + Rules",
                "report_version": "3.0",
            },
        }

        reports_db[tx_id] = report
        new_count += 1

    save_reports(OUTPUT_REPORTS_FILE, reports_db)
    logger.info(
        f"Saved {len(reports_db)} total reports to {OUTPUT_REPORTS_FILE} (newly added: {new_count})"
    )

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 Offline Fraud Report Generator")
    print(f"📦 Model: TinyLlama-Q4_K_M + Rule Engine")
    print(f"📥 Input:  {INPUT_TRANSACTIONS_FILE}")
    print(f"📤 Output: {OUTPUT_REPORTS_FILE}")
    print(f"✅ Status: {'READY' if llm else 'DEGRADED'}")
    print("=" * 70)

    generate_reports_batch()
