"""
Central Configuration File
Update schema, window size, and MIN_LIMIT here
"""


# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================


DB_CONFIG = {
    'host': 'localhost',
    'port': 9000,
    'database': 'fraud_detection',
    'user': 'default',
    'password': 'mypassword'
}


# ============================================================================
# WINDOW CONFIGURATION
# ============================================================================


# Window size - Change this single line to update window
WINDOW_MINUTES = 0 # ← CHANGE: 0 se 100 kar diya (100 minutes ka window)
WINDOW_DAYS = 7       # ← CHANGE: 7 se 0 (minutes use karenge)


# Minimum transaction limit
MIN_LIMIT = 10  # ← CHANGE: 150 se 10 (testing ke liye kam rakha)


# ============================================================================
# SCHEMA CONFIGURATION
# ============================================================================


# Transaction table schema - Add/Remove/Modify columns here
TRANSACTION_SCHEMA = {
    'table_name': 'transactions',
    'columns': [
        ('account_id', 'String'),
        ('account_type', 'String'),
        ('transaction_id', 'String'),
        ('transaction_time', 'DateTime'),
        ('transaction_amount', 'Float64'),
        ('mode_of_payment', 'String'),
        ('from_location', 'String'),
        ('to_location', 'String'),
        ('currency', 'String'),
        ('payment_route', 'String'),
        ('merchant_id', 'String'),
        ('merchant_category', 'String'),
        ('dest_account_id', 'String'),
        ('inserted_at', 'DateTime DEFAULT now()')
    ],
    'engine': 'MergeTree()',
    'partition_by': 'toYYYYMM(transaction_time)',
    'order_by': '(account_id, transaction_time)',
    'settings': 'index_granularity = 8192'
}


# User profiles table schema
USER_PROFILES_SCHEMA = {
    'table_name': 'user_profiles',
    'columns': [
        ('account_id', 'String'),
        ('age', 'Int32'),
        ('city', 'String'),
        ('state', 'String'),
        ('country', 'String'),
        ('account_open_since', 'DateTime'),
        ('velocity_transaction_per_hour', 'Float64'),
        ('velocity_transaction_per_24h', 'Float64'),
        ('avg_transaction_amount', 'Float64'),
        ('primary_device', 'String'),
        ('secondary_device', 'String'),
        ('peak_time_range', 'String'),
        ('primary_from_state', 'String'),
        ('primary_to_state', 'String'),
        ('secondary_to_state', 'String'),
        ('highest_payment_done', 'Float64'),
        ('second_highest_payment_done', 'Float64'),
        ('primary_merchant_id', 'String'),
        ('secondary_merchant_id', 'String'),
        ('primary_merchant_category', 'String'),
        ('secondary_merchant_category', 'String'),
        ('total_transactions', 'Int64'),
        ('last_updated', 'DateTime DEFAULT now()')
    ],
    'engine': 'ReplacingMergeTree(last_updated)',
    'order_by': 'account_id',
    'settings': 'index_granularity = 8192'
}


# Model training status table schema
MODEL_STATUS_SCHEMA = {
    'table_name': 'model_training_status',
    'columns': [
        ('account_id', 'String'),
        ('model_trained', 'Bool'),
        ('training_date', 'DateTime'),
        ('transactions_count', 'Int64'),
        ('window_start', 'DateTime'),
        ('window_end', 'DateTime'),
        ('model_version', 'String'),
        ('contamination', 'Float64'),
        ('status', 'String'),
        ('last_updated', 'DateTime DEFAULT now()')
    ],
    'engine': 'ReplacingMergeTree(last_updated)',
    'order_by': 'account_id',
    'settings': 'index_granularity = 8192'
}


# ============================================================================
# BUSINESS RULES
# ============================================================================


BUSINESS_RULES = {
    'P2P': {  # Person to Person
        'merchant_id': 'N/A',
        'merchant_category': 'N/A',
        'dest_account_id': 'keep'  # Keep original value
    },
    'P2M': {  # Person to Merchant
        'merchant_id': 'keep',  # Keep original value
        'merchant_category': 'keep',
        'dest_account_id': 'N/A'
    }
}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def get_transaction_columns():
    """Get list of transaction column names"""
    return [col[0] for col in TRANSACTION_SCHEMA['columns']]


def generate_create_table_query(schema, database):
    """Generate CREATE TABLE query from schema config"""
    columns_sql = ',\n            '.join([
        f"{name} {dtype}" for name, dtype in schema['columns']
    ])
    
    query = f"""
        CREATE TABLE IF NOT EXISTS {database}.{schema['table_name']}
        (
            {columns_sql}
        )
        ENGINE = {schema['engine']}
    """
    
    if 'partition_by' in schema:
        query += f"\n        PARTITION BY {schema['partition_by']}"
    
    query += f"\n        ORDER BY {schema['order_by']}"
    
    if 'settings' in schema:
        query += f"\n        SETTINGS {schema['settings']}"
    
    return query


def get_window_timedelta():
    """Get window size as timedelta"""
    from datetime import timedelta
    
    if WINDOW_MINUTES > 0:
        return timedelta(minutes=WINDOW_MINUTES)
    elif WINDOW_DAYS > 0:
        return timedelta(days=WINDOW_DAYS)
    else:
        return timedelta(minutes=100)  # ← CHANGE: Default 100 minutes


# ============================================================================
# PRINT CONFIGURATION
# ============================================================================


def print_config():
    """Print current configuration"""
    print("=" * 80)
    print("CURRENT CONFIGURATION")
    print("=" * 80)
    print(f"\n📊 DATABASE:")
    print(f"   Host: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(f"   Database: {DB_CONFIG['database']}")
    
    print(f"\n⏰ WINDOW:")
    if WINDOW_MINUTES > 0:
        print(f"   Size: {WINDOW_MINUTES} minute(s)")
    elif WINDOW_DAYS > 0:
        print(f"   Size: {WINDOW_DAYS} day(s)")
    else:
        print(f"   Size: No window (all transactions)")
    
    print(f"\n📈 THRESHOLDS:")
    print(f"   MIN_LIMIT: {MIN_LIMIT} transactions")
    
    print(f"\n📋 SCHEMA:")
    print(f"   Transaction columns: {len(TRANSACTION_SCHEMA['columns'])}")
    print(f"   Columns: {', '.join(get_transaction_columns()[:5])}...")
    
    print("=" * 80)



if __name__ == "__main__":
    print_config()
