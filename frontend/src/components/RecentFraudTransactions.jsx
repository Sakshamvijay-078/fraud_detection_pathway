import React, { useState, useEffect } from 'react';
import { AlertTriangle, XCircle, Clock, Pause, Play, ChevronRight } from 'lucide-react';
import { getRecentFraudTransactions } from '../api/pathwayAPI';
import { formatCurrency, formatRelativeTime, getRiskLevel } from '../utils/helpers';
import { REFRESH_INTERVALS } from '../utils/constants';

const RecentFraudTransactions = ({ onTransactionSelect, selectedId }) => {
  const [transactions, setTransactions] = useState([]);
  const [isPaused, setIsPaused] = useState(false);

  useEffect(() => {
    const fetchTransactions = async () => {
      const data = await getRecentFraudTransactions(20);
      setTransactions(data || []);

      if (!selectedId && data && data.length > 0) {
        if(onTransactionSelect) onTransactionSelect(data[0]);
      }
    };

    fetchTransactions();

    let interval;
    if (!isPaused) {
      interval = setInterval(fetchTransactions, REFRESH_INTERVALS.TRANSACTIONS);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isPaused, selectedId, onTransactionSelect]);

  return (
    <div className="flex flex-col h-full bg-card">
      <div className="flex p-3 border-b border-border items-center justify-between bg-muted/30">
        <span className="text-xs font-semibold uppercase text-muted-foreground tracking-wider">Live Feed</span>
        <button
          className={`flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-md transition-colors ${isPaused ? 'bg-secondary text-foreground' : 'bg-primary/10 text-primary hover:bg-primary/20'}`}
          onClick={() => setIsPaused(!isPaused)}
        >
          {isPaused ? <Play size={14} /> : <Pause size={14} />}
          {isPaused ? 'Resume' : 'Pause'}
        </button>
      </div>
      
      <div className="flex-1 overflow-y-auto overflow-x-hidden p-2 space-y-2">
        {transactions.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-muted-foreground py-8">
            <AlertTriangle className="w-8 h-8 mb-2 opacity-50" />
            <p className="text-sm">No recent alerts</p>
          </div>
        ) : (
          transactions.map((txn) => {
            const riskInfo = getRiskLevel(txn.fraud_score);
            const isSelected = selectedId === txn.transaction_id;

            return (
              <div
                key={txn.transaction_id}
                onClick={() => onTransactionSelect(txn)}
                className={`group cursor-pointer rounded-lg border p-3 transition-all duration-200 ${
                  isSelected 
                    ? 'border-primary bg-primary/5 shadow-sm' 
                    : 'border-border hover:border-primary/50 hover:bg-secondary/50'
                }`}
              >
                <div className="flex justify-between items-start mb-2">
                  <div className="flex items-center gap-2">
                    {txn.status === 'blocked' ? (
                      <XCircle size={16} className="text-destructive" />
                    ) : (
                      <AlertTriangle size={16} className="text-orange-500" />
                    )}
                    <span className="text-sm font-semibold truncate max-w-[120px]">{txn.transaction_id}</span>
                  </div>
                  <div className="flex items-center gap-1 text-xs text-muted-foreground">
                    <Clock size={12} />
                    {formatRelativeTime(txn.transaction_time)}
                  </div>
                </div>

                <div className="flex justify-between items-end mt-3">
                  <div className="flex flex-col">
                    <span className="text-lg font-bold leading-none">{formatCurrency(txn.transaction_amount)}</span>
                    <span className="text-xs text-muted-foreground mt-1 truncate max-w-[150px]">{txn.merchant_category}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="flex flex-col items-end">
                      <span className="text-xs font-medium" style={{ color: riskInfo.color }}>
                        {txn.fraud_score}% Risk
                      </span>
                    </div>
                    <ChevronRight size={16} className={`transition-transform ${isSelected ? 'text-primary translate-x-1' : 'text-muted-foreground group-hover:translate-x-1'}`} />
                  </div>
                </div>
                
                {/* Mini progress bar */}
                <div className="w-full h-1 bg-secondary rounded-full mt-3 overflow-hidden">
                  <div 
                    className="h-full transition-all duration-500" 
                    style={{ width: `${txn.fraud_score}%`, backgroundColor: riskInfo.color }}
                  />
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

export default RecentFraudTransactions;
