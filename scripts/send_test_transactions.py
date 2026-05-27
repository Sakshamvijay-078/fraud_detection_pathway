#!/usr/bin/env python3
from kafka import KafkaProducer
import json
import time

producer = KafkaProducer(
    bootstrap_servers='localhost:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

# Use account_ids from your actual user data
transactions = [
    {
        "account_id": "USR_0000548DDA65",
        "account_type": "savings",
        "transaction_id": "TXN001",
        "transaction_time": "2025-12-02T04:30:00",
        "transaction_amount": 1500.50,
        "mode_of_payment": "card",
        "from_location": "Trichy",
        "to_location": "Mumbai",
        "currency": "INR",
        "payment_route": "domestic",
        "merchant_id": "MER_0403E27920",
        "merchant_category": "Jewelry Stores",
        "fraud_label": 0,
        "pattern_type": "normal",
        "dest_account_id": "ACC002"
    }
]

print("\nSending transactions to Kafka topic: raw_transactions\n")

for idx, txn in enumerate(transactions, 1):
    future = producer.send('raw_transactions', value=txn)
    result = future.get(timeout=10)
    print(f" Sent: {txn['transaction_id']} | Partition: {result.partition} | Offset: {result.offset}")
    time.sleep(1)

producer.flush()
producer.close()
print(f"\n Successfully sent {len(transactions)} transactions!\n")
