import axios from 'axios';
import { API_CONFIG } from '../utils/constants';

const api = axios.create({
  baseURL: API_CONFIG.BASE_URL,
  timeout: API_CONFIG.TIMEOUT,
  headers: { 'Content-Type': 'application/json' }
});

// Local API for user search
const localApi = axios.create({
  baseURL: 'http://localhost:5001/api',
  headers: { 'Content-Type': 'application/json' }
});

// ============= LIVE METRICS =============
export const getLiveMetrics = async () => {
  try {
    const response = await api.get('/metrics/live');
    return response.data;
  } catch (error) {
    console.error('Error fetching metrics:', error);
    return {
      total_transactions_24h: Math.floor(Math.random() * 10000) + 50000,
      fraud_blocked_24h: Math.floor(Math.random() * 500) + 200,
      avg_latency_ms: Math.floor(Math.random() * 20) + 30,
      amount_protected_24h: Math.floor(Math.random() * 50000000) + 10000000,
      current_throughput: Math.floor(Math.random() * 1000) + 500
    };
  }
};

// ============= RECENT FRAUD TRANSACTIONS =============
export const getRecentFraudTransactions = async (limit = 10) => {
  try {
    const response = await axios.get('/fraud_reports.json');
    const reportsById = response.data;

    const txns = Object.values(reportsById).map(rep => {
      const tx = rep.transaction;
      const risk = rep.risk_assessment;

      const fraudScore = Math.round((risk.fraud_probability || 0) * 100);
      const riskLevel = (risk.risk_level || '').toUpperCase();
      const status = riskLevel === 'CRITICAL' ? 'blocked' : 'flagged';

      const summary = rep.analysis?.summary || '';
      const firstSentence = summary.split('.').shift() || '';
      const fraudReason =
        (firstSentence + (firstSentence && !firstSentence.endsWith('.') ? '.' : '')).slice(0, 120) ||
        'Anomalous transaction behavior detected';

      return {
        transaction_id: tx.id,
        account_id: tx.user_id || 'N/A',
        transaction_time: tx.timestamp,
        transaction_amount: tx.amount,
        from_location: tx.location,
        to_location: tx.location,
        mode_of_payment: 'Wallet',
        merchant_category: tx.merchant,
        status,
        fraud_score: fraudScore,
        latency_ms: 26,
        fraud_reason: fraudReason
      };
    });

    txns.sort((a, b) => new Date(b.transaction_time) - new Date(a.transaction_time));
    return txns;
  } catch (error) {
    console.error('Error fetching fraud transactions from fraud_reports.json:', error);
    return generateMockFraudTransactions(limit);
  }
};

// ============= TRANSACTION STREAM =============
export const getTransactionStream = async (limit = 50) => {
  try {
    const response = await api.get(`/transactions/stream?limit=${limit}`);
    return response.data;
  } catch (error) {
    console.error('Error fetching transaction stream:', error);
    return generateMockTransactions(limit);
  }
};

// ============= USER SEARCH =============
export const searchUser = async (accountId) => {
  try {
    const response = await localApi.get(`/users/${accountId}`);
    return response.data;
  } catch (error) {
    console.error('Error searching user:', error);
    if (error.response && error.response.status === 404) {
      return null;
    }
    return null;
  }
};

// ============= USER TRANSACTIONS =============
export const getUserTransactions = async (accountId, limit = 5) => {
  try {
    const response = await axios.get(
      `http://localhost:5001/users/${accountId}/transactions?limit=${limit}`
    );
    return response.data || [];
  } catch (error) {
    console.error('Error fetching user transactions:', error);
    return [];
  }
};

// ============= TRANSACTION DETAILS =============
export const getTransactionDetails = async (transactionId) => {
  try {
    const response = await api.get(`/transactions/${transactionId}`);
    return response.data;
  } catch (error) {
    console.error('Error fetching transaction details:', error);
    return null;
  }
};

// ============= AI FRAUD REPORT =============
export const getAIFraudReport = async (transactionId) => {
  try {
    const response = await axios.get('/fraud_reports.json');
    const reportsById = response.data;
    const rep = reportsById[transactionId];

    if (!rep) {
      console.warn('No report found for tx:', transactionId);
      return generateMockAIReport(transactionId);
    }

    const risk = rep.risk_assessment;
    const analysis = rep.analysis || {};

    const fraudScore = Math.round((risk.fraud_probability || 0) * 100);
    const riskLevel = fraudScore >= 70 ? 'HIGH' : fraudScore >= 40 ? 'MEDIUM' : 'LOW';

    const deviationScore =
      (analysis.alerts_triggered?.critical || 0) * 20 +
      (analysis.alerts_triggered?.high || 0) * 10;

    return {
      transaction_id: transactionId,
      risk_score: fraudScore,
      risk_level: riskLevel,
      ml_model_score: risk.risk_score,
      rule_based_score: risk.risk_score,
      deviation_score: deviationScore,
      ai_explanation: analysis.summary || 'No analysis summary available.',
      features_analyzed: (analysis.key_deviations || []).map(d => d.factor),
      processing_time_ms: 26,
      timestamp: rep.generated_at
    };
  } catch (error) {
    console.error('Error fetching AI report from fraud_reports.json:', error);
    return generateMockAIReport(transactionId);
  }
};

