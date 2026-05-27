"""
Fraud Detection Processor - Handles Dynamic/Growing CSV Files
Processes transactions one by one as they arrive in real-time
Path: output/enriched_stream/enriched_transactions.csv
"""

import pandas as pd
import time
import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import your existing fraud detector
from src.userbehaviour.fraud_detector import process_transaction

# Configuration
MODEL_OUTPUT_FILE = 'output/enriched_stream/enriched_transactions.csv'
LAST_PROCESSED_FILE = 'output/deviations/last_processed_row.txt'
POLL_INTERVAL = 1  # Check every 1 second for new data

def get_last_processed_row():
    """Get the last processed row number (0-indexed)"""
    if os.path.exists(LAST_PROCESSED_FILE):
        with open(LAST_PROCESSED_FILE, 'r') as f:
            try:
                return int(f.read().strip())
            except:
                return 0
    return 0

def save_last_processed_row(row_num):
    """Save the last processed row number"""
    os.makedirs(os.path.dirname(LAST_PROCESSED_FILE), exist_ok=True)
    with open(LAST_PROCESSED_FILE, 'w') as f:
        f.write(str(row_num))

def row_to_dict(row):
    """Convert pandas row to transaction dict with ALL fields"""
    return {
        'transaction_id': str(row.get('transaction_id', '')),
        'account_id': str(row.get('account_id', '')),
        'account_type': str(row.get('account_type', '')),
        'transaction_time': str(row.get('transaction_time', '')),
        'transaction_amount': float(row.get('transaction_amount', 0)),
        'mode_of_payment': str(row.get('mode_of_payment', '')),
        'from_location': str(row.get('from_location', '')),
        'to_location': str(row.get('to_location', '')),
        'currency': str(row.get('currency', '')),
        'payment_route': str(row.get('payment_route', '')),
        'merchant_id': str(row.get('merchant_id', '')),
        'merchant_category': str(row.get('merchant_category', '')),
        'dest_account_id': str(row.get('dest_account_id', '')),
        'ingestion_timestamp': str(row.get('ingestion_timestamp', '')),
        'predicted_label': int(row.get('predicted_label', 0)),
        'final_score': float(row.get('final_score', 0)),
        'used_path': str(row.get('used_path', '')),
        'pred_time': str(row.get('pred_time', '')),
        'time': str(row.get('time', '')),
        'diff': str(row.get('diff', ''))
    }

def process_new_transactions():
    """
    Read CSV and process NEW rows that arrived since last check
    Handles dynamic/growing CSV files in real-time
    """
    
    if not os.path.exists(MODEL_OUTPUT_FILE):
        # File doesn't exist yet - wait silently
        return
    
    try:
        # Read the ENTIRE CSV (lightweight - pandas is fast)
        df = pd.read_csv(MODEL_OUTPUT_FILE)
        
        if df.empty:
            return
        
        total_rows = len(df)
        
        # Get last processed row (0-indexed)
        last_processed_idx = get_last_processed_row()
        
        # If all rows are processed, wait for new ones
        if last_processed_idx >= total_rows:
            return
        
        # Get ONLY NEW rows (rows that arrived since last check)
        new_rows = df.iloc[last_processed_idx:total_rows]
        
        if new_rows.empty:
            return
        
        # Process each NEW row one by one
        fraud_count = 0
        normal_count = 0
        
        for position, (idx, row) in enumerate(new_rows.iterrows(), start=1):
            current_row_number = last_processed_idx + position
            
            # Convert row to dict
            txn_dict = row_to_dict(row)
            
            print(f"[{current_row_number}/{total_rows}] {txn_dict['transaction_id']} | User: {txn_dict['account_id']} | Amount: {txn_dict['transaction_amount']} | Label: {txn_dict['predicted_label']}", end='')
            
            # Process transaction
            result = process_transaction(txn_dict)
            
            if result.get('type') == 'fraud':
                fraud_count += 1
                deviations = result.get('deviations_count', 0)
                critical = result.get('critical_count', 0)
                high = result.get('high_count', 0)
                print(f" → 🚨 FRAUD | Deviations: {deviations} (C:{critical} H:{high})")
            elif result.get('type') == 'normal':
                normal_count += 1
                print(f" → ✅ NORMAL")
            else:
                print(f" → ⚠️  {result.get('deviation_analysis', 'unknown')}")
            
            # Save progress after EACH transaction
            save_last_processed_row(current_row_number)
        
        # Summary (only if processed multiple rows in this batch)
        if len(new_rows) > 1:
            print(f"📊 Batch: {len(new_rows)} txns | {fraud_count} fraud | {normal_count} normal")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

