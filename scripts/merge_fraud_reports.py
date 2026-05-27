"""
Merge Fraud Reports
Combines fraud_transactions.json and fraud_report.json into a single nested structure
"""

import json
import os
from collections import defaultdict

# File paths
FRAUD_TRANSACTIONS_FILE = 'output/deviations/fraud_transactions.json'
FRAUD_REPORT_FILE = 'output/deviations/fraud_report.json'
MERGED_OUTPUT_FILE = 'output/deviations/merged_fraud_report.json'

def merge_fraud_reports():
    """
    Merge fraud transactions with their deviations
    
    Returns:
        list: Merged fraud reports with nested deviations
    """
    
    # Read fraud transactions
    if not os.path.exists(FRAUD_TRANSACTIONS_FILE):
        print(f"❌ File not found: {FRAUD_TRANSACTIONS_FILE}")
        return []
    
    with open(FRAUD_TRANSACTIONS_FILE, 'r') as f:
        fraud_transactions = json.load(f)
    
    # Read fraud report (deviations)
    if not os.path.exists(FRAUD_REPORT_FILE):
        print(f"❌ File not found: {FRAUD_REPORT_FILE}")
        return []
    
    with open(FRAUD_REPORT_FILE, 'r') as f:
        fraud_report = json.load(f)
    
    # Group deviations by transaction_id
    deviations_by_txn = defaultdict(list)
    for deviation in fraud_report:
        txn_id = deviation['transaction_id']
        
        # Create deviation object (remove transaction_id as it's redundant)
        deviation_obj = {
            'user_id': deviation['user_id'],
            'attribute_name': deviation['attribute_name'],
            'attribute_type': deviation['attribute_type'],
            'current_value': deviation['current_value'],
            'historical_avg': deviation['historical_avg'],
            'historical_std': deviation['historical_std'],
            'deviation_type': deviation['deviation_type'],
            'deviation_score': deviation['deviation_score'],
            'deviation_amount': deviation['deviation_amount'],
            'deviation_percent': deviation['deviation_percent'],
            'threshold': deviation['threshold'],
            'threshold_exceeded': deviation['threshold_exceeded'],
            'severity': deviation['severity']
        }
        
        deviations_by_txn[txn_id].append(deviation_obj)
    
    # Merge transactions with their deviations
    merged_reports = []
    
    for fraud_txn in fraud_transactions:
        txn_id = fraud_txn['transaction_id']
        
        # Create merged object
        merged = {
            'transaction_id': fraud_txn['transaction_id'],
            'account_id': fraud_txn['account_id'],
            'transaction_time': fraud_txn['transaction_time'],
            'transaction_amount': fraud_txn['transaction_amount'],
            'mode_of_payment': fraud_txn['mode_of_payment'],
            'from_location': fraud_txn['from_location'],
            'to_location': fraud_txn['to_location'],
            'currency': fraud_txn['currency'],
            'payment_route': fraud_txn['payment_route'],
            'merchant_id': fraud_txn['merchant_id'],
            'merchant_category': fraud_txn['merchant_category'],
            'predicted_label': fraud_txn['predicted_label'],
            'final_score': fraud_txn['final_score'],
            'deviation': deviations_by_txn.get(txn_id, [])
        }
        
        merged_reports.append(merged)
    
    return merged_reports

def save_merged_report(merged_data, output_file=MERGED_OUTPUT_FILE):
    """Save merged report to JSON file"""
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(merged_data, f, indent=2)
    
    print(f"✅ Merged report saved to: {output_file}")
    return output_file

def print_summary(merged_data):
    """Print summary statistics"""
    print(f"\n{'='*80}")
    print("MERGED FRAUD REPORT SUMMARY")
    print(f"{'='*80}")
    print(f"Total fraud transactions: {len(merged_data)}")
    
    total_deviations = sum(len(txn['deviation']) for txn in merged_data)
    print(f"Total deviations: {total_deviations}")
    
    if merged_data:
        avg_deviations = total_deviations / len(merged_data)
        print(f"Average deviations per fraud: {avg_deviations:.1f}")
    
    # Count by severity
    severity_counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'NORMAL': 0}
    
    for txn in merged_data:
        for dev in txn['deviation']:
            sev = dev.get('severity', 'UNKNOWN')
            if sev in severity_counts:
                severity_counts[sev] += 1
    
    print(f"\nDeviations by severity:")
    for sev, count in severity_counts.items():
        if count > 0:
            print(f"   {sev}: {count}")
    
    # Show sample transaction
    if merged_data:
        print(f"\n{'='*80}")
        print("SAMPLE FRAUD TRANSACTION")
        print(f"{'='*80}")
        
        sample = merged_data[0]
        print(f"Transaction ID: {sample['transaction_id']}")
        print(f"Account ID: {sample['account_id']}")
        print(f"Amount: {sample['transaction_amount']}")
        print(f"Score: {sample['final_score']}")
        print(f"Deviations: {len(sample['deviation'])}")
        
        # Show critical deviations
        critical = [d for d in sample['deviation'] if d['severity'] in ['CRITICAL', 'HIGH']]
        if critical:
            print(f"\nCritical/High deviations:")
            for dev in critical[:3]:  # Show first 3
                print(f"   - {dev['attribute_name']}: {dev['severity']} (score: {dev['deviation_score']})")
    
    print(f"{'='*80}\n")

def main():
    """Main function"""
    print(f"\n{'='*80}")
    print("FRAUD REPORT MERGER")
    print(f"{'='*80}\n")
    
    print(f"Reading files:")
    print(f"   1. {FRAUD_TRANSACTIONS_FILE}")
    print(f"   2. {FRAUD_REPORT_FILE}\n")
    
    # Merge reports
    merged_data = merge_fraud_reports()
    
    if not merged_data:
        print("❌ No data to merge")
        return
    
    # Save merged report
    output_file = save_merged_report(merged_data)
    
    # Print summary
    print_summary(merged_data)
    
    print(f"✅ Merge complete!")
    print(f"   Output: {output_file}")
    print(f"   File size: {os.path.getsize(output_file)} bytes\n")

if __name__ == "__main__":
    main()
