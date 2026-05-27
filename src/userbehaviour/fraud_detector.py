"""
Fraud Detection Module - Streaming Version
Fetches windowed transactions from ClickHouse for deviation analysis
"""
try:
    from merge_fraud_reports_v2 import merge_fraud_reports_auto
    MERGER_AVAILABLE = True
    print("✅ Fraud report auto-merger enabled")
except ImportError:
    MERGER_AVAILABLE = False
    print("⚠️  Warning: Auto-merge disabled")

import json
import os
from datetime import datetime, timedelta

# Try to import optional dependencies
try:
    from .feedback_generator import analyze_fraud_transaction_dict
    FEEDBACK_AVAILABLE = True
except:
    FEEDBACK_AVAILABLE = False
    print("⚠️  Warning: feedback_generator not available")

# Try to import ClickHouse user profile manager
try:
    from .user_profile_manager_v2_with_fraud_flag import Add
    CLICKHOUSE_AVAILABLE = True
except:
    CLICKHOUSE_AVAILABLE = False
    print("⚠️  Warning: ClickHouse user_profile_manager not available")

# Import ClickHouse client for querying windowed transactions
try:
    from clickhouse_driver import Client
    from .config import DB_CONFIG, WINDOW_DAYS, MIN_LIMIT
    CLICKHOUSE_CLIENT_AVAILABLE = True
except:
    CLICKHOUSE_CLIENT_AVAILABLE = False
    print("⚠️  Warning: ClickHouse client not available")
    WINDOW_DAYS = 7
    MIN_LIMIT = 10

# ═══════════════════════════════════════════════════════════════════
# Configuration
# ═══════════════════════════════════════════════════════════════════

OUTPUT_DIR = 'output/deviations'
FRAUD_TRANSACTIONS_FILE = f'{OUTPUT_DIR}/fraud_transactions.json'
FRAUD_REPORT_FILE = f'{OUTPUT_DIR}/fraud_report.json'

# Create output directory
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Initialize empty JSON files
for file_path in [FRAUD_TRANSACTIONS_FILE, FRAUD_REPORT_FILE]:
    if not os.path.exists(file_path):
        with open(file_path, 'w') as f:
            json.dump([], f)

print(f"{'='*80}")
print("FRAUD DETECTION MODULE - WINDOWED ANALYSIS")
print(f"{'='*80}")
print(f"Output directory: {OUTPUT_DIR}")
print(f"Window size: {WINDOW_DAYS} days")
print(f"Min transactions: {MIN_LIMIT}")
print(f"Fraud transactions: {FRAUD_TRANSACTIONS_FILE}")
print(f"Fraud report: {FRAUD_REPORT_FILE}")
print(f"Feedback generator: {'Available' if FEEDBACK_AVAILABLE else 'Not Available'}")
print(f"ClickHouse integration: {'Available' if CLICKHOUSE_AVAILABLE else 'Not Available'}")
print(f"{'='*80}\n")

