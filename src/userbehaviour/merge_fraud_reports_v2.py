import json
import os
from collections import defaultdict

def merge_fraud_reports_auto(base_path="output/deviations"):
    """
    Merge fraud transactions with their deviations automatically.
    
    Args:
        base_path (str): The base directory containing the json files
        
    Returns:
        bool: True if successful, False otherwise
    """
    transactions_file = os.path.join(base_path, 'fraud_transactions.json')
    report_file = os.path.join(base_path, 'fraud_report.json')
    output_file = os.path.join(base_path, 'merged_fraud_report.json')
    
    if not os.path.exists(transactions_file) or not os.path.exists(report_file):
        print(f"⚠️  Missing files for merge in {base_path}")
        return False
        
    try:
        with open(transactions_file, 'r') as f:
            fraud_transactions = json.load(f)
            
        with open(report_file, 'r') as f:
            fraud_report = json.load(f)
            
        deviations_by_txn = defaultdict(list)
        for deviation in fraud_report:
            txn_id = deviation.get('transaction_id')
            if not txn_id:
                continue
                
            dev_obj = deviation.copy()
            if 'transaction_id' in dev_obj:
                del dev_obj['transaction_id']
                
            deviations_by_txn[txn_id].append(dev_obj)
            
        merged_reports = []
        for fraud_txn in fraud_transactions:
            txn_id = fraud_txn.get('transaction_id')
            if not txn_id:
                continue
                
            merged = fraud_txn.copy()
            merged['deviation'] = deviations_by_txn.get(txn_id, [])
            merged_reports.append(merged)
            
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(merged_reports, f, indent=2)
            
        print(f"✅ Auto-merged report saved to: {output_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error during auto-merge: {e}")
        return False
