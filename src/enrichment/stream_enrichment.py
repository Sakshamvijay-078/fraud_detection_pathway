"""
Stream Enrichment Module - FINAL VERSION
Enriches transaction streams with user and merchant data
"""
import pathway as pw
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StreamEnrichment:
    """Stream enrichment - joins transactions with user and merchant data"""
    
    @classmethod
    def enrich_with_user_data(cls, transactions: pw.Table, user_data: pw.Table) -> pw.Table:
        """Enrich transactions with user past data"""
        logger.info("Enriching transactions with user data...")
        
        # LEFT JOIN on account_id 
        enriched = transactions.join(
            user_data,
            transactions.account_id == user_data.account_id,
            how=pw.JoinMode.LEFT
        ).select(
            # Transaction fields 
            pw.left.account_id,
            pw.left.account_type,
            pw.left.transaction_id,
            pw.left.transaction_time,
            pw.left.transaction_amount,
            pw.left.mode_of_payment,
            pw.left.from_location,
            pw.left.to_location,
            pw.left.currency,
            pw.left.payment_route,
            pw.left.merchant_id,
            pw.left.merchant_category,
            pw.left.dest_account_id,
            pw.left.ingestion_timestamp,
            
            # User fields 
            user_age=pw.right.age,
            user_city=pw.right.city,
            user_state=pw.right.state,
            user_country=pw.right.country,
            account_open_since=pw.right.account_open_since,
            velocity_transaction_per_hour=pw.right.velocity_transaction_per_hour,
            velocity_transaction_per_24h=pw.right.velocity_transaction_per_24h,
            avg_transaction_amount=pw.right.avg_transaction_amount,
            primary_device=pw.right.primary_device,
            secondary_device=pw.right.secondary_device,
            peak_time_range=pw.right.peak_time_range,
            primary_from_state=pw.right.primary_from_state,
            primary_to_state=pw.right.primary_to_state,
            highest_payment_done=pw.right.highest_payment_done,
            second_highest_payment_done=pw.right.second_highest_payment_done,
            primary_merchant_id=pw.right.primary_merchant_id,
            primary_merchant_category=pw.right.primary_merchant_category,
            total_transactions=pw.right.total_transactions,
        )
        
        logger.info("✓ User data enrichment completed")
        return enriched
    
    @classmethod
    def enrich_with_merchant_data(cls, transactions: pw.Table, merchant_data: pw.Table) -> pw.Table:
        """Enrich transactions with merchant data"""
        logger.info("Enriching transactions with merchant data...")
        
        # LEFT JOIN on merchant_id 
        enriched = transactions.join(
            merchant_data,
            transactions.merchant_id == merchant_data.merchant_id,
            how=pw.JoinMode.LEFT
        ).select(
            # All transaction fields
            pw.left.account_id,
            pw.left.account_type,
            pw.left.transaction_id,
            pw.left.transaction_time,
            pw.left.transaction_amount,
            pw.left.mode_of_payment,
            pw.left.from_location,
            pw.left.to_location,
            pw.left.currency,
            pw.left.payment_route,
            pw.left.merchant_id,
            pw.left.merchant_category,
            pw.left.dest_account_id,
            pw.left.ingestion_timestamp,
            
            # All user fields
            pw.left.user_age,
            pw.left.user_city,
            pw.left.user_state,
            pw.left.user_country,
            pw.left.account_open_since,
            pw.left.velocity_transaction_per_hour,
            pw.left.velocity_transaction_per_24h,
            pw.left.avg_transaction_amount,
            pw.left.primary_device,
            pw.left.secondary_device,
            pw.left.peak_time_range,
            pw.left.primary_from_state,
            pw.left.primary_to_state,
            pw.left.highest_payment_done,
            pw.left.second_highest_payment_done,
            pw.left.primary_merchant_id,
            pw.left.primary_merchant_category,
            pw.left.total_transactions,
            
            # Merchant fields 
            merchant_name=pw.right.merchant_name,
            mcc_code=pw.right.mcc_code,
            mcc_description=pw.right.mcc_description,
            is_online_only=pw.right.is_online_only,
            settlement_period_days=pw.right.settlement_period_days,
            merchant_active_since=pw.right.active_since,
        )
        
        logger.info("✓ Merchant data enrichment completed")
        return enriched
    
    @classmethod
    def enrich_transactions(
        cls,
        transactions: pw.Table,
        user_data: pw.Table,
        merchant_data: pw.Table
    ) -> pw.Table:
        """Main enrichment method"""
        logger.info("Starting transaction enrichment pipeline...")
        
        # Step 1: Enrich with user data
        with_user = cls.enrich_with_user_data(transactions, user_data)
        
        # Step 2: Enrich with merchant data
        fully_enriched = cls.enrich_with_merchant_data(with_user, merchant_data)
        
        logger.info("✓ Transaction enrichment pipeline completed")
        return fully_enriched
