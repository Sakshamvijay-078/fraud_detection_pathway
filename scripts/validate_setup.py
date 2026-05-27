#!/usr/bin/env python3
"""
Validate that the fraud detection system is properly set up.
Checks data files, Kafka connectivity, and configuration.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.kafka_config import KafkaConfig
from config.stream_config import StreamConfig
from kafka import KafkaConsumer
from dotenv import load_dotenv

load_dotenv()


def validate_data_files():
    """Check that required data files exist"""
    print("\n" + "="*60)
    print("VALIDATING DATA FILES")
    print("="*60)
    
    config = StreamConfig()
    
    checks = [
        ("User Data", config.user_data_path),
        ("Merchant Data", config.merchant_data_path),
    ]
    
    all_ok = True
    for name, path in checks:
        if Path(path).exists():
            print(f"✓ {name}: {path}")
        else:
            print(f"✗ {name}: NOT FOUND - {path}")
            all_ok = False
    
    return all_ok


def validate_kafka():
    """Check Kafka connectivity and topics"""
    print("\n" + "="*60)
    print("VALIDATING KAFKA")
    print("="*60)
    
    kafka_config = KafkaConfig()
    
    print(f"Broker: {kafka_config.bootstrap_servers}")
    
    try:
        consumer = KafkaConsumer(
            bootstrap_servers=kafka_config.bootstrap_servers,
            request_timeout_ms=5000,
            api_version=(0, 10, 1)
        )
        
        topics = consumer.topics()
        print(f" Connected to Kafka")
        print(f" Available topics: {len(topics)}")
        
        # Check required topics
        required = [
            kafka_config.transaction_input_topic,
            kafka_config.enriched_output_topic,
        ]
        
        for topic in required:
            if topic in topics:
                print(f"  ✓ {topic}")
            else:
                print(f"  ✗ {topic} (missing)")
        
        consumer.close()
        return True
        
    except Exception as e:
        print(f" Kafka connection failed: {str(e)}")
        return False


def validate_configuration():
    """Validate configuration settings"""
    print("\n" + "="*60)
    print("VALIDATING CONFIGURATION")
    print("="*60)
    
    kafka_config = KafkaConfig()
    stream_config = StreamConfig()
    
    print(f" Kafka Bootstrap: {kafka_config.bootstrap_servers}")
    print(f" Input Topic: {kafka_config.transaction_input_topic}")
    print(f" Output Topic: {kafka_config.enriched_output_topic}")
    print(f" Input Mode: {stream_config.transaction_input_mode}")
    print(f" Kafka Output: {stream_config.enable_kafka_output}")
    print(f" CSV Output: {stream_config.enable_csv_output}")
    print(f" Monitoring Port: {stream_config.monitoring_port}")
    
    return True


def main():
    """Run all validation checks"""
    print("\n" + "="*80)
    print("FRAUD DETECTION SYSTEM - SETUP VALIDATION")
    print("="*80)
    
    results = {
        "Data Files": validate_data_files(),
        "Kafka": validate_kafka(),
        "Configuration": validate_configuration(),
    }
    
    print("\n" + "="*80)
    print("VALIDATION SUMMARY")
    print("="*80)
    
    all_passed = True
    for check, passed in results.items():
        status = " PASSED" if passed else "✗ FAILED"
        print(f"{check}: {status}")
        if not passed:
            all_passed = False
    
    print("="*80)
    
    if all_passed:
        print(" All checks passed! System is ready.")
        print("\nRun: python part1_stream_ingestion/pipeline/ingestion_pipeline.py")
    else:
        print(" Some checks failed. Please fix issues before running.")
    
    print("="*80 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
