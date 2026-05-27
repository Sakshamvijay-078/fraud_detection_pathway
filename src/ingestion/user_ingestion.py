"""User Data Ingestion Module"""
import pathway as pw
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UserIngestion:
    """Ingestion for user past data (static)"""
    
    def __init__(self, data_path: str):
        self.data_path = data_path
        logger.info(f"UserIngestion initialized: {data_path}")
    
    def ingest(self) -> pw.Table:
        """Load user data from CSV"""
        from src.schemas.user_schema import UserPastDataSchema
        
        user_data = pw.io.csv.read(
            self.data_path,
            schema=UserPastDataSchema,
            mode="static"
        )
        
        logger.info(f"✓ Loaded user data from {self.data_path}")
        return user_data
