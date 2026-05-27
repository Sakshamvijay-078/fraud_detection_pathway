"""
Test Fraud Detection System
Creates test CSV file and verifies the complete flow
"""

import pandas as pd
import os
import time
import json
from datetime import datetime, timedelta
import random

# Configuration - FIXED PATHS
TEST_OUTPUT_DIR = 'output/enriched_stream'
TEST_CSV_FILE = f'{TEST_OUTPUT_DIR}/enriched_transactions.csv'
FRAUD_TRANSACTIONS_FILE = 'output/deviations/fraud_transactions.json'  # ✅ FIXED
FRAUD_REPORT_FILE = 'output/deviations/fraud_report.json'              # ✅ FIXED
USER_PROFILES_FILE = 'user_profiles.json'  # This is still in root

def create_test_transactions():
    """
    Generate test transaction data with mix of normal and fraud
    Returns: DataFrame with test transactions
    """
    print(f"{'='*80}")
    print("GENERATING TEST DATA")
    print(f"{'='*80}\n")
    
    transactions = []
    base_time = datetime.now()
    
    # User ACC001 - Normal behavior (20 transactions)
    print("Creating normal transactions for user ACC001...")
    for i in range(20):
        txn = {
            'transaction_id': f'TXN_NORMAL_{i:03d}',
            'account_id': 'ACC001',
            'account_type': 'SAVINGS',
            'transaction_time': (base_time - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S'),
            'transaction_amount': random.uniform(100, 500),  # Normal range
            'mode_of_payment': random.choice(['UPI', 'CARD']),
            'from_location': 'Mumbai, Maharashtra',
            'to_location': random.choice(['Delhi, Delhi', 'Pune, Maharashtra']),
            'currency': 'INR',
            'payment_route': 'P2P',
            'merchant_id': 'N/A',
            'merchant_category': 'N/A',
            'dest_account_id': f'DEST{random.randint(1, 5)}',
            'ingestion_timestamp': (base_time - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S.%f'),
            'predicted_label': 0,  # Normal
            'final_score': round(random.uniform(0.1, 0.3), 2),
            'used_path': 'xgboost',
            'pred_time': (base_time - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S.%f'),
            'time': (base_time - timedelta(hours=i)).strftime('%H:%M:%S'),
            'diff': '0.0'
        }
        transactions.append(txn)
    
    # User ACC002 - Normal behavior (15 transactions)
    print("Creating normal transactions for user ACC002...")
    for i in range(15):
        txn = {
            'transaction_id': f'TXN_NORMAL2_{i:03d}',
            'account_id': 'ACC002',
            'account_type': 'CURRENT',
            'transaction_time': (base_time - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S'),
            'transaction_amount': random.uniform(200, 800),
            'mode_of_payment': 'CARD',
            'from_location': 'Bangalore, Karnataka',
            'to_location': 'Chennai, Tamil Nadu',
            'currency': 'INR',
            'payment_route': 'P2M',
            'merchant_id': f'MERCH{random.randint(1, 3)}',
            'merchant_category': 'GROCERY',
            'dest_account_id': 'N/A',
            'ingestion_timestamp': (base_time - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S.%f'),
            'predicted_label': 0,  # Normal
            'final_score': round(random.uniform(0.1, 0.25), 2),
            'used_path': 'xgboost',
            'pred_time': (base_time - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S.%f'),
            'time': (base_time - timedelta(hours=i)).strftime('%H:%M:%S'),
            'diff': '0.0'
        }
        transactions.append(txn)
    
    # FRAUD TRANSACTIONS for ACC001 (5 fraud cases)
    print("Creating FRAUD transactions for user ACC001...")
    fraud_scenarios = [
        {
            'reason': 'Unusually high amount',
            'amount': 15000.0,  # Way above normal 100-500
            'location': 'Mumbai, Maharashtra',
            'dest': 'Unknown, Foreign'
        },
        {
            'reason': 'Never-seen location',
            'amount': 600.0,
            'location': 'Kolkata, West Bengal',  # New location
            'dest': 'Delhi, Delhi'
        },
        {
            'reason': 'Rare merchant category',
            'amount': 800.0,
            'location': 'Mumbai, Maharashtra',
            'dest': 'Jaipur, Rajasthan'
        },
        {
            'reason': 'Multiple deviations',
            'amount': 12000.0,
            'location': 'Goa, Goa',  # New
            'dest': 'Kerala, Kerala'  # New
        },
        {
            'reason': 'Unusual payment mode',
            'amount': 700.0,
            'location': 'Mumbai, Maharashtra',
            'dest': 'Delhi, Delhi'
        }
    ]
    
    for i, scenario in enumerate(fraud_scenarios):
        txn = {
            'transaction_id': f'TXN_FRAUD_{i:03d}',
            'account_id': 'ACC001',
            'account_type': 'SAVINGS',
            'transaction_time': (base_time + timedelta(minutes=i*10)).strftime('%Y-%m-%d %H:%M:%S'),
            'transaction_amount': scenario['amount'],
            'mode_of_payment': 'NETBANKING' if i == 4 else 'UPI',
            'from_location': scenario['location'],
            'to_location': scenario['dest'],
            'currency': 'INR',
            'payment_route': 'P2P',
            'merchant_id': 'N/A',
            'merchant_category': 'GAMBLING' if i == 2 else 'N/A',
            'dest_account_id': f'SUSPICIOUS_{i}',
            'ingestion_timestamp': (base_time + timedelta(minutes=i*10)).strftime('%Y-%m-%d %H:%M:%S.%f'),
            'predicted_label': 1,  # FRAUD
            'final_score': round(random.uniform(0.75, 0.95), 2),
            'used_path': 'xgboost',
            'pred_time': (base_time + timedelta(minutes=i*10)).strftime('%Y-%m-%d %H:%M:%S.%f'),
            'time': (base_time + timedelta(minutes=i*10)).strftime('%H:%M:%S'),
            'diff': '0.0'
        }
        transactions.append(txn)
    
    df = pd.DataFrame(transactions)
    print(f"\n✅ Generated {len(df)} test transactions:")
    print(f"   - Normal: {len(df[df['predicted_label']==0])}")
    print(f"   - Fraud: {len(df[df['predicted_label']==1])}")
    print(f"   - Users: {df['account_id'].nunique()}\n")
    
    return df

def save_test_csv(df):
    """Save test transactions to CSV"""
    os.makedirs(TEST_OUTPUT_DIR, exist_ok=True)
    df.to_csv(TEST_CSV_FILE, index=False)
    print(f"✅ Saved test data to: {TEST_CSV_FILE}\n")

def check_outputs():
    """Check if output files are generated"""
    print(f"{'='*80}")
    print("CHECKING OUTPUT FILES")
    print(f"{'='*80}\n")
    
    results = {
        'fraud_transactions': False,
        'fraud_report': False,
        'fraud_count': 0,
        'deviation_count': 0
    }
    
    # Check fraud_transactions.json
    if os.path.exists(FRAUD_TRANSACTIONS_FILE):
        with open(FRAUD_TRANSACTIONS_FILE, 'r') as f:
            fraud_data = json.load(f)
            results['fraud_count'] = len(fraud_data)
            results['fraud_transactions'] = True
            print(f"✅ {FRAUD_TRANSACTIONS_FILE}: {len(fraud_data)} fraud transactions")
            if fraud_data:
                print(f"   Sample: {fraud_data[0]['transaction_id']} - User: {fraud_data[0]['account_id']} - Amount: {fraud_data[0]['transaction_amount']}")
    else:
        print(f"❌ {FRAUD_TRANSACTIONS_FILE}: NOT FOUND")
    
    # Check fraud_report.json
    if os.path.exists(FRAUD_REPORT_FILE):
        with open(FRAUD_REPORT_FILE, 'r') as f:
            report_data = json.load(f)
            results['deviation_count'] = len(report_data)
            results['fraud_report'] = True
            print(f"\n✅ {FRAUD_REPORT_FILE}: {len(report_data)} deviations")
            if report_data:
                critical = sum(1 for d in report_data if d.get('severity') == 'CRITICAL')
                high = sum(1 for d in report_data if d.get('severity') == 'HIGH')
                medium = sum(1 for d in report_data if d.get('severity') == 'MEDIUM')
                print(f"   Severity: {critical} CRITICAL | {high} HIGH | {medium} MEDIUM")
    else:
        print(f"\n❌ {FRAUD_REPORT_FILE}: NOT FOUND")
    
    print(f"\n{'='*80}")
    print("TEST SUMMARY")
    print(f"{'='*80}")
    print(f"Fraud Transactions File: {'✅ PASS' if results['fraud_transactions'] else '❌ FAIL'}")
    print(f"Fraud Report File: {'✅ PASS' if results['fraud_report'] else '❌ FAIL'}")
    print(f"\nFraud detected: {results['fraud_count']}")
    print(f"Deviations found: {results['deviation_count']}")
    
    all_pass = results['fraud_transactions'] and results['fraud_report']
    print(f"\n{'='*80}")
    if all_pass:
        print("🎉 ALL TESTS PASSED! System is working correctly.")
    else:
        print("⚠️  SOME TESTS FAILED. Check the fraud processor logs.")
    print(f"{'='*80}\n")
    
    return results

def main():
    """Main test flow"""
    print(f"\n{'='*80}")
    print("FRAUD DETECTION SYSTEM - TEST SUITE")
    print(f"{'='*80}\n")
    
    # Check if fraud processor is running
    print(f"{'='*80}")
    print("PRE-CHECK")
    print(f"{'='*80}")
    
    # Check progress tracker
    progress_file = 'output/deviations/last_processed_row.txt'
    if os.path.exists(progress_file):
        with open(progress_file, 'r') as f:
            last_processed = int(f.read().strip())
        print(f"⚠️  Progress tracker exists: {last_processed} rows processed")
        print(f"   Deleting to start fresh test...\n")
        os.remove(progress_file)
    else:
        print(f"✅ No progress tracker found - fresh start\n")
    
    # Step 1: Generate test data
    df = create_test_transactions()
    
    # Step 2: Save to CSV
    save_test_csv(df)
    
    # Step 3: Wait for processing
    print(f"{'='*80}")
    print("WAITING FOR FRAUD PROCESSOR")
    print(f"{'='*80}")
    print("⚠️  Make sure fraud_processor.py is running in another terminal!")
    print("Waiting 15 seconds for processing...\n")
    
    for i in range(15, 0, -1):
        print(f"⏳ {i} seconds remaining...", end='\r')
        time.sleep(1)
    print("\n")
    
    # Step 4: Check outputs
    results = check_outputs()
    
    # Step 5: Detailed fraud analysis
    if results['fraud_transactions']:
        print(f"\n{'='*80}")
        print("DETAILED FRAUD ANALYSIS")
        print(f"{'='*80}\n")
        
        with open(FRAUD_TRANSACTIONS_FILE, 'r') as f:
            fraud_data = json.load(f)
        
        for fraud in fraud_data[:5]:  # Show first 5
            print(f"Transaction: {fraud['transaction_id']}")
            print(f"  User: {fraud['account_id']}")
            print(f"  Amount: {fraud['transaction_amount']}")
            print(f"  Location: {fraud['from_location']} → {fraud['to_location']}")
            print(f"  Score: {fraud['final_score']}")
            print()

if __name__ == "__main__":
    main()