# Initialize ClickHouse client
if CLICKHOUSE_CLIENT_AVAILABLE:
    try:
        clickhouse_client = Client(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
    except:
        clickhouse_client = None
        print("⚠️  Could not connect to ClickHouse")
else:
    clickhouse_client = None

# ═══════════════════════════════════════════════════════════════════
# Main Processing Function
# ═══════════════════════════════════════════════════════════════════

def process_transaction(txn):
    """
    Process transaction in streaming mode with windowed analysis
    
    Args:
        txn: Dict with transaction data
        
    Returns:
        dict: Processing status
    """
    try:
        # Parse transaction
        txn = _prepare_transaction(txn)
        
        txn_id = txn.get('transaction_id', 'Unknown')
        user_id = txn.get('account_id', 'Unknown')
        predicted_label = int(txn.get('predicted_label', 0))
        amount = float(txn.get('transaction_amount', 0))
        
        if predicted_label == 0:
            # ═══════════════════════════════════════════════════════
            # NORMAL TRANSACTION - Save to ClickHouse
            # ═══════════════════════════════════════════════════════
            
            if CLICKHOUSE_AVAILABLE:
                try:
                    Add(txn)
                    # print(f"✅ Normal transaction saved to ClickHouse: {txn_id} | User: {user_id}")
                except Exception as e:
                    print(f"⚠️  Error saving to ClickHouse: {e}")
            
            return {
                'status': 'success',
                'type': 'normal',
                'transaction_id': txn_id,
                'user_id': user_id,
                'amount': amount
            }
        
        else:
            # ═══════════════════════════════════════════════════════
            # FRAUD TRANSACTION - Analyze with windowed data
            # ═══════════════════════════════════════════════════════
            
            # 1. Save fraud transaction
            fraud_record = _format_fraud_transaction(txn)
            _append_to_json(FRAUD_TRANSACTIONS_FILE, fraud_record)
            print(f"✅ Fraud transaction saved: {txn_id} | User: {user_id} | Amount: {amount}")
            
            # 2. Check if feedback generator is available
            if not FEEDBACK_AVAILABLE:
                print(f"⚠️  Skipping deviation analysis (feedback generator not available)")
                return {
                    'status': 'success',
                    'type': 'fraud',
                    'transaction_id': txn_id,
                    'user_id': user_id,
                    'amount': amount,
                    'deviation_analysis': 'skipped',
                    'reason': 'Feedback generator not available'
                }
            
            try:
                # 3. Fetch windowed transactions from ClickHouse
                print(f"🔍 Fetching windowed transactions for user {user_id}...")
                windowed_txns = _get_windowed_transactions_from_clickhouse(user_id, txn.get('transaction_time'))
                
                if not windowed_txns or len(windowed_txns) < MIN_LIMIT:
                    print(f"⚠️  Insufficient data: {len(windowed_txns) if windowed_txns else 0} transactions (need {MIN_LIMIT})")
                    return {
                        'status': 'success',
                        'type': 'fraud',
                        'transaction_id': txn_id,
                        'user_id': user_id,
                        'amount': amount,
                        'deviation_analysis': 'insufficient_data',
                        'transactions_found': len(windowed_txns) if windowed_txns else 0,
                        'required': MIN_LIMIT
                    }
                
                print(f"✅ Found {len(windowed_txns)} transactions in {WINDOW_DAYS}-day window")
                
                # 4. Analyze deviations using windowed transactions
                deviations = analyze_fraud_transaction_dict(
                    txn,
                    windowed_transactions=windowed_txns
                )
                
                if not deviations or len(deviations) == 0:
                    print(f"⚠️  No deviations found")
                    return {
                        'status': 'success',
                        'type': 'fraud',
                        'transaction_id': txn_id,
                        'user_id': user_id,
                        'amount': amount,
                        'deviation_analysis': 'no_deviations',
                        'deviations_count': 0
                    }
                
                # 5. Save deviations to fraud_report.json
                # Save each deviation
                for deviation in deviations:
                    self.append_to_json(FRAUD_REPORT_FILE, deviation)

                print(f"📊 Deviations saved: {len(deviations)}")

                # ========== ADD THIS BLOCK ==========
                # Auto-trigger merger after saving fraud report
                if MERGER_AVAILABLE:
                    try:
                        merge_success = merge_fraud_reports_auto(base_path="output/deviations")
                        if merge_success:
                            print(f"✅ Auto-merged fraud report after transaction {txn_id}")
                        else:
                            print(f"⚠️  Auto-merge failed for transaction {txn_id}")
                    except Exception as merge_error:
                        print(f"⚠️  Auto-merge error: {merge_error}")
                # ====================================

                return {
                    "status": "success",
                    "type": "fraud",
                    "transaction_id": txn_id,
                    "user_id": user_id,
                    "amount": amount,
                    "deviation_analysis": "completed",
                    "deviations_count": len(deviations),
                    "critical_count": sum(1 for d in deviations if d.get("severity") == "CRITICAL"),
                    "high_count": sum(1 for d in deviations if d.get("severity") == "HIGH"),
                    "merged_report": "auto_generated" if MERGER_AVAILABLE else "skipped"  # ADD THIS LINE
                }

                
            except Exception as e:
                print(f"❌ Error analyzing fraud {txn_id}: {e}")
                import traceback
                traceback.print_exc()
                
                return {
                    'status': 'error',
                    'type': 'fraud',
                    'transaction_id': txn_id,
                    'user_id': user_id,
                    'error': str(e)
                }
    
    except Exception as e:
        print(f"❌ Error processing transaction: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            'status': 'error',
            'transaction_id': txn.get('transaction_id', 'Unknown'),
            'error': str(e)
        }

# ═══════════════════════════════════════════════════════════════════
# Helper Functions
# ═══════════════════════════════════════════════════════════════════

def _get_windowed_transactions_from_clickhouse(user_id, fraud_transaction_time):
    """
    Fetch user's transactions from ClickHouse within the window
    
    Args:
        user_id: User account ID
        fraud_transaction_time: Timestamp of fraud transaction
        
    Returns:
        list: List of transaction dicts
    """
    if not clickhouse_client:
        print("⚠️  ClickHouse client not available")
        return []
    
    try:
        # Calculate window start time
        if isinstance(fraud_transaction_time, str):
            fraud_time = _parse_time(fraud_transaction_time)
        else:
            fraud_time = fraud_transaction_time
        
        window_start = fraud_time - timedelta(days=WINDOW_DAYS)
        
        # Query transactions from ClickHouse
        query = f"""
            SELECT 
                account_id,
                transaction_id,
                transaction_time,
                transaction_amount,
                mode_of_payment,
                from_location,
                to_location,
                currency,
                payment_route,
                merchant_id,
                merchant_category
            FROM {DB_CONFIG['database']}.transactions
            WHERE account_id = %(user_id)s
              AND transaction_time >= %(window_start)s
              AND transaction_time < %(fraud_time)s
              AND predicted_label = 0
            ORDER BY transaction_time DESC
        """
        
        rows = clickhouse_client.execute(query, {
            'user_id': user_id,
            'window_start': window_start,
            'fraud_time': fraud_time
        })
        
        # Convert to list of dicts
        transactions = []
        for row in rows:
            transactions.append({
                'account_id': row[0],
                'transaction_id': row[1],
                'transaction_time': row[2],
                'transaction_amount': float(row[3]),
                'mode_of_payment': row[4],
                'from_location': row[5],
                'to_location': row[6],
                'currency': row[7],
                'payment_route': row[8],
                'merchant_id': row[9],
                'merchant_category': row[10]
            })
        
        return transactions
        
    except Exception as e:
        print(f"❌ Error fetching windowed transactions: {e}")
        import traceback
        traceback.print_exc()
        return []

def _prepare_transaction(txn):
    """Convert transaction fields to correct types"""
    if 'transaction_time' in txn:
        if isinstance(txn['transaction_time'], str):
            txn['transaction_time'] = _parse_time(txn['transaction_time'])
    
    if 'transaction_amount' in txn:
        txn['transaction_amount'] = float(txn['transaction_amount'])
    
    if 'predicted_label' in txn:
        txn['predicted_label'] = int(txn['predicted_label'])
    
    if 'final_score' in txn:
        txn['final_score'] = float(txn['final_score'])
    
    return txn

def _parse_time(time_str):
    """Parse time string to datetime"""
    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%d %H:%M:%S.%f',
    ]
    for fmt in formats:
        try:
            return datetime.strptime(str(time_str), fmt)
        except:
            continue
    return datetime.now()

