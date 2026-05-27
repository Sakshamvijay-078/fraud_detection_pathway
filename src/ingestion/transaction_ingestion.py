"""
Transaction Ingestion Module - FINAL VERSION
Handles streaming transactions and adds ingestion_timestamp
"""
import pathway as pw
import time
import logging
from typing import Optional, Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TransactionIngestion:
    """Transaction ingestion with automatic timestamp addition"""
    
    def __init__(
        self,
        input_mode: str = "csv",
        rate_per_second: int = 100,
        data_path: Optional[str] = None,
        kafka_topic: Optional[str] = None,
        kafka_config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize transaction ingestion
        
        Args:
            input_mode: 'csv' or 'kafka'
            rate_per_second: Target streaming rate
            data_path: Path to transaction CSV files (for CSV mode)
            kafka_topic: Kafka topic name (for Kafka mode)
            kafka_config: Kafka configuration dict (for Kafka mode)
        """
        self.input_mode = input_mode
        self.rate_per_second = rate_per_second
        self.data_path = data_path
        self.kafka_topic = kafka_topic
        self.kafka_config = kafka_config or {}
        
        logger.info(f"TransactionIngestion initialized: mode={input_mode}, rate={rate_per_second} tx/sec")
    
    def ingest_from_csv(self) -> pw.Table:
        """Ingest transactions from CSV"""
        logger.info(f"Starting CSV ingestion from: {self.data_path}")
        
        # Define schema WITHOUT ingestion_timestamp
        class TransactionInputSchema(pw.Schema):
            account_id: str
            account_type: str
            transaction_id: str
            transaction_time: str
            transaction_amount: float
            mode_of_payment: str
            from_location: str
            to_location: str
            currency: str
            payment_route: str
            merchant_id: str
            merchant_category: str
            fraud_label: int
            pattern_type: str
            dest_account_id: str
        
        # Read CSV with Pathway
        transactions = pw.io.csv.read(
            self.data_path,
            schema=TransactionInputSchema,
            mode="streaming"
        )
        
        # Add ingestion_timestamp using select with pw.this
        transactions = transactions.select(
            *pw.this,  # Keep all existing columns
            ingestion_timestamp=pw.apply(lambda x: time.time(), pw.this.transaction_id)
        )
        
        logger.info("✓ CSV ingestion configured with timestamp")
        return transactions
    
    def ingest_from_kafka(self) -> pw.Table:
        """Ingest transactions from Kafka"""
        logger.info(f"Starting Kafka ingestion from topic: {self.kafka_topic}")
        
        # Define schema WITHOUT ingestion_timestamp
        class TransactionInputSchema(pw.Schema):
            account_id: str
            account_type: str
            transaction_id: str
            transaction_time: str
            transaction_amount: float
            mode_of_payment: str
            from_location: str
            to_location: str
            currency: str
            payment_route: str
            merchant_id: str
            merchant_category: str
            fraud_label: int
            pattern_type: str
            dest_account_id: str
        
        # Read from Kafka
        transactions = pw.io.kafka.read(
            rdkafka_settings={
                'bootstrap.servers': self.kafka_config.get('bootstrap_servers', 'localhost:9092'),
                'group.id': self.kafka_config.get('group_id', 'fraud-detection-group'),
                'auto.offset.reset': self.kafka_config.get('auto_offset_reset', 'earliest'),
            },
            topic=self.kafka_topic,
            schema=TransactionInputSchema,
            format="json",
        )
        
        # Add ingestion_timestamp using select with pw.this
        transactions = transactions.select(
            *pw.this,  # Keep all existing columns
            ingestion_timestamp=pw.apply(lambda x: time.time(), pw.this.transaction_id)
        )
        
        logger.info("✓ Kafka ingestion configured with timestamp")
        return transactions
    
    def ingest(self) -> pw.Table:
        """Main ingestion method"""
        if self.input_mode == "csv":
            return self.ingest_from_csv()
        elif self.input_mode == "kafka":
            return self.ingest_from_kafka()
        else:
            raise ValueError(f"Invalid input mode: {self.input_mode}")


def create_transaction_stream(
    input_mode: str = "csv",
    rate_per_second: int = 100,
    data_path: str = "./data/transactions",
    kafka_topic: str = "transactions-raw",
    kafka_config: Optional[Dict[str, Any]] = None
) -> pw.Table:
    """Factory function to create transaction stream"""
    ingestion = TransactionIngestion(
        input_mode=input_mode,
        rate_per_second=rate_per_second,
        data_path=data_path,
        kafka_topic=kafka_topic,
        kafka_config=kafka_config
    )
    
    return ingestion.ingest()
