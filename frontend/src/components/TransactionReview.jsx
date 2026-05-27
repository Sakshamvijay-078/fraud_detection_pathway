import React, { useState, useEffect } from 'react';
import { CheckCircle, XCircle, AlertTriangle, Loader2, Info, MapPin, CreditCard, Clock } from 'lucide-react';
import { getAIFraudReport, updateTransactionStatus } from '../api/pathwayAPI';
import { formatCurrency, formatDateTime, getRiskLevel } from '../utils/helpers';

const TransactionReview = ({ transaction, onDecision }) => {
  const [aiReport, setAiReport] = useState(null);
  const [loadingReport, setLoadingReport] = useState(false);
  const [notes, setNotes] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    if (!transaction) {
      setAiReport(null);
      return;
    }

    const fetchAIReport = async () => {
      setLoadingReport(true);
      try {
        const report = await getAIFraudReport(transaction.transaction_id);
        setAiReport(report);
      } catch (error) {
        console.error('Error fetching AI report:', error);
        setAiReport(null);
      } finally {
        setLoadingReport(false);
      }
    };

    fetchAIReport();
  }, [transaction?.transaction_id]);

  const handleAction = async (action) => {
    if (!transaction) return;
    setActionLoading(true);
    
    try {
      await updateTransactionStatus(transaction.transaction_id, action, notes);
      setNotes('');
      if(onDecision) onDecision(transaction.transaction_id);
    } catch (error) {
      alert('Failed to update transaction.');
      console.error('Update error:', error);
    } finally {
      setActionLoading(false);
    }
  };

  if (!transaction) return null;

  const riskInfo = getRiskLevel(transaction.fraud_score);

  return (
    <div className="flex flex-col h-full bg-card overflow-y-auto">
      {/* Header */}
      <div className="flex justify-between items-start p-6 border-b border-border">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Transaction Details</h2>
          <p className="text-muted-foreground text-sm flex items-center gap-2 mt-1">
            <span className="font-mono bg-secondary px-2 py-0.5 rounded text-xs">{transaction.transaction_id}</span>
            • {formatDateTime(transaction.transaction_time)}
          </p>
        </div>
        <div className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
          transaction.status === 'blocked' ? 'bg-destructive/10 text-destructive' : 'bg-orange-500/10 text-orange-500'
        }`}>
          {transaction.status}
        </div>
      </div>

      <div className="p-6 space-y-8">
        
        {/* Key Metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="p-4 rounded-xl border border-border bg-secondary/30">
            <p className="text-sm text-muted-foreground font-medium">Amount</p>
            <p className="text-2xl font-bold mt-1">{formatCurrency(transaction.transaction_amount)}</p>
          </div>
          <div className="p-4 rounded-xl border border-border bg-secondary/30">
            <p className="text-sm text-muted-foreground font-medium">Risk Score</p>
            <p className="text-2xl font-bold mt-1" style={{ color: riskInfo.color }}>{transaction.fraud_score}%</p>
          </div>
          <div className="p-4 rounded-xl border border-border bg-secondary/30">
            <p className="text-sm text-muted-foreground font-medium">Account ID</p>
            <p className="text-lg font-bold mt-2 truncate font-mono text-sm">{transaction.account_id}</p>
          </div>
          <div className="p-4 rounded-xl border border-border bg-secondary/30">
            <p className="text-sm text-muted-foreground font-medium">Category</p>
            <p className="text-lg font-bold mt-2 truncate text-sm">{transaction.merchant_category}</p>
          </div>
        </div>

        {/* AI Report Section */}
        <div className="rounded-xl border border-border overflow-hidden">
          <div className="bg-secondary/50 px-4 py-3 border-b border-border flex items-center justify-between">
            <h3 className="font-semibold flex items-center gap-2">
              <span className="bg-primary text-primary-foreground w-6 h-6 flex items-center justify-center rounded text-xs font-bold">AI</span>
              Automated Analysis
            </h3>
            {loadingReport && <Loader2 size={16} className="animate-spin text-muted-foreground" />}
          </div>
          <div className="p-4 bg-card">
            {loadingReport ? (
              <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
                <Loader2 size={32} className="animate-spin mb-4 opacity-50" />
                <p className="text-sm">Generating natural language report...</p>
              </div>
            ) : aiReport ? (
              <div className="space-y-4">
                <p className="text-foreground text-sm leading-relaxed border-l-2 border-primary pl-4 py-1 italic">
                  "{aiReport.ai_explanation || aiReport.analysis?.summary}"
                </p>
                <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
                  <div className="flex flex-col gap-1">
                    <span className="text-muted-foreground">ML Confidence</span>
                    <span className="font-medium">{aiReport.risk_assessment?.confidence || 'HIGH'}</span>
                  </div>
                  <div className="flex flex-col gap-1">
                    <span className="text-muted-foreground">Recommended Action</span>
                    <span className="font-medium">{aiReport.recommendations?.immediate_action || 'Review required'}</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-2 text-muted-foreground text-sm">
                <Info size={16} /> No extended AI analysis available for this alert.
              </div>
            )}
          </div>
        </div>

        {/* Action Panel */}
        <div>
          <h3 className="font-semibold mb-3">Analyst Decision</h3>
          <textarea
            className="w-full min-h-[100px] p-3 rounded-lg border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-y text-sm transition-all"
            placeholder="Enter reason for approval or block..."
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
          <div className="flex gap-3 mt-4">
            <button
              onClick={() => handleAction('approved')}
              disabled={actionLoading}
              className="flex-1 flex items-center justify-center gap-2 bg-secondary hover:bg-secondary/80 text-foreground py-2.5 rounded-lg font-medium transition-colors disabled:opacity-50"
            >
              <CheckCircle size={18} />
              Approve (Safe)
            </button>
            <button
              onClick={() => handleAction('blocked')}
              disabled={actionLoading}
              className="flex-1 flex items-center justify-center gap-2 bg-destructive hover:bg-destructive/90 text-destructive-foreground py-2.5 rounded-lg font-medium transition-colors disabled:opacity-50"
            >
              <XCircle size={18} />
              Block Transaction
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TransactionReview;
