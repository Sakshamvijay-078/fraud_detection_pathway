import pathway as pw


class EnrichedTransactionSchema(pw.Schema):
    """
    Schema for enriched transaction output.
    Ready to be consumed by Part 2 (Transformation & ML Model)
    """
    
    # ========== Transaction Fields ==========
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
    dest_account_id: str
    
    # ========== User Profile Fields ==========
    user_age: int
    user_city: str
    user_state: str
    user_country: str
    account_open_since: str
    velocity_transaction_per_hour: float
    velocity_transaction_per_24h: float
    avg_transaction_amount: float
    primary_device: str
    secondary_device: str
    peak_time_range: str
    primary_from_state: str
    primary_to_state: str
    highest_payment_done: float
    second_highest_payment_done: float
    primary_merchant_id: str
    primary_merchant_category: str
    total_transactions: int
    
    # ========== Merchant Fields ==========
    merchant_name: str
    mcc_code: str
    mcc_description: str
    is_online_only: bool
    settlement_period_days: int
    merchant_active_since: str
