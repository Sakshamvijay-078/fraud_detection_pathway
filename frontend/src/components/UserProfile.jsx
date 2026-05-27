import React from 'react';
import { motion } from 'framer-motion';
import { 
  User, MapPin, Calendar, Smartphone, TrendingUp, 
  CreditCard, ShoppingBag, AlertCircle 
} from 'lucide-react';
import { formatCurrency, formatNumber, formatDateTime, calculateDeviation } from '../utils/helpers';
import './UserProfile.css';

const safeNumber = (value, fallback = 0) =>
  typeof value === 'number' && !Number.isNaN(value) ? value : fallback;

const safeString = (value, fallback = '-') =>
  value !== undefined && value !== null && value !== '' ? value : fallback;

const UserProfile = ({ userData, transactions }) => {
  const txns = Array.isArray(transactions) ? transactions : [];
  const recentTransactions = txns.slice(0, 5);

  const infoCards = [
    { icon: <User size={20} />, label: 'Age', value: safeString(userData.age) },
    { 
      icon: <MapPin size={20} />, 
      label: 'Location', 
      value: `${safeString(userData.city)}, ${safeString(userData.state)}`
    },
    { 
      icon: <Calendar size={20} />, 
      label: 'Account Since', 
      value: safeString(formatDateTime(userData.account_open_since).split(',')[0])
    },
    { 
      icon: <Smartphone size={20} />, 
      label: 'Primary Device', 
      value: safeString(userData.primary_device)
    },
  ];

  const behaviorMetrics = [
    { 
      label: 'Velocity (Hourly)', 
      value: `${safeNumber(userData.velocity_transaction_per_hour)} txns/hr`,
      icon: <TrendingUp size={20} />
    },
    { 
      label: 'Velocity (Daily)', 
      value: `${safeNumber(userData.velocity_transaction_per_24h)} txns/day`,
      icon: <TrendingUp size={20} />
    },
    { 
      label: 'Avg Transaction', 
      value: formatCurrency(safeNumber(userData.avg_transaction_amount)),
      icon: <CreditCard size={20} />
    },
    { 
      label: 'Total Transactions', 
      value: formatNumber(safeNumber(userData.total_transactions)),
      icon: <ShoppingBag size={20} />
    },
  ];

  const riskIndicators = [
    { 
      label: 'Highest Payment', 
      value: formatCurrency(safeNumber(userData.highest_payment_done)),
      deviation: calculateDeviation(
        safeNumber(userData.highest_payment_done),
        safeNumber(userData.avg_transaction_amount)
      )
    },
    { 
      label: 'Primary Merchant', 
      value: safeString(userData.primary_merchant_category),
      id: safeString(userData.primary_merchant_id, null)
    },
    { 
      label: 'Primary Route', 
      value: `${safeString(userData.primary_from_state)} → ${safeString(userData.primary_to_state)}`
    },
    { 
      label: 'Peak Time', 
      value: safeString(userData.peak_time_range)
    },
  ];

  return (
    <motion.div
      className="user-profile"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <div className="profile-header card">
        <div className="profile-avatar">
          <User size={48} />
        </div>
        <div className="profile-info">
          <h3>Account: {safeString(userData.account_id || userData.user_id)}</h3>
          <p>
            {safeString(userData.city)}, {safeString(userData.state)}, {safeString(userData.country)}
          </p>
        </div>
      </div>

      <div className="profile-grid">
        <div className="profile-section card">
          <h4>Basic Information</h4>
          <div className="info-grid">
            {infoCards.map((item, index) => (
              <div key={index} className="info-item">
                <div className="info-icon">{item.icon}</div>
                <div className="info-content">
                  <div className="info-label">{item.label}</div>
                  <div className="info-value">{item.value}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="profile-section card">
          <h4>Behavior Metrics</h4>
          <div className="metrics-list">
            {behaviorMetrics.map((metric, index) => (
              <div key={index} className="metric-item">
                <div className="metric-icon">{metric.icon}</div>
                <div className="metric-content">
                  <div className="metric-label">{metric.label}</div>
                  <div className="metric-value">{metric.value}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="profile-section card full-width">
          <h4>Recent Transactions ({txns.length})</h4>
          <div className="transactions-table">
            <table>
              <thead>
                <tr>
                  <th>Transaction ID</th>
                  <th>Time</th>
                  <th>Amount</th>
                  <th>Location</th>
                  <th>Category</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recentTransactions.map((txn) => (
                  <tr key={txn.transaction_id}>
                    <td className="txn-id">{txn.transaction_id}</td>
                    <td>{formatDateTime(txn.transaction_time)}</td>
                    <td className="txn-amount">
                      {formatCurrency(safeNumber(txn.transaction_amount))}
                    </td>
                    <td>{txn.from_location}</td>
                    <td>{txn.merchant_category}</td>
                    <td>
                      <span className={`status-badge ${txn.status}`}>
                        {txn.status}
                      </span>
                    </td>
                  </tr>
                ))}
                {recentTransactions.length === 0 && (
                  <tr>
                    <td colSpan={6} style={{ textAlign: 'center', padding: '12px' }}>
                      No transactions found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </motion.div>
  );
};

export default UserProfile;
