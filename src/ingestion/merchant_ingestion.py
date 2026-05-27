"""Merchant Data Ingestion Module"""
import pathway as pw
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MerchantIngestion:
    """Ingestion for merchant data (static)"""
    
    def __init__(self, data_path: str):
        self.data_path = data_path
        logger.info(f"MerchantIngestion initialized: {data_path}")
    
    def ingest(self) -> pw.Table:
        """Load merchant data from CSV"""
        from src.schemas.merchant_schema import MerchantSchema
        
        merchant_data = pw.io.csv.read(
            self.data_path,
            schema=MerchantSchema,
            mode="static"
        )
        
        logger.info(f"✓ Loaded merchant data from {self.data_path}")
        return merchant_data