def _format_fraud_transaction(txn):
    """Format fraud transaction as dict for JSON"""
    return {
        'transaction_id': txn.get('transaction_id', ''),
        'account_id': txn.get('account_id', ''),
        'account_type': txn.get('account_type', ''),
        'transaction_time': str(txn.get('transaction_time', '')),
        'transaction_amount': float(txn.get('transaction_amount', 0.0)),
        'mode_of_payment': txn.get('mode_of_payment', ''),
        'from_location': txn.get('from_location', ''),
        'to_location': txn.get('to_location', ''),
        'currency': txn.get('currency', ''),
        'payment_route': txn.get('payment_route', ''),
        'merchant_id': txn.get('merchant_id', ''),
        'merchant_category': txn.get('merchant_category', ''),
        'dest_account_id': txn.get('dest_account_id', ''),
        'ingestion_timestamp': txn.get('ingestion_timestamp', ''),
        'predicted_label': int(txn.get('predicted_label', 1)),
        'final_score': float(txn.get('final_score', 0.0)),
        'used_path': txn.get('used_path', ''),
        'pred_time': txn.get('pred_time', ''),
        'time': txn.get('time', ''),
        'diff': txn.get('diff', '')
    }

def _append_to_json(file_path, record):
    """Append a record to JSON file"""
    try:
        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
            with open(file_path, 'r') as f:
                try:
                    data = json.load(f)
                except:
                    data = []
        else:
            data = []
        
        data.append(record)
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
            
    except Exception as e:
        print(f"❌ Error appending to {file_path}: {e}")

def get_statistics():
    """Get fraud detection statistics"""
    try:
        fraud_count = 0
        if os.path.exists(FRAUD_TRANSACTIONS_FILE):
            with open(FRAUD_TRANSACTIONS_FILE, 'r') as f:
                fraud_data = json.load(f)
                fraud_count = len(fraud_data)
        
        deviation_count = 0
        if os.path.exists(FRAUD_REPORT_FILE):
            with open(FRAUD_REPORT_FILE, 'r') as f:
                deviation_data = json.load(f)
                deviation_count = len(deviation_data)
        
        return {
            'fraud_transactions': fraud_count,
            'total_deviations': deviation_count,
            'output_directory': OUTPUT_DIR
        }
    except Exception as e:
        return {'error': str(e)}

if __name__ == "__main__":
    print("Fraud Detector Module - Windowed Analysis Version")
