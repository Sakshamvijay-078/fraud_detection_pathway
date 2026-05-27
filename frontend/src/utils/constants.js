// API Configuration
export const API_CONFIG = {
  BASE_URL: process.env.REACT_APP_PATHWAY_URL || 'http://localhost:8080',
  WS_URL: process.env.REACT_APP_PATHWAY_WS || 'ws://localhost:8080/ws',
  TIMEOUT: 10000
};

// Transaction Schema (Kept consistent with Mock Data/Stream)
export const TRANSACTION_SCHEMA = {
  account_id: 'string',
  account_type: 'string',
  transaction_id: 'string',
  transaction_time: 'timestamp',
  transaction_amount: 'number',
  mode_of_payment: 'string',
  from_location: 'string',
  to_location: 'string',
  currency: 'string',
  payment_route: 'string',
  merchant_id: 'string',
  merchant_category: 'string',
  dest_account_id: 'string'
};

// ✅ UPDATED: User Schema matches users_table.csv columns exactly
export const USER_SCHEMA = {
  user_id: 'string',                 // Was account_id
  age: 'number',
  city: 'string',
  state: 'string',
  country: 'string',
  primary_device: 'string',
  secondary_device: 'string',        // New from CSV
  avg_amount_per_day: 'number',      // Was avg_transaction_amount
  velocity_of_transaction: 'number', // Was velocity_transaction_per_24h
  highest_payment: 'number',         // Was highest_payment_done
  account_age_months: 'number',      // New from CSV
  account_open_since: 'date'
};

// Status Colors
export const STATUS_COLORS = {
  approved: '#10b981',
  flagged: '#f59e0b',
  blocked: '#ef4444',
  pending: '#6366f1'
};

// Fraud Categories
export const FRAUD_CATEGORIES = {
  ACCOUNT_TAKEOVER: 'Account Takeover',
  CARD_TESTING: 'Card Testing',
  SYNTHETIC_IDENTITY: 'Synthetic Identity',
  PAYMENT_FRAUD: 'Payment Fraud',
  MONEY_LAUNDERING: 'Money Laundering',
  MERCHANT_FRAUD: 'Merchant Fraud'
};

// Architecture Flow
export const ARCHITECTURE_FLOW = [
  {
    id: 'ingestion',
    name: 'Data Ingestion',
    color: '#00d4ff',
    components: ['Transaction Stream', 'User Past Data', 'Fraud List']
  },
  {
    id: 'aggregation',
    name: 'Meta Data Aggregator',
    color: '#ffeb3b',
    components: ['Feature Extraction', 'Data Enrichment']
  },
  {
    id: 'transformation',
    name: 'Transformation',
    color: '#ff9800',
    components: ['Feature Engineering', 'Normalization']
  },
  {
    id: 'detection',
    name: 'Fraud Detection',
    color: '#00ff00',
    components: ['Rule-Based Model', 'ML Model (Continuous Learning)']
  },
  {
    id: 'behavior',
    name: 'User Behavior Analysis',
    color: '#ff1493',
    components: ['User Activity Summary', 'Outlier Deviation Calculator']
  },
  {
    id: 'llm',
    name: 'LLM Report Generation',
    color: '#6495ed',
    components: ['AI Analysis', 'Report Creation']
  },
  {
    id: 'dashboard',
    name: 'Dashboard Display',
    color: '#ff8c00',
    components: ['Human-in-Loop', 'Decision Making']
  }
];

export const REFRESH_INTERVALS = {
  METRICS: 2000,
  TRANSACTIONS: 1000,
  USER_DATA: 5000
};