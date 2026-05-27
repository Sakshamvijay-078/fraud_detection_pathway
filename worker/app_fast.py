import uvicorn
import os
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from llama_cpp import Llama

load_dotenv()

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
PYWORKER_PORT = 9001
MODEL_PATH = "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"

# Optimize CPU threads
os.environ["OMP_NUM_THREADS"] = "4"

logger.info("Loading quantized TinyLlama model (GGUF)...")
logger.info(f"Model path: {MODEL_PATH}")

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
    logger.info("✓ Quantized model loaded successfully!")
    logger.info("⚡ Expected inference speed: 1-3 seconds per request")
except FileNotFoundError:
    logger.error(f"Model file not found: {MODEL_PATH}")
    logger.error("Please download the model first")
    llm = None
except Exception as e:
    logger.error(f"Failed to load model: {e}")
    import traceback
    logger.error(traceback.format_exc())
    llm = None

# Data Models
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

def query_llm_fast(prompt: str) -> str:
    if llm is None:
        return "Error: Model not loaded."
    
    try:
        formatted_prompt = f"""<|system|>
You are a concise fraud analyst. Provide brief risk assessments.</s>
<|user|>
{prompt}</s>
<|assistant|>
"""
        
        response = llm(
            formatted_prompt,
            max_tokens=80,
            temperature=0.7,
            top_p=0.95,
            stop=["</s>", "<|user|>"],
            echo=False
        )
        
        answer = response['choices'][0]['text'].strip()
        return answer
        
    except Exception as e:
        logger.error(f"Generation Error: {e}")
        return f"Error: {str(e)}"

app = FastAPI(
    title="Fast TinyLlama Fraud Report API",
    description="Optimized local LLM with GGUF quantization",
    version="2.0.0-fast"
)

@app.get("/")
async def root():
    return {
        "message": "Fast TinyLlama Fraud Report API",
        "model": "TinyLlama-Q4_K_M-GGUF",
        "status": "ready" if llm is not None else "model_not_loaded",
        "speed": "~1-3 seconds"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy" if llm is not None else "unhealthy",
        "model": "TinyLlama-1.1B-Q4_K_M",
        "expected_speed": "1-3 seconds",
        "device": "CPU"
    }

@app.post("/generate_report")
async def generate_report(transaction: TransactionInput):
    if llm is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    logger.info(f"⚡ Processing: {transaction.tx_id}")
    
    deviations_summary = "; ".join([
        f"{d.attribute_name}: {d.current_value} vs {d.historical_avg} ({d.severity})"
        for d in transaction.deviations[:3]
    ])
    
    prompt = f"""Transaction Analysis:
- ID: {transaction.tx_id}
- Amount: {transaction.amount} {transaction.currency}
- Merchant: {transaction.merchant_category}
- Fraud Score: {transaction.fraud_score}
- Deviations: {deviations_summary}

Provide 2-sentence risk assessment:"""
    
    import time
    start = time.time()
    report_text = query_llm_fast(prompt)
    inference_time = time.time() - start
    
    logger.info(f"⚡ Generated in {inference_time:.2f}s")
    
    report_object = {
        "tx_id": transaction.tx_id,
        "fraud_score": transaction.fraud_score,
        "analysis_report": report_text,
        "timestamp": transaction.timestamp,
        "model": "TinyLlama-Q4_K_M",
        "inference_time_seconds": round(inference_time, 2)
    }
    
    reports_db[transaction.tx_id] = report_object
    return report_object

@app.get("/report/{tx_id}")
async def get_report(tx_id: str):
    report = reports_db.get(tx_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report

@app.get("/stats")
async def get_stats():
    avg_time = 0
    if reports_db:
        times = [r.get("inference_time_seconds", 0) for r in reports_db.values()]
        avg_time = sum(times) / len(times) if times else 0
    
    return {
        "total_reports": len(reports_db),
        "model": "TinyLlama-Q4_K_M",
        "avg_inference_time": round(avg_time, 2)
    }

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 Fast TinyLlama Server (GGUF Quantized)")
    print(f"📦 Model: TinyLlama-Q4_K_M")
    print(f"🔢 Port: {PYWORKER_PORT}")
    print(f"⚡ Speed: 1-3 seconds per request")
    print(f"✅ Status: {'READY' if llm else 'FAILED'}")
    print("=" * 70)
    
    uvicorn.run(app, host="0.0.0.0", port=PYWORKER_PORT)
