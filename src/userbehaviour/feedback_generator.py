"""
Feedback Generator - Process 2
Analyzes fraud transactions by comparing with user profiles
NOW SUPPORTS: Windowed profile data passed from fraud_detector
"""

import pandas as pd
import numpy as np
from clickhouse_driver import Client
from .config import DB_CONFIG
from datetime import datetime, timedelta


class FeedbackGenerator:
    """
    Generates feedback for fraud transactions
    Compares fraud transaction with user's normal profile
    """
    
    def __init__(self):
        self.client = Client(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        
        # Attributes to analyze
        self.numerical_attrs = ['transaction_amount']
        self.categorical_attrs = [
            'merchant_category', 'from_location', 'to_location',
            'currency', 'mode_of_payment', 'merchant_id', 'payment_route'
        ]
        
        # Thresholds
        self.z_score_threshold = 3.0
        self.avf_threshold = 0.05  # 5%
    
    def get_user_history_from_clickhouse(self, user_id, current_transaction_time=None):
        """
        Get user profile from ClickHouse (ALL-TIME data)
        For backward compatibility
        """
        profile = self.client.execute(f"""
            SELECT 
                user_id, total_transactions,
                amount_mean, amount_std, amount_min, amount_max,
                merchant_categories, locations_from, locations_to,
                currencies, payment_modes, merchants, payment_routes
            FROM {DB_CONFIG['database']}.user_profiles
            WHERE user_id = %(user_id)s
            ORDER BY last_updated DESC
            LIMIT 1
        """, {'user_id': user_id})
        
        if not profile:
            return None
        
        row = profile[0]
        
        import json
        
        return {
            'user_id': row[0],
            'total_transactions': row[1],
            'amount_mean': row[2],
            'amount_std': row[3],
            'amount_min': row[4],
            'amount_max': row[5],
            'merchant_categories': json.loads(row[6]) if row[6] else {},
            'locations_from': json.loads(row[7]) if row[7] else {},
            'locations_to': json.loads(row[8]) if row[8] else {},
            'currencies': json.loads(row[9]) if row[9] else {},
            'payment_modes': json.loads(row[10]) if row[10] else {},
            'merchants': json.loads(row[11]) if row[11] else {},
            'payment_routes': json.loads(row[12]) if row[12] else {}
        }
    
    def build_profile_from_transactions(self, user_id, transactions):
        """
        NEW: Build profile from windowed transactions (in-memory)
        
        Args:
            user_id: User account ID
            transactions: List of transaction dicts (windowed data)
            
        Returns:
            dict: Profile with stats
        """
        if not transactions or len(transactions) == 0:
            return None
        
        # Calculate numerical stats
        amounts = [float(t['transaction_amount']) for t in transactions]
        amount_mean = np.mean(amounts)
        amount_std = np.std(amounts) if len(amounts) > 1 else 0.0
        amount_min = np.min(amounts)
        amount_max = np.max(amounts)
        
        # Calculate categorical frequencies
        from collections import Counter
        
        merchant_categories = Counter([str(t['merchant_category']) for t in transactions])
        locations_from = Counter([str(t['from_location']) for t in transactions])
        locations_to = Counter([str(t['to_location']) for t in transactions])
        currencies = Counter([str(t['currency']) for t in transactions])
        payment_modes = Counter([str(t['mode_of_payment']) for t in transactions])
        merchants = Counter([str(t['merchant_id']) for t in transactions])
        payment_routes = Counter([str(t['payment_route']) for t in transactions])
        
        return {
            'user_id': user_id,
            'total_transactions': len(transactions),
            'amount_mean': amount_mean,
            'amount_std': amount_std,
            'amount_min': amount_min,
            'amount_max': amount_max,
            'merchant_categories': dict(merchant_categories),
            'locations_from': dict(locations_from),
            'locations_to': dict(locations_to),
            'currencies': dict(currencies),
            'payment_modes': dict(payment_modes),
            'merchants': dict(merchants),
            'payment_routes': dict(payment_routes)
        }
    
    def determine_severity(self, attr_type, value, threshold):
        """Determine severity level based on deviation"""
        if attr_type == 'numerical':
            abs_z = abs(value)
            if abs_z >= 5.0:
                return 'CRITICAL'
            elif abs_z >= 4.0:
                return 'HIGH'
            elif abs_z >= 3.0:
                return 'MEDIUM'
            elif abs_z >= 2.1:
                return 'LOW'
            else:
                return 'NORMAL'
        else:  # categorical
            if value == 0:
                return 'CRITICAL'
            elif value < 0.01:
                return 'HIGH'
            elif value < 0.05:
                return 'MEDIUM'
            elif value < 0.10:
                return 'LOW'
            else:
                return 'NORMAL'
    
    def generate_feedback(self, fraud_transaction, output_csv='fraud_feedback.csv', append_mode=True):
        """
        Main function: Generate feedback for a fraud transaction
        Uses ClickHouse profile (ALL-TIME data)
        For backward compatibility
        """
        user_id = fraud_transaction['account_id']
        transaction_id = fraud_transaction['transaction_id']
        transaction_time = fraud_transaction.get('transaction_time', datetime.now())
        
        if isinstance(transaction_time, str):
            transaction_time = datetime.strptime(transaction_time, '%Y-%m-%d %H:%M:%S')
        
        print(f"Analyzing fraud transaction: {transaction_id} for user: {user_id}")
        
        profile = self.get_user_history_from_clickhouse(user_id, transaction_time)
        
        if not profile:
            print(f"⚠️  No profile data for user {user_id}")
            return None
        
        print(f"✓ Found profile with {profile['total_transactions']} transactions")
        
        deviations = self._analyze_deviations(fraud_transaction, profile)
        
        # Write to CSV
        if deviations:
            df = pd.DataFrame(deviations)
            
            import os
            file_exists = os.path.exists(output_csv)
            
            if append_mode and file_exists:
                df.to_csv(output_csv, mode='a', header=False, index=False)
                print(f"✅ Appended to {output_csv}")
            else:
                df.to_csv(output_csv, index=False)
                print(f"✅ Created {output_csv}")
            
            self._print_summary(deviations)
            return output_csv
        else:
            print("⚠️  No deviations found")
            return None
    
    def generate_feedback_dict(self, fraud_transaction, windowed_transactions=None):
        """
        NEW: Generate feedback and return as list of dicts
        
        Args:
            fraud_transaction: Dict with fraud transaction data
            windowed_transactions: List of windowed normal transactions (optional)
                                  If provided, uses windowed data instead of ClickHouse
        
        Returns:
            list: List of deviation dicts
        """
        user_id = fraud_transaction['account_id']
        transaction_id = fraud_transaction['transaction_id']
        
        # Build profile from windowed transactions OR ClickHouse
        if windowed_transactions is not None and len(windowed_transactions) > 0:
            profile = self.build_profile_from_transactions(user_id, windowed_transactions)
        else:
            transaction_time = fraud_transaction.get('transaction_time', datetime.now())
            if isinstance(transaction_time, str):
                try:
                    transaction_time = datetime.strptime(transaction_time, '%Y-%m-%d %H:%M:%S')
                except:
                    transaction_time = datetime.now()
            profile = self.get_user_history_from_clickhouse(user_id, transaction_time)
        
        if not profile:
            return []
        
        deviations = self._analyze_deviations(fraud_transaction, profile)
        return deviations
    
    def _analyze_deviations(self, fraud_transaction, profile):
        """
        Internal: Analyze deviations between fraud transaction and profile
        """
        transaction_id = fraud_transaction['transaction_id']
        user_id = fraud_transaction['account_id']
        deviations = []
        
        # Analyze numerical attributes
        for attr in self.numerical_attrs:
            if attr not in fraud_transaction:
                continue
            
            current_value = float(fraud_transaction[attr])
            mean = profile['amount_mean']
            std = profile['amount_std']
            
            if std == 0:
                z_score = 0
            else:
                z_score = (current_value - mean) / std
            
            deviation_amount = current_value - mean
            deviation_percent = (deviation_amount / mean * 100) if mean != 0 else 0
            
            abs_z = abs(z_score)
            threshold_exceeded = abs_z >= self.z_score_threshold
            severity = self.determine_severity('numerical', z_score, self.z_score_threshold)
            
            deviations.append({
                'transaction_id': transaction_id,
                'user_id': user_id,
                'attribute_name': attr,
                'attribute_type': 'numerical',
                'current_value': current_value,
                'historical_avg': round(mean, 2),
                'historical_std': round(std, 2),
                'deviation_type': 'Z-Score',
                'deviation_score': round(z_score, 2),
                'deviation_amount': round(deviation_amount, 2),
                'deviation_percent': round(deviation_percent, 2),
                'threshold': self.z_score_threshold,
                'threshold_exceeded': 'Yes' if threshold_exceeded else 'No',
                'severity': severity
            })
        
        # Analyze categorical attributes
        categorical_mappings = {
            'merchant_category': 'merchant_categories',
            'from_location': 'locations_from',
            'to_location': 'locations_to',
            'currency': 'currencies',
            'mode_of_payment': 'payment_modes',
            'merchant_id': 'merchants',
            'payment_route': 'payment_routes'
        }
        
        for attr in self.categorical_attrs:
            if attr not in fraud_transaction:
                continue
            
            profile_key = categorical_mappings.get(attr)
            if not profile_key:
                continue
            
            current_value = str(fraud_transaction[attr])
            frequency_dict = profile[profile_key]
            total = profile['total_transactions']
            
            count = frequency_dict.get(current_value, 0)
            frequency = count / total if total > 0 else 0
            
            if frequency_dict:
                most_common = max(frequency_dict, key=frequency_dict.get)
                most_common_count = frequency_dict[most_common]
                most_common_freq = most_common_count / total if total > 0 else 0
            else:
                most_common = "None"
                most_common_freq = 0
            
            if count == 0:
                status = "Never seen"
            elif frequency < 0.01:
                status = f"Very rare ({frequency*100:.1f}%)"
            elif frequency < 0.05:
                status = f"Rare ({frequency*100:.1f}%)"
            elif frequency < 0.20:
                status = f"Uncommon ({frequency*100:.1f}%)"
            else:
                status = f"Common ({frequency*100:.1f}%)"
            
            threshold_exceeded = frequency < self.avf_threshold
            severity = self.determine_severity('categorical', frequency, self.avf_threshold)
            
            deviations.append({
                'transaction_id': transaction_id,
                'user_id': user_id,
                'attribute_name': attr,
                'attribute_type': 'categorical',
                'current_value': current_value,
                'historical_avg': most_common,
                'historical_std': f"{most_common_freq*100:.0f}%",
                'deviation_type': 'AVF',
                'deviation_score': round(frequency, 4),
                'deviation_amount': status,
                'deviation_percent': f"{frequency*100:.1f}%",
                'threshold': self.avf_threshold,
                'threshold_exceeded': 'Yes' if threshold_exceeded else 'No',
                'severity': severity
            })
        
        # Sort by severity
        severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3, 'NORMAL': 4}
        deviations.sort(key=lambda x: severity_order.get(x['severity'], 5))
        
        return deviations
    
    def _print_summary(self, deviations):
        """Print deviation summary"""
        print(f"✅ Deviations found: {len(deviations)}")
        
        exceeded_count = sum(1 for d in deviations if d['threshold_exceeded'] == 'Yes')
        severity_counts = {}
        for d in deviations:
            sev = d['severity']
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
        
        print(f"   Threshold exceeded: {exceeded_count}/{len(deviations)}")
        for sev in ['CRITICAL', 'HIGH', 'MEDIUM']:
            if sev in severity_counts:
                print(f"   {sev}: {severity_counts[sev]}")


# ═══════════════════════════════════════════════════════════════════
# Public API Functions
# ═══════════════════════════════════════════════════════════════════

def analyze_fraud_transaction(fraud_transaction, output_csv='fraud_feedback.csv', append=True):
    """
    Simple wrapper function - Returns CSV path
    Uses ClickHouse profile (ALL-TIME data)
    For backward compatibility
    """
    generator = FeedbackGenerator()
    return generator.generate_feedback(fraud_transaction, output_csv, append)


def analyze_fraud_transaction_dict(fraud_transaction, windowed_transactions=None):
    """
    NEW: Analyze fraud transaction and return deviations as list of dicts
    
    Args:
        fraud_transaction: Dict with fraud transaction data
        windowed_transactions: Optional list of windowed transactions
                              If provided, uses windowed profile instead of ClickHouse
    
    Returns:
        list: List of deviation dicts
    """
    generator = FeedbackGenerator()
    return generator.generate_feedback_dict(fraud_transaction, windowed_transactions)