// ============= UPDATE TRANSACTION STATUS =============

// ============= UPDATE TRANSACTION STATUS =============
export const updateTransactionStatus = async (transactionId, decision, notes = '') => {
  try {
    const response = await axios.post(
      `http://localhost:5001/api/transactions/${transactionId}/decision`,
      {
        decision: decision,
        analyst_notes: notes,
        analyst_name: 'Fraud Analyst'
      }
    );
    return response.data;
  } catch (error) {
    console.error('Error updating transaction:', error);
    throw error;
  }
};

// ============= GET ANALYST DECISIONS =============
export const getAnalystDecisions = async () => {
  try {
    const response = await axios.get('http://localhost:5001/api/analyst-decisions');
    return response.data;
  } catch (error) {
    console.error('Error fetching analyst decisions:', error);
    return [];
  }
};

// ============= MOCK DATA GENERATORS =============
const generateMockTransactions = (count, accountId = null) => {
  const modes = ['UPI', 'Card', 'Net Banking', 'Wallet'];
  const statuses = ['approved', 'flagged', 'blocked', 'pending'];
  const locations = ['Mumbai, MH', 'Delhi, DL', 'Bangalore, KA', 'Hyderabad, TG', 'Chennai, TN'];
  const categories = ['Shopping', 'Food', 'Travel', 'Bills', 'Transfer'];
  
  return Array.from({ length: count }, (_, i) => ({
    account_id: accountId || `ACC${Math.floor(Math.random() * 10000)}`,
    account_type: Math.random() > 0.5 ? 'Savings' : 'Current',
    transaction_id: `TXN${Date.now()}-${i}`,
    transaction_time: new Date(Date.now() - Math.random() * 86400000).toISOString(),
    transaction_amount: Math.floor(Math.random() * 50000) + 100,
    mode_of_payment: modes[Math.floor(Math.random() * modes.length)],
    from_location: locations[Math.floor(Math.random() * locations.length)],
    to_location: locations[Math.floor(Math.random() * locations.length)],
    currency: 'INR',
    payment_route: Math.random() > 0.5 ? 'Direct' : 'Gateway',
    merchant_id: `MER${Math.floor(Math.random() * 1000)}`,
    merchant_category: categories[Math.floor(Math.random() * categories.length)],
    dest_account_id: `ACC${Math.floor(Math.random() * 10000)}`,
    status: statuses[Math.floor(Math.random() * statuses.length)],
    fraud_score: Math.floor(Math.random() * 100),
    latency_ms: Math.floor(Math.random() * 30) + 25
  }));
};

const generateMockFraudTransactions = (count) => {
  const txns = generateMockTransactions(count);
  return txns.map(txn => ({
    ...txn,
    status: ['flagged', 'blocked'][Math.floor(Math.random() * 2)],
    fraud_score: Math.floor(Math.random() * 40) + 60,
    fraud_reason: [
      'Unusual location detected',
      'High transaction velocity',
      'Amount exceeds baseline',
      'Device mismatch',
      'Suspicious merchant'
    ][Math.floor(Math.random() * 5)]
  }));
};

const generateMockAIReport = (transactionId) => {
  const riskScore = Math.floor(Math.random() * 100);
  const riskLevel = riskScore >= 70 ? 'HIGH' : riskScore >= 40 ? 'MEDIUM' : 'LOW';
  
  return {
    transaction_id: transactionId,
    risk_score: riskScore,
    risk_level: riskLevel,
    ml_model_score: riskScore + (Math.random() * 10 - 5),
    rule_based_score: riskScore + (Math.random() * 10 - 5),
    deviation_score: Math.floor(Math.random() * 100),
    ai_explanation: `**Fraud Analysis Report**\n\n**Risk Level: ${riskLevel}**\n\nThis transaction has been analyzed through our multi-layered detection system.`,
    features_analyzed: ['Transaction Amount', 'Geographic Location', 'Transaction Velocity'],
    processing_time_ms: Math.floor(Math.random() * 20) + 30,
    timestamp: new Date().toISOString()
  };
};

export default api;
