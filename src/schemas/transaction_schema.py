"""
Transaction Schema Module
Defines the schema for transaction data based on actual fields
NOTE: ingestion_timestamp is added dynamically, not in schema
"""
import pathway as pw


class TransactionSchema(pw.Schema):
    """Schema for transaction data - ingestion_timestamp added at runtime"""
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
    # ingestion_timestamp added dynamically in ingestion module
