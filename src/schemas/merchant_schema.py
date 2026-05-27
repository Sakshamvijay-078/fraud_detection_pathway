import pathway as pw


class MerchantSchema(pw.Schema):
    """Schema for merchant data"""
    merchant_id: str
    merchant_name: str
    mcc_code: str
    mcc_description: str
    is_online_only: bool
    settlement_period_days: int
    active_since: str
