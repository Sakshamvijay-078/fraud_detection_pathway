"""
ClickHouse Database Setup for Transaction Storage
Uses config.py for all schema definitions
"""

from clickhouse_driver import Client
from config import (
    DB_CONFIG, 
    TRANSACTION_SCHEMA, 
    USER_PROFILES_SCHEMA, 
    MODEL_STATUS_SCHEMA,
    generate_create_table_query
)


class ClickHouseSetup:
    """
    Setup and manage ClickHouse database for transaction storage
    All schema definitions come from config.py
    """
    
    def __init__(self, host=None, port=None, database=None):
        """
        Initialize ClickHouse connection
        Defaults from config.py if not provided
        """
        self.host = host or DB_CONFIG['host']
        self.port = port or DB_CONFIG['port']
        self.database = database or DB_CONFIG['database']
        
        self.client = Client(
            host=self.host,
            port=self.port,
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        
    def create_database(self):
        """Create the database if it doesn't exist"""
        try:
            self.client.execute(f'CREATE DATABASE IF NOT EXISTS {self.database}')
            print(f"✓ Database '{self.database}' created/verified")
        except Exception as e:
            print(f"Error creating database: {e}")
    
    def create_table_from_schema(self, schema):
        """
        Create table from schema config
        
        Args:
            schema: Schema dictionary from config.py
        """
        try:
            query = generate_create_table_query(schema, self.database)
            self.client.execute(query)
            print(f"✓ Table '{schema['table_name']}' created/verified")
        except Exception as e:
            print(f"Error creating table '{schema['table_name']}': {e}")
    
    def setup_all(self):
        """Setup complete database schema from config.py"""
        print("=" * 80)
        print("Setting up ClickHouse Database Schema")
        print("=" * 80)
        
        self.create_database()
        self.create_table_from_schema(TRANSACTION_SCHEMA)
        self.create_table_from_schema(USER_PROFILES_SCHEMA)
        self.create_table_from_schema(MODEL_STATUS_SCHEMA)
        
        print("\n✅ Database setup completed successfully!")
        print("=" * 80)


if __name__ == "__main__":
    # Initialize and setup
    setup = ClickHouseSetup()
    setup.setup_all()
