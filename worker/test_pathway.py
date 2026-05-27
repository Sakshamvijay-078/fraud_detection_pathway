import uvicorn
import os
import logging
import certifi
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

# --- 1. NETWORK FIXES (CRITICAL) ---
# Force Python to use certifi's bundle for all background requests
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

# --- 2. Logging Setup ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Worker")

# --- 3. Configuration ---
PYWORKER_PORT = 9000
API_KEY = os.environ.get("OPENAI_API_TOKEN") or os.environ.get("OPENAI_API_KEY")

if not API_KEY:
    logger.critical("❌ ERROR: OPENAI_API_TOKEN is missing.")

# --- 4. Imports ---
import pathway as pw
from pathway.xpacks.llm.llms import OpenAIChat
from pathway.udfs import FixedDelayRetryStrategy
from openai import OpenAI, APIConnectionError, APIStatusError, AuthenticationError

# --- Data Models ---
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

reports_db = {}

# --- Logic ---

def query_llm_bypass(prompt: str) -> str:
    """
    Connects to OpenAI ignoring SSL Certificate errors.
    This fixes the 'Connection Error' on Mac/Corporate networks.
    """
    if not API_KEY:
        return "Configuration Error: OPENAI_API_TOKEN is not set."

    try:
        # Create a custom HTTP client that disables SSL verification
        http_client = httpx.Client(
            verify=False,  # <--- THE FIX: Ignore SSL Cert errors
            timeout=30.0
        )
        
        client = OpenAI(
            api_key=API_KEY,
            http_client=http_client # Inject the custom client
        )
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a Financial Risk Analyst."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content

    except AuthenticationError:
        return "LLM Error: Invalid API Key. Check your token."
    except Exception as e:
        logger.error(f"Generate Error: {e}")
        return f"LLM Processing Error: {str(e)}"

# --- FastAPI App ---
app = FastAPI()

@app.post("/generate_report")
async def generate_report(transaction: TransactionInput):
    logger.info(f"Processing TX: {transaction.tx_id}")

    # 1. Format Data
    deviations_str = ""
    for d in transaction.deviations:
        deviations_str += (f"- {d.attribute_name}: {d.current_value} "
                           f"(Avg: {d.historical_avg}) [{d.severity}]\n")

    prompt = f"""
    Analyze Transaction {transaction.tx_id}.
    Fraud Score: {transaction.fraud_score}
    Location: {transaction.user_details.location}
    Amount: {transaction.amount} {transaction.currency}
    
    Deviations:
    {deviations_str}
    
    Write a 2-sentence explanation of why this is flagged.
    """

    # 2. Execute with Bypass
    report_text = query_llm_bypass(prompt)
    
    # 3. Store
    result = {
        "tx_id": transaction.tx_id,
        "fraud_score": transaction.fraud_score,
        "analysis_report": report_text,
        "timestamp": transaction.timestamp
    }
    reports_db[transaction.tx_id] = result
    
    logger.info(f"Generated Report for {transaction.tx_id}")
    return result

@app.get("/report/{tx_id}")
async def get_report(tx_id: str):
    return reports_db.get(tx_id, {"error": "Report not found"})

if __name__ == "__main__":
    print(f"--- Starting Pathway Worker on Port {PYWORKER_PORT} ---")
    # Verify we are using the bypass logic
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    print("--- SSL Verification Disabled for Stability ---")
    uvicorn.run(app, host="0.0.0.0", port=PYWORKER_PORT)