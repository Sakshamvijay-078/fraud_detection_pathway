import { format, formatDistanceToNow } from 'date-fns';

// Format currency
export const formatCurrency = (amount, currency = '₹') => {
  if (amount >= 10000000) {
    return `${currency}${(amount / 10000000).toFixed(2)}Cr`;
  } else if (amount >= 100000) {
    return `${currency}${(amount / 100000).toFixed(2)}L`;
  } else if (amount >= 1000) {
    return `${currency}${(amount / 1000).toFixed(2)}K`;
  }
  return `${currency}${amount.toLocaleString('en-IN')}`;
};

// Format number
export const formatNumber = (num) => {
  return num.toLocaleString('en-IN');
};

// Format date/time
export const formatDateTime = (timestamp) => {
  try {
    const date = new Date(timestamp);
    return format(date, 'dd MMM yyyy, HH:mm:ss');
  } catch {
    return 'Invalid date';
  }
};

// Format relative time
export const formatRelativeTime = (timestamp) => {
  try {
    return formatDistanceToNow(new Date(timestamp), { addSuffix: true });
  } catch {
    return 'Unknown';
  }
};

// Get risk level
export const getRiskLevel = (score) => {
  if (score >= 70) return { level: 'HIGH', color: '#ef4444' };
  if (score >= 40) return { level: 'MEDIUM', color: '#f59e0b' };
  return { level: 'LOW', color: '#10b981' };
};

// Get status color
export const getStatusColor = (status) => {
  const colors = {
    approved: '#10b981',
    flagged: '#f59e0b',
    blocked: '#ef4444',
    pending: '#6366f1'
  };
  return colors[status] || '#6b7280';
};

// Calculate deviation percentage
export const calculateDeviation = (current, baseline) => {
  if (!baseline || baseline === 0) return 0;
  return (((current - baseline) / baseline) * 100).toFixed(2);
};

// Truncate text
export const truncateText = (text, maxLength = 50) => {
  if (!text || text.length <= maxLength) return text;
  return `${text.substring(0, maxLength)}...`;
};

// Generate transaction ID
export const generateTxnId = () => {
  return `TXN${Date.now()}${Math.random().toString(36).substr(2, 9).toUpperCase()}`;
};
