import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class StreamConfig:
    """Stream processing configuration for Part 1 - Ingestion"""
    
    # Data paths - using existing transaction data
    user_data_path: str = os.getenv(
        "USER_DATA_PATH", 
        "./data/user_data/user_past_data.csv"
    )
    merchant_data_path: str = os.getenv(
        "MERCHANT_DATA_PATH", 
        "./data/merchant_data/merchant_data.csv"
    )
    transaction_data_path: str = os.getenv(
        "TRANSACTION_DATA_PATH",
        "./data/transactions"
    )
    
    # Output paths
    enriched_output_path: str = os.getenv(
        "ENRICHED_OUTPUT_PATH",
        "./output/enriched_stream/enriched_transactions.csv"
    )
    
    # Stream processing settings
    enable_kafka_output: bool = os.getenv("ENABLE_KAFKA_OUTPUT", "true").lower() == "true"
    enable_csv_output: bool = os.getenv("ENABLE_CSV_OUTPUT", "true").lower() == "true"
    
    # Monitoring settings
    monitoring_port: int = int(os.getenv("MONITORING_PORT", "8080"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = os.getenv("LOG_FILE", "./output/logs/ingestion_pipeline.log")
    
    # Data ingestion mode
    transaction_input_mode: str = os.getenv("TRANSACTION_INPUT_MODE", "kafka")  # kafka or csv
    
    def validate_paths(self) -> bool:
        """Validate that required data files exist"""
        user_path = Path(self.user_data_path)
        merchant_path = Path(self.merchant_data_path)
        
        if not user_path.exists():
            raise FileNotFoundError(f"User data not found: {self.user_data_path}")
        
        if not merchant_path.exists():
            raise FileNotFoundError(f"Merchant data not found: {self.merchant_data_path}")
        
        return True
