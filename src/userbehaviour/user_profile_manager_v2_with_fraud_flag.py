"""
User Profile Manager - Version 2 (WITH predicted_label)
Builds and maintains user profiles from NORMAL transactions only
"""

import pandas as pd
from clickhouse_driver import Client
from src.userbehaviour.config import DB_CONFIG
from datetime import datetime
import json


class UserProfileManager:
    """
    Manages user profiles - updates with normal transactions only
    VERSION 2: Uses predicted_label column
    """
    
    def __init__(self):
        self.client = Client(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        self.setup_tables()
    
    def setup_tables(self):
        """Create necessary tables"""
        
        # Transactions table (raw data) - WITH predicted_label column
        create_txn = f"""
        CREATE TABLE IF NOT EXISTS {DB_CONFIG['database']}.transactions
        (
            account_id String,
            transaction_id String,
            transaction_time DateTime,
            transaction_amount Float64,
            mode_of_payment String,
            from_location String,
            to_location String,
            currency String,
            payment_route String,
            merchant_id String,
            merchant_category String,
            predicted_label UInt8 DEFAULT 0,
            inserted_at DateTime DEFAULT now()
        )
        ENGINE = MergeTree()
        ORDER BY (account_id, transaction_time)
        """
        self.client.execute(create_txn)
        
        # User profiles table (aggregated statistics)
        create_profile = f"""
        CREATE TABLE IF NOT EXISTS {DB_CONFIG['database']}.user_profiles
        (
            user_id String,
            total_transactions UInt32,
            
            -- Numerical statistics
            amount_mean Float64,
            amount_std Float64,
            amount_min Float64,
            amount_max Float64,
            amount_sum Float64,
            amount_sum_sq Float64,
            
            -- Categorical frequencies (JSON strings)
            merchant_categories String,
            locations_from String,
            locations_to String,
            currencies String,
            payment_modes String,
            merchants String,
            payment_routes String,
            
            last_updated DateTime DEFAULT now()
        )
        ENGINE = ReplacingMergeTree(last_updated)
        ORDER BY user_id
        """
        self.client.execute(create_profile)
        
        print("✓ Tables created/verified")
    
    def add_transaction(self, transaction):
        """
        Process 1: Add NORMAL transaction and update user profile
        
        Args:
            transaction: Dict or pandas Series with transaction data
            
        Call this ONLY for normal transactions (predicted_label=0)
        """
        
        # Convert pandas Series to dict if needed
        if isinstance(transaction, pd.Series):
            transaction = transaction.to_dict()
        
        user_id = str(transaction['account_id'])
        
        # Step 1: Insert transaction into transactions table
        insert_query = f"""
        INSERT INTO {DB_CONFIG['database']}.transactions
        (account_id, transaction_id, transaction_time, transaction_amount,
         mode_of_payment, from_location, to_location, currency, 
         payment_route, merchant_id, merchant_category, predicted_label)
        VALUES
        """
        
        # Get predicted_label value (default to 0 if not present)
        predicted_label_value = int(transaction.get('predicted_label', 0))
        
        data = [(
            user_id,
            str(transaction['transaction_id']),
            transaction['transaction_time'],
            float(transaction['transaction_amount']),
            str(transaction['mode_of_payment']),
            str(transaction['from_location']),
            str(transaction['to_location']),
            str(transaction['currency']),
            str(transaction['payment_route']),
            str(transaction['merchant_id']),
            str(transaction['merchant_category']),
            predicted_label_value  # 0 for normal, 1 for fraud
        )]
        
        self.client.execute(insert_query, data)
        
        # Step 2: Update user profile
        self._update_user_profile(user_id, transaction)
        
        return True
    
    def _update_user_profile(self, user_id, transaction):
        """
        Internal: Update user profile with new transaction
        Uses incremental statistics update (Welford's algorithm)
        """
        
        # Check if profile exists
        profile = self.client.execute(f"""
            SELECT 
                total_transactions,
                amount_mean, amount_std, amount_min, amount_max,
                amount_sum, amount_sum_sq,
                merchant_categories, locations_from, locations_to,
                currencies, payment_modes, merchants, payment_routes
            FROM {DB_CONFIG['database']}.user_profiles
            WHERE user_id = %(user_id)s
            ORDER BY last_updated DESC
            LIMIT 1
        """, {'user_id': user_id})
        
        if not profile:
            # First transaction for this user - create new profile
            self._create_new_profile(user_id, transaction)
        else:
            # Update existing profile
            self._update_existing_profile(user_id, transaction, profile[0])
    
    def _create_new_profile(self, user_id, transaction):
        """Create new user profile from first transaction"""
        
        amount = float(transaction['transaction_amount'])
        
        # Initialize categorical frequencies
        categories = {str(transaction['merchant_category']): 1}
        locations_from = {str(transaction['from_location']): 1}
        locations_to = {str(transaction['to_location']): 1}
        currencies = {str(transaction['currency']): 1}
        payment_modes = {str(transaction['mode_of_payment']): 1}
        merchants = {str(transaction['merchant_id']): 1}
        payment_routes = {str(transaction['payment_route']): 1}
        
        insert_query = f"""
        INSERT INTO {DB_CONFIG['database']}.user_profiles
        (user_id, total_transactions, amount_mean, amount_std, 
         amount_min, amount_max, amount_sum, amount_sum_sq,
         merchant_categories, locations_from, locations_to,
         currencies, payment_modes, merchants, payment_routes, last_updated)
        VALUES
        """
        
        data = [(
            user_id,
            1,  # total_transactions
            amount,  # mean
            0.0,  # std (need at least 2 for std)
            amount,  # min
            amount,  # max
            amount,  # sum
            amount * amount,  # sum of squares
            json.dumps(categories),
            json.dumps(locations_from),
            json.dumps(locations_to),
            json.dumps(currencies),
            json.dumps(payment_modes),
            json.dumps(merchants),
            json.dumps(payment_routes),
            datetime.now()
        )]
        
        self.client.execute(insert_query, data)
    
    def _update_existing_profile(self, user_id, transaction, old_profile):
        """Update existing profile with incremental statistics"""
        
        (n, old_mean, old_std, old_min, old_max, 
         old_sum, old_sum_sq, cat_json, loc_from_json, loc_to_json,
         curr_json, pay_mode_json, merch_json, route_json) = old_profile
        
        # New transaction values
        amount = float(transaction['transaction_amount'])
        
        # Update numerical statistics (Welford's algorithm)
        n_new = n + 1
        sum_new = old_sum + amount
        sum_sq_new = old_sum_sq + (amount * amount)
        mean_new = sum_new / n_new
        
        # Calculate new std deviation
        if n_new > 1:
            variance = (sum_sq_new - (sum_new * sum_new / n_new)) / (n_new - 1)
            std_new = variance ** 0.5 if variance > 0 else 0.0
        else:
            std_new = 0.0
        
        min_new = min(old_min, amount)
        max_new = max(old_max, amount)
        
        # Update categorical frequencies
        categories = json.loads(cat_json) if cat_json else {}
        locations_from = json.loads(loc_from_json) if loc_from_json else {}
        locations_to = json.loads(loc_to_json) if loc_to_json else {}
        currencies = json.loads(curr_json) if curr_json else {}
        payment_modes = json.loads(pay_mode_json) if pay_mode_json else {}
        merchants = json.loads(merch_json) if merch_json else {}
        payment_routes = json.loads(route_json) if route_json else {}
        
        # Increment counts
        cat_key = str(transaction['merchant_category'])
        categories[cat_key] = categories.get(cat_key, 0) + 1
        
        loc_from_key = str(transaction['from_location'])
        locations_from[loc_from_key] = locations_from.get(loc_from_key, 0) + 1
        
        loc_to_key = str(transaction['to_location'])
        locations_to[loc_to_key] = locations_to.get(loc_to_key, 0) + 1
        
        curr_key = str(transaction['currency'])
        currencies[curr_key] = currencies.get(curr_key, 0) + 1
        
        pay_key = str(transaction['mode_of_payment'])
        payment_modes[pay_key] = payment_modes.get(pay_key, 0) + 1
        
        merch_key = str(transaction['merchant_id'])
        merchants[merch_key] = merchants.get(merch_key, 0) + 1
        
        route_key = str(transaction['payment_route'])
        payment_routes[route_key] = payment_routes.get(route_key, 0) + 1
        
        # Insert updated profile
        insert_query = f"""
        INSERT INTO {DB_CONFIG['database']}.user_profiles
        (user_id, total_transactions, amount_mean, amount_std, 
         amount_min, amount_max, amount_sum, amount_sum_sq,
         merchant_categories, locations_from, locations_to,
         currencies, payment_modes, merchants, payment_routes, last_updated)
        VALUES
        """
        
        data = [(
            user_id,
            n_new,
            mean_new,
            std_new,
            min_new,
            max_new,
            sum_new,
            sum_sq_new,
            json.dumps(categories),
            json.dumps(locations_from),
            json.dumps(locations_to),
            json.dumps(currencies),
            json.dumps(payment_modes),
            json.dumps(merchants),
            json.dumps(payment_routes),
            datetime.now()
        )]
        
        self.client.execute(insert_query, data)
    
    def get_user_profile(self, user_id):
        """
        Get user profile for fraud analysis
        
        Args:
            user_id: User account ID
            
        Returns:
            dict with user profile or None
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


# Global manager instance
_manager_instance = None

def Add(transaction):
    """
    Process 1: Add normal transaction and update user profile
    
    Args:
        transaction: Dict or pandas Series with transaction data
        
    Use this for ML-approved NORMAL transactions only
    
    Returns:
        bool: True if successful
    """
    global _manager_instance
    
    if _manager_instance is None:
        _manager_instance = UserProfileManager()
    
    return _manager_instance.add_transaction(transaction)
