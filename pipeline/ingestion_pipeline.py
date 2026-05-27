import pathway as pw
import sys
from pathlib import Path

# Path of this file: .../fraud-detection-system/pipeline/ingestion_pipeline.py
CURRENT_FILE = Path(__file__).resolve()
PROJECT_ROOT = CURRENT_FILE.parent.parent          # -> fraud-detection-system
sys.path.insert(0, str(PROJECT_ROOT))


from config.kafka_config import KafkaConfig
from config.stream_config import StreamConfig
from src.models.model import _load_models, predict_fraud
from src.ingestion.transaction_ingestion import TransactionIngestion
from src.ingestion.user_ingestion import UserIngestion
from src.ingestion.merchant_ingestion import MerchantIngestion
from src.enrichment.stream_enrichment import StreamEnrichment
from src.output.kafka_sink import KafkaSink
from src.output.csv_sink import CSVSink
from src.utils.logger import get_logger
from src.utils.metrics import IngestionMetrics


from dotenv import load_dotenv
load_dotenv()

_load_models()

class IngestionPipeline:
    def __init__(self):
        self.kafka_config = KafkaConfig()
        self.stream_config = StreamConfig()
        self.logger = get_logger(__name__, self.stream_config)
        self.metrics = IngestionMetrics()
        self._validate_configuration()
    
    def _validate_configuration(self) -> None:
        """Validate configuration before starting pipeline"""
        self.logger.info("Validating configuration...")
        try:
            self.stream_config.validate_paths()
            self.logger.info("✓ Configuration validation passed")
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {str(e)}", exc_info=True)
            raise
    
    def _ingest_data_sources(self):
        """Initialize and execute data ingestion from all sources"""
        self.logger.info("Initializing data ingestion...")
        
        # TRANSACTION INGESTION
        kafka_config_dict = {
            'bootstrap_servers': self.kafka_config.bootstrap_servers,
            'group_id': self.kafka_config.group_id,
            'auto_offset_reset': 'earliest'
        }
        
        transaction_ingestor = TransactionIngestion(
            input_mode=self.stream_config.transaction_input_mode,
            rate_per_second=100,
            data_path=self.stream_config.transaction_data_path,
            kafka_topic=self.kafka_config.transaction_input_topic,
            kafka_config=kafka_config_dict
        )
        
        transactions = transaction_ingestor.ingest()
        self.logger.info("✓ Transaction ingestion configured")
        
        # USER & MERCHANT DATA
        user_ingestor = UserIngestion(data_path=self.stream_config.user_data_path)
        merchant_ingestor = MerchantIngestion(data_path=self.stream_config.merchant_data_path)
        user_data = user_ingestor.ingest()
        merchant_data = merchant_ingestor.ingest()
        
        return transactions, user_data, merchant_data
    
    def _enrich_transactions(self, transactions, user_data, merchant_data):
        """Enrich transactions with user and merchant data"""
        self.logger.info("Configuring enrichment pipeline...")
        enriched_transactions = StreamEnrichment.enrich_transactions(
            transactions=transactions,
            user_data=user_data,
            merchant_data=merchant_data
        )
        self.logger.info("✓ Enrichment pipeline configured")
        return enriched_transactions
    
    def _apply_fraud_models(self, enriched_data):
        """Pure static UDF - NO CLASS INSTANCES"""
        self.logger.info("Configuring Fraud Inference & Online Learning...")
        
        # DIRECT GLOBAL UDF CALL - No class instances!
        scored = enriched_data.with_columns(
            fraud_result=predict_fraud(  # Import from model.py
                enriched_data.transaction_amount,
                enriched_data.velocity_transaction_per_hour,
                enriched_data.velocity_transaction_per_24h,
                enriched_data.avg_transaction_amount,
                enriched_data.highest_payment_done,
                enriched_data.second_highest_payment_done,
                enriched_data.total_transactions,
                enriched_data.user_age,
                enriched_data.mode_of_payment,
                enriched_data.currency,
                enriched_data.payment_route,
                enriched_data.merchant_category,
                enriched_data.user_city,
                enriched_data.user_state,
                enriched_data.user_country,
                enriched_data.primary_device,
                enriched_data.secondary_device,
                enriched_data.peak_time_range
            )
        )
    

        # Extract results
        final_output = scored.with_columns(
            predicted_label=scored.fraud_result[0],
            final_score=scored.fraud_result[1],
            used_path=scored.fraud_result[2],
            pred_time=scored.fraud_result[3]
        ).without("fraud_result")

        # Data structuring - select only required fields
        final_output = final_output.select(
            pw.this.transaction_id,
            pw.this.account_id,
            pw.this.account_type,
            pw.this.transaction_time,
            pw.this.transaction_amount,
            pw.this.mode_of_payment,
            pw.this.from_location,
            pw.this.to_location,
            pw.this.currency,
            pw.this.payment_route,
            pw.this.merchant_id,
            pw.this.merchant_category,
            pw.this.dest_account_id,
            pw.this.ingestion_timestamp,
            pw.this.predicted_label,
            pw.this.final_score,
            pw.this.used_path,
            pw.this.pred_time
        )
        
        self.logger.info("✓ Fraud UDF applied")
        return final_output
    

    def _save_to_fraud_detector(self, key, row, time, is_addition):
        """Process each transaction through fraud detector"""
        if is_addition:
            try:
                txn_dict = {
                    'transaction_id': row['transaction_id'],
                    'account_id': row['account_id'],
                    'account_type': row['account_type'],
                    'transaction_time': str(row['transaction_time']),
                    'transaction_amount': float(row['transaction_amount']),
                    'mode_of_payment': row['mode_of_payment'],
                    'from_location': row['from_location'],
                    'to_location': row['to_location'],
                    'currency': row['currency'],
                    'payment_route': row['payment_route'],
                    'merchant_id': row['merchant_id'],
                    'merchant_category': row['merchant_category'],
                    'dest_account_id': row['dest_account_id'],
                    'predicted_label': int(row['predicted_label']),
                    'final_score': float(row['final_score']),
                    'ingestion_timestamp': str(row.get('ingestion_timestamp', '')),
                    'used_path': str(row.get('used_path', '')),
                    'pred_time': str(row.get('pred_time', '')),
                }
                        
                        
                # Log fraud transactions
                # if result['type'] == 'fraud':
                #     self.logger.info(f"🚨 FRAUD: {txn_dict['transaction_id']} - User: {txn_dict['account_id']} - Deviations: {result.get('deviations_count', 0)}")
                        
            except Exception as e:
                self.logger.error(f"Error in fraud detector: {e}")
            

    def _setup_outputs(self, processed_transactions):
        """Setup output sinks for processed data"""
        self.logger.info("Configuring output sinks...")
        outputs_configured = []
        
        if self.stream_config.enable_kafka_output:
            kafka_sink = KafkaSink(self.kafka_config)
            kafka_sink.write(processed_transactions)
            outputs_configured.append(f"Kafka: {self.kafka_config.enriched_output_topic}")
        
        if self.stream_config.enable_csv_output:
            csv_sink = CSVSink(self.stream_config)
            csv_sink.write(processed_transactions)
            outputs_configured.append(f"CSV: {self.stream_config.enriched_output_path}")
        
        return outputs_configured
    
    def run(self):
        """Execute the complete ingestion pipeline"""
        self.logger.info("="*80)
        self.logger.info("PART 1 - STREAM INGESTION PIPELINE ✓ STATEFUL UDF FIXED")
        self.logger.info("Inter IIT Tech Meet 14.0 - Use Case 3: Continuous Fraud Monitoring")
        self.logger.info("="*80)
        
        try:
            transactions, user_data, merchant_data = self._ingest_data_sources()
            enriched_transactions = self._enrich_transactions(transactions, user_data, merchant_data)
            processed_transactions = self._apply_fraud_models(enriched_transactions)
            outputs = self._setup_outputs(processed_transactions)
            
            self.logger.info("="*80)
            self.logger.info("PIPELINE READY - 100 TPS CAPACITY")
            self.logger.info(f"Outputs: {', '.join(outputs)}")
            self.logger.info(f"Monitoring: http://localhost:{self.stream_config.monitoring_port}")
            self.logger.info("="*80)
            
            pw.run(monitoring_level=pw.MonitoringLevel.ALL, with_http_server=True)
            
        except KeyboardInterrupt:
            self.logger.info("\nPipeline stopped by user")
            self.metrics.print_summary()
        except Exception as e:
            self.logger.error(f"PIPELINE ERROR: {str(e)}", exc_info=True)
            self.metrics.print_summary()
            raise

def main():
    pipeline = IngestionPipeline()
    pipeline.run()

if __name__ == "__main__":
    main()