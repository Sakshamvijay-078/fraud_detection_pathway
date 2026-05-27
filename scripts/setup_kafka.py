#!/usr/bin/env python3
"""
Setup Kafka topics for the fraud detection system.
Creates topics for all 4 parts of the system.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError
from config.kafka_config import KafkaConfig
from dotenv import load_dotenv

load_dotenv()


def setup_topics():
    """Create all required Kafka topics"""
    kafka_config = KafkaConfig()
    
    print("="*60)
    print("KAFKA TOPIC SETUP")
    print("="*60)
    print(f"Broker: {kafka_config.bootstrap_servers}")
    
    # Initialize admin client
    admin = KafkaAdminClient(
        bootstrap_servers=kafka_config.bootstrap_servers,
        client_id='fraud-detection-setup'
    )
    
    # Define topics for all parts
    topics = [
        # Part 1: Stream Ingestion
        NewTopic(
            name=kafka_config.transaction_input_topic,
            num_partitions=3,
            replication_factor=1
        ),
        NewTopic(
            name=kafka_config.enriched_output_topic,
            num_partitions=3,
            replication_factor=1
        ),
        
        # Part 2: Transformation & ML Modeling
        NewTopic(
            name="fraud_predictions",
            num_partitions=3,
            replication_factor=1
        ),
        
        # Part 3: User Behaviour Analytics
        NewTopic(
            name="user_behaviour_updates",
            num_partitions=2,
            replication_factor=1
        ),
        
        # Part 4: LLM Reporting & Alerts
        NewTopic(
            name="fraud_reports",
            num_partitions=1,
            replication_factor=1
        ),
    ]
    
    # Create topics
    created = []
    already_exist = []
    
    for topic in topics:
        try:
            admin.create_topics(new_topics=[topic], validate_only=False)
            created.append(topic.name)
            print(f" Created: {topic.name}")
        except TopicAlreadyExistsError:
            already_exist.append(topic.name)
            print(f" Exists: {topic.name}")
        except Exception as e:
            print(f" Failed: {topic.name} - {str(e)}")
    
    admin.close()
    
    print("="*60)
    print(f"Created: {len(created)} topics")
    print(f"Already existed: {len(already_exist)} topics")
    print("="*60)


if __name__ == "__main__":
    setup_topics()
