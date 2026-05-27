"""Kafka configuration for production streaming"""

import os
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class KafkaConfig:
    # Kafka configuration parameters...
    bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    security_protocol: str = os.getenv("KAFKA_SECURITY_PROTOCOL", "PLAINTEXT")
    sasl_mechanism: str = os.getenv("KAFKA_SASL_MECHANISM", "PLAIN")
    sasl_username: str = os.getenv("KAFKA_SASL_USERNAME", "")
    sasl_password: str = os.getenv("KAFKA_SASL_PASSWORD", "")
    group_id: str = os.getenv("KAFKA_GROUP_ID", "fraud-detection-ingestion")
    session_timeout_ms: str = "45000"
    
    # Topics configuration
    transaction_input_topic: str = os.getenv("TRANSACTION_INPUT_TOPIC", "raw_transactions")
    enriched_output_topic: str = os.getenv("ENRICHED_OUTPUT_TOPIC", "enriched_transactions")
    
    def to_rdkafka_settings(self) -> Dict[str, Any]:
        """Convert to rdkafka format for Pathway"""
        settings = {
            "bootstrap.servers": self.bootstrap_servers,
            "group.id": self.group_id,
            "session.timeout.ms": self.session_timeout_ms,
            "enable.auto.commit": "true",
            "auto.offset.reset": "latest",
        }
        
        if self.security_protocol != "PLAINTEXT":
            settings.update({
                "security.protocol": self.security_protocol,
                "sasl.mechanism": self.sasl_mechanism,
                "sasl.username": self.sasl_username,
                "sasl.password": self.sasl_password,
            })
        
        return settings
