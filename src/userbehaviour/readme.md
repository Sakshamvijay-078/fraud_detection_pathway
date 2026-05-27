text
# 🚨 Real-Time Fraud Detection System

Stream-based fraud detection system that builds user behavioral profiles and generates deviation reports when fraud is detected.

---

## 📋 Features

✅ **Real-time streaming** - Process transactions as they arrive  
✅ **Incremental profiling** - Build user profiles using Welford's algorithm  
✅ **Deviation analysis** - Z-Score (≥3.0) and AVF (<5%) metrics  
✅ **Severity ranking** - CRITICAL → HIGH → MEDIUM → LOW  
✅ **3 Output files** - User profiles, fraud transactions, deviation reports  

---

## 🚀 Quick Start

### 1. Prerequisites

**Install Python 3.8+**

**Install dependencies:**
pip install -r requirements.txt

text

**Start ClickHouse:**
docker run -d
--name clickhouse-server
-p 9000:9000 -p 8123:8123
-e CLICKHOUSE_PASSWORD='mypassword'
--ulimit nofile=262144:262144
clickhouse/clickhouse-server

Wait 10 seconds for startup
sleep 10

Verify
docker ps | grep clickhouse

text

### 2. Configuration

Edit `config.py` if needed:
- `DB_CONFIG` - ClickHouse connection settings
- `WINDOW_MINUTES` - Time window for batch mode
- `MIN_LIMIT` - Minimum transactions per user

### 3. Run the System

**Terminal 1 - Start Consumer:**
python streaming_system.py

text

**Terminal 2 - Start Test Producer:**
python test_producer.py

text

---

## 📊 Output Files

### **1. `user_profiles_windowed.csv`**

User behavioral profiles (updated every 50 normal transactions):

| Column | Description |
|--------|-------------|
| account_id | User ID |
| age | User age |
| city, state, country | Demographics |
| account_open_since | First transaction date |
| velocity_transaction_per_hour | Transactions per hour |
| velocity_transaction_per_24h | Transactions per day |
| avg_transaction_amount | Average amount |
| primary_device, secondary_device | Device usage |
| peak_time_range | Most active hour |
| primary_from_state | Most common from state |
| primary_to_state | Most common to state |
| secondary_to_state | Second most common to state |
| highest_payment_done | Largest transaction |
| second_highest_payment_done | Second largest |
| primary_merchant_id | Most frequent merchant |
| secondary_merchant_id | Second most frequent |
| primary_merchant_category | Most common category |
| secondary_merchant_category | Second most common |
| total_transactions | Total count |

### **2. `fraud_transactions.csv`**

Raw fraud transactions with all fields:

transaction_id,account_id,account_type,transaction_time,transaction_amount,mode_of_payment,from_location,to_location,currency,payment_route,merchant_id,merchant_category,dest_account_id,ingestion_timestamp,predicted_label,final_score,used_path,pred_time,time,diff

text

### **3. `fraud_report.csv`**

Deviation analysis for each fraud transaction:

| Column | Description |
|--------|-------------|
| transaction_id | Fraud transaction ID |
| user_id | User account ID |
| attribute_name | Deviating field |
| attribute_type | numerical/categorical |
| current_value | Fraud value |
| historical_avg | User's normal value |
| deviation_type | Z-Score / AVF |
| deviation_score | Numeric score |
| severity | CRITICAL/HIGH/MEDIUM/LOW |

---

## 🔧 System Architecture

Transaction Stream → streaming_system.py
↓
┌─────────┴─────────┐
↓ ↓
predicted_label=0 predicted_label=1
↓ ↓
┌───────┴────────┐ ↓
↓ ↓ ↓
ClickHouse user_profiles fraud_transactions.csv
(incremental) _windowed.csv +
fraud_report.csv

text

### Processing Logic:

1. **Normal Transaction (predicted_label=0)**:
   - Add to ClickHouse (incremental stats)
   - Update in-memory aggregator
   - Every 50 txns → Update `user_profiles_windowed.csv`

