""""Schema for user historical data"""


import pathway as pw


class UserPastDataSchema(pw.Schema):
    account_id: str
    age: int
    city: str
    state: str
    country: str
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
