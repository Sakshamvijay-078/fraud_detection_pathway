import time
from typing import Dict, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class IngestionMetrics:
    """
    Tracks metrics for Part 1 - Stream Ingestion.
    """
    
    # Counters
    transactions_processed: int = 0
    enrichment_success: int = 0
    enrichment_failures: int = 0
    
    # Timing
    start_time: float = field(default_factory=time.time)
    last_update_time: float = field(default_factory=time.time)
    
    # Rates
    current_tps: float = 0.0
    average_tps: float = 0.0
    
    def update(self, count: int = 1) -> None:
        """Update metrics with new processed transactions"""
        self.transactions_processed += count
        current_time = time.time()
        
        # Calculate current TPS (transactions per second)
        time_diff = current_time - self.last_update_time
        if time_diff > 0:
            self.current_tps = count / time_diff
        
        # Calculate average TPS
        total_time = current_time - self.start_time
        if total_time > 0:
            self.average_tps = self.transactions_processed / total_time
        
        self.last_update_time = current_time
    
    def record_success(self) -> None:
        """Record successful enrichment"""
        self.enrichment_success += 1
    
    def record_failure(self) -> None:
        """Record failed enrichment"""
        self.enrichment_failures += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Get current metrics summary"""
        runtime = time.time() - self.start_time
        
        return {
            "runtime_seconds": round(runtime, 2),
            "transactions_processed": self.transactions_processed,
            "enrichment_success": self.enrichment_success,
            "enrichment_failures": self.enrichment_failures,
            "current_tps": round(self.current_tps, 2),
            "average_tps": round(self.average_tps, 2),
            "success_rate": round(
                (self.enrichment_success / max(self.transactions_processed, 1)) * 100, 2
            ),
            "timestamp": datetime.now().isoformat(),
        }
    
    def print_summary(self) -> None:
        """Print formatted metrics summary"""
        summary = self.get_summary()
        
        print("\n" + "="*60)
        print("PART 1 - STREAM INGESTION METRICS")
        print("="*60)
        print(f"Runtime:              {summary['runtime_seconds']}s")
        print(f"Transactions:         {summary['transactions_processed']}")
        print(f"Success:              {summary['enrichment_success']}")
        print(f"Failures:             {summary['enrichment_failures']}")
        print(f"Success Rate:         {summary['success_rate']}%")
        print(f"Current TPS:          {summary['current_tps']}")
        print(f"Average TPS:          {summary['average_tps']}")
        print("="*60 + "\n")
