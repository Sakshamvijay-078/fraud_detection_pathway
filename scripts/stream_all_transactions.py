#!/usr/bin/env python3
"""
Stream ALL transactions from CSV to Kafka at 100 tx/sec
"""
from kafka import KafkaProducer
import json
import time
import csv
import glob
from pathlib import Path

# Configuration
KAFKA_BOOTSTRAP_SERVERS = 'localhost:9092'
KAFKA_TOPIC = 'raw_transactions'
TRANSACTIONS_PER_SECOND = 100
TRANSACTION_DATA_PATH = './data/transactions/*.csv'

# Initialize Kafka Producer
producer = KafkaProducer(
    bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    compression_type='gzip',
    batch_size=16384,
    linger_ms=10
)

def stream_transactions():
    """Stream all transactions from CSV files to Kafka"""
    
    # Find all transaction CSV files
    csv_files = glob.glob(TRANSACTION_DATA_PATH)
    
    if not csv_files:
        print(f" No transaction files found in {TRANSACTION_DATA_PATH}")
        return
    
    print(f"\n{'='*70}")
    print(f"STREAMING TRANSACTIONS TO KAFKA")
    print(f"{'='*70}")
    print(f"Topic: {KAFKA_TOPIC}")
    print(f"Rate: {TRANSACTIONS_PER_SECOND} transactions/second")
    print(f"Files: {len(csv_files)} CSV file(s)")
    print(f"{'='*70}\n")
    
    total_sent = 0
    total_errors = 0
    start_time = time.time()
    batch_start = time.time()
    batch_count = 0
    
    # Delay between transactions to achieve target rate
    delay_per_transaction = 1.0 / TRANSACTIONS_PER_SECOND
    
    for csv_file in csv_files:
        print(f" Processing: {Path(csv_file).name}")
        
        try:
            with open(csv_file, 'r') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    try:
                        # Convert to proper types
                        transaction = {
                            "account_id": row['account_id'],
                            "account_type": row['account_type'],
                            "transaction_id": row['transaction_id'],
                            "transaction_time": row['transaction_time'],
                            "transaction_amount": float(row['transaction_amount']),
                            "mode_of_payment": row['mode_of_payment'],
                            "from_location": row['from_location'],
                            "to_location": row['to_location'],
                            "currency": row['currency'],
                            "payment_route": row['payment_route'],
                            "merchant_id": row['merchant_id'],
                            "merchant_category": row['merchant_category'],
                            "fraud_label": int(row['fraud_label']),
                            "pattern_type": row['pattern_type'],
                            "dest_account_id": row['dest_account_id']
                        }
                        
                        # Send to Kafka
                        producer.send(KAFKA_TOPIC, value=transaction)
                        
                        total_sent += 1
                        batch_count += 1
                        
                        # Progress update every 100 transactions
                        if total_sent % 100 == 0:
                            elapsed = time.time() - batch_start
                            current_rate = batch_count / elapsed if elapsed > 0 else 0
                            print(f"  ✓ Sent {total_sent:,} transactions | "
                                  f"Current rate: {current_rate:.1f} tx/sec")
                            batch_start = time.time()
                            batch_count = 0
                        
                        # Rate limiting - sleep to maintain 100 tx/sec
                        time.sleep(delay_per_transaction)
                        
                    except Exception as e:
                        total_errors += 1
                        if total_errors <= 5:  # Show first 5 errors only
                            print(f"  Error processing row: {e}")
                        continue
                        
        except Exception as e:
            print(f" Error reading file {csv_file}: {e}")
            continue
    
    # Flush remaining messages
    producer.flush()
    producer.close()
    
    # Summary
    total_time = time.time() - start_time
    avg_rate = total_sent / total_time if total_time > 0 else 0
    
    print(f"\n{'='*70}")
    print(f"STREAMING COMPLETED")
    print(f"{'='*70}")
    print(f" Total sent:       {total_sent:,} transactions")
    print(f" Total errors:     {total_errors:,}")
    print(f" Total time:       {total_time:.2f} seconds")
    print(f" Average rate:    {avg_rate:.2f} tx/sec")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    try:
        stream_transactions()
    except KeyboardInterrupt:
        print("\n\n Streaming interrupted by user")
        producer.close()
    except Exception as e:
        print(f"\n Error: {e}")
        producer.close()