def print_statistics():
    """Print current statistics"""
    try:
        import json
        
        # Read stats from files
        fraud_count = 0
        if os.path.exists('output/deviations/fraud_transactions.json'):
            with open('output/deviations/fraud_transactions.json', 'r') as f:
                fraud_count = len(json.load(f))
        
        deviation_count = 0
        if os.path.exists('output/deviations/fraud_report.json'):
            with open('output/deviations/fraud_report.json', 'r') as f:
                deviation_count = len(json.load(f))
        
        csv_rows = 0
        if os.path.exists(MODEL_OUTPUT_FILE):
            df = pd.read_csv(MODEL_OUTPUT_FILE)
            csv_rows = len(df)
        
        processed = get_last_processed_row()
        
        print(f"\n{'='*80}")
        print(f"📊 STATISTICS")
        print(f"{'='*80}")
        print(f"Total in CSV: {csv_rows} | Processed: {processed} | Pending: {csv_rows - processed}")
        print(f"Fraud detected: {fraud_count} | Deviations: {deviation_count}")
        print(f"{'='*80}\n")
        
    except Exception as e:
        pass

def main():
    """Main loop - continuously monitor dynamic CSV file"""
    print(f"\n{'='*80}")
    print("🔍 FRAUD DETECTION PROCESSOR - DYNAMIC CSV MODE")
    print(f"{'='*80}")
    print(f"📂 Monitoring: {MODEL_OUTPUT_FILE}")
    print(f"⏱️  Poll interval: {POLL_INTERVAL}s")
    print(f"📋 Mode: Real-time streaming (handles growing CSV)")
    print(f"💾 Fraud output: output/deviations/fraud_transactions.json")
    print(f"📊 Deviations: output/deviations/fraud_report.json")
    print(f"🗄️  Normal txns: ClickHouse (fraud_detection.transactions)")
    print(f"📈 User profiles: ClickHouse (fraud_detection.user_profiles)")
    print(f"🔄 Progress tracker: {LAST_PROCESSED_FILE}")
    print(f"{'='*80}\n")
    
    # Initial check
    if os.path.exists(MODEL_OUTPUT_FILE):
        df = pd.read_csv(MODEL_OUTPUT_FILE)
        total_rows = len(df)
        last_processed = get_last_processed_row()
        
        print(f"✅ CSV file found with {total_rows} rows")
        print(f"📊 Last processed: {last_processed}")
        
        if last_processed >= total_rows:
            print(f"⏳ All rows processed. Waiting for new transactions...\n")
        else:
            remaining = total_rows - last_processed
            print(f"📊 Pending: {remaining} rows to process\n")
    else:
        print(f"⏳ Waiting for CSV file to be created by ingestion pipeline...\n")
    
    print(f"{'='*80}")
    print("🚀 PROCESSOR STARTED - Press Ctrl+C to stop")
    print(f"{'='*80}\n")
    
    iteration = 0
    last_stats_time = time.time()
    
    try:
        while True:
            iteration += 1
            
            # Process new transactions
            process_new_transactions()
            
            # Print statistics every 30 seconds
            if time.time() - last_stats_time > 30:
                print_statistics()
                last_stats_time = time.time()
            
            # Wait before next check
            time.sleep(POLL_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\n⛔ Processor stopped by user")
        print_statistics()
        
        last_row = get_last_processed_row()
        print(f"✅ Progress saved at row {last_row}")
        print(f"💡 Restart anytime - processing will resume from row {last_row + 1}\n")

if __name__ == "__main__":
    main()