2. **Fraud Transaction (predicted_label=1)**:
   - Save to `fraud_transactions.csv`
   - Check if user has profile
   - Generate deviation analysis → `fraud_report.csv`

---

## 🔌 How to Connect Your Stream

### Option 1: File-based (JSONL)

Your system writes to `transaction_stream.jsonl`:

echo '{"account_id":"USR001","transaction_id":"TXN123",...,"predicted_label":0}' >> transaction_stream.jsonl

text

### Option 2: HTTP API

Create `stream_receiver.py`:

from fastapi import FastAPI
import json

app = FastAPI()
STREAM_FILE = 'transaction_stream.jsonl'

@app.post("/api/transaction")
async def receive_transaction(txn: dict):
with open(STREAM_FILE, 'a') as f:
f.write(json.dumps(txn) + '\n')
return {"status": "success"}

text

Start API:
pip install fastapi uvicorn
python stream_receiver.py

text

Send transactions:
curl -X POST http://localhost:8000/api/transaction
-H "Content-Type: application/json"
-d '{"account_id":"USR001","predicted_label":0,...}'

text

### Option 3: Kafka

Replace file reading in `streaming_system.py`:

from kafka import KafkaConsumer

consumer = KafkaConsumer(
'transactions',
bootstrap_servers=['localhost:9092'],
value_deserializer=lambda x: json.loads(x.decode('utf-8'))
)

for message in consumer:
txn = prepare_transaction(message.value)
# ... rest of processing

text

---

## 📖 Transaction Schema (Input)

Your stream must provide these fields:

**Required:**
{
"transaction_id": "TXN_000001",
"account_id": "USR_001",
"transaction_time": "2024-01-01 12:00:00",
"transaction_amount": 500.0,
"mode_of_payment": "UPI",
"from_location": "Mumbai, Maharashtra, India",
"to_location": "Delhi, Delhi, India",
"currency": "INR",
"payment_route": "P2M",
"merchant_id": "MER_123",
"merchant_category": "Electronics",
"predicted_label": 0
}

text

**Optional (for fraud_transactions.csv):**
{
"account_type": "Savings",
"dest_account_id": "DEST_1234",
"ingestion_timestamp": "2024-01-01 12:00:05",
"final_score": 0.95,
"used_path": "ml_model",
"pred_time": "0.023",
"time": "12:00:00",
"diff": "5"
}

text

---

## 🧪 Test Data

`test_producer.py` generates:
- **5 users**
- **200 total transactions** (40 per user)
- **2 fraud transactions per user** (10 total fraud)

---

## 🛠️ Troubleshooting

### Issue: "Connection refused" to ClickHouse

**Solution:**
docker start clickhouse-server
sleep 10

text

### Issue: "Tables created/verified" repeating

**Solution:** Drop and recreate tables:
docker exec -it clickhouse-server clickhouse-client --password=mypassword
-q "DROP TABLE IF EXISTS fraud_detection.transactions;"

docker exec -it clickhouse-server clickhouse-client --password=mypassword
-q "DROP TABLE IF EXISTS fraud_detection.user_profiles;"

text

Then restart `streaming_system.py`.

### Issue: No output files

**Check:**
1. ClickHouse is running
2. `streaming_system.py` is running before producer
3. Transactions have correct `predicted_label` field

---

## 📈 Thresholds

| Metric | Threshold | Type |
|--------|-----------|------|
| Z-Score | ≥ 3.0 | Numerical deviation |
| AVF (Frequency) | < 5% | Categorical deviation |

**Severity (Z-Score):**
- Z ≥ 5.0 → CRITICAL
- Z ≥ 4.0 → HIGH  
- Z ≥ 3.0 → MEDIUM
- Z ≥ 2.1 → LOW

**Severity (AVF):**
- Freq = 0% → CRITICAL (never seen)
- Freq < 1% → HIGH
- Freq < 5% → MEDIUM
- Freq < 10% → LOW

---

## 📧 Support

For issues or questions, contact: [your-email@example.com]

---

## 📄 License

MIT License
