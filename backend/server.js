// server.js
const express = require('express');
const mongoose = require('mongoose');
const chokidar = require('chokidar');
const cors = require('cors');
const User = require('./User');
const path = require('path');
const fs = require('fs').promises;
const fsSync = require('fs');
const csv = require('csv-parser');
const PORT = 5001;
const mergeFraudData = require('./mergeFraudData.js');

const JSON_DATA_DIR = path.join(__dirname, 'data');
// Path to audit log file
const AUDIT_LOG_PATH = path.join(JSON_DATA_DIR, 'analyst_decisions.json');

const app = express();

// ---- Middleware ----
app.use(express.json());

// Enable CORS for your React app
app.use(
  cors({
    origin: 'http://localhost:3000',
  })
);

// ---- Ensure data directory exists ----
const ensureDataDir = async () => {
  try {
    await fs.mkdir(JSON_DATA_DIR, { recursive: true });
    console.log('📁 Data directory ready');
    
    // Create empty audit log if it doesn't exist
    try {
      await fs.access(AUDIT_LOG_PATH);
    } catch {
      await fs.writeFile(AUDIT_LOG_PATH, '[]');
      console.log('📄 Created analyst_decisions.json');
    }
  } catch (err) {
    console.error('Error creating data directory:', err);
  }
};

// Initialize on startup
ensureDataDir();

// ---- MongoDB connection ----
mongoose
  .connect('mongodb://127.0.0.1:27017/fraud_app')
  .then(() => console.log('✅ MongoDB Connected to Server'))
  .catch((err) => console.error('❌ Database Error:', err));

// ---- CSV in‑memory cache ----
let transactionsCache = [];
let isProcessing = false;

const CSV_FILE_PATH = path.join(__dirname, 'data', 'transactions.csv');

// Load CSV into memory (once, then cached)
function loadCsvToCache() {
  return new Promise((resolve, reject) => {
    if (isProcessing) return resolve(); // avoid overlapping loads

    isProcessing = true;
    const rows = [];

    fsSync.createReadStream(CSV_FILE_PATH)
      .pipe(csv())
      .on('data', (row) => {
        rows.push({
          account_id: row.account_id,
          account_type: row.account_type,
          transaction_id: row.transaction_id,
          transaction_time: row.transaction_time,
          transaction_amount: Number(row.transaction_amount),
          mode_of_payment: row.mode_of_payment,
          from_location: row.from_location,
          to_location: row.to_location,
          currency: row.currency,
          payment_route: row.payment_route,
          merchant_id: row.merchant_id,
          merchant_category: row.merchant_category,
          fraud_label: row.fraud_label,
          pattern_type: row.pattern_type,
          dest_account_id: row.dest_account_id,
          status: row.status || 'approved', // fallback if CSV has no status
        });
        
        // Prevent unbounded memory growth (Cap at 50,000 items)
        if (rows.length > 50000) {
          rows.shift();
        }
      })
      .on('end', () => {
        transactionsCache = rows;
        console.log(`📊 CSV loaded and capped: ${rows.length} rows`);
        isProcessing = false;
        resolve();
      })
      .on('error', (err) => {
        console.error('Error reading CSV:', err);
        isProcessing = false;
        reject(err);
      });
  });
}

// ---- Routes ----

// Get user from MongoDB by user_id
app.get('/api/users/:id', async (req, res) => {
  try {
    const accountId = req.params.id;

    const user = await User.findOne({ user_id: accountId });

    console.log('User lookup result:', user);

    if (user) {
      res.json(user);
    } else {
      res.status(404).json({ message: 'User not found' });
    }
  } catch (error) {
    console.error('Error in /api/users/:id:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Get top N transactions for an account from CSV
app.get('/users/:accountId/transactions', async (req, res) => {
  try {
    const { accountId } = req.params;
    const limit = req.query.limit ? Number(req.query.limit) : 5;

    // Load CSV if cache empty
    if (transactionsCache.length === 0 && fsSync.existsSync(CSV_FILE_PATH)) {
      await loadCsvToCache();
    }

    // Filter rows for this user
    const userRows = transactionsCache.filter(
      (t) => t.account_id === accountId
    );

    console.log(`Transactions for ${accountId}:`, userRows.length);

    // Take last N rows
    const limitedRows = userRows.slice(-limit);

    res.json(limitedRows);
  } catch (error) {
    console.error('Error in /users/:accountId/transactions:', error);
    res.status(500).json({ error: 'Unable to fetch user transactions' });
  }
});

// Watch JSON files for changes
chokidar
  .watch([
    path.join(JSON_DATA_DIR, 'fraud_transactions.json'),
    path.join(JSON_DATA_DIR, 'fraud_report.json'),
  ], {
    ignoreInitial: true, // don't fire on startup
  })
  .on('change', async (filePath) => {
    console.log('📂 JSON file changed:', filePath);
    try {
      await mergeFraudData(); // call the function directly
      console.log('✅ JSON merge completed');
    } catch (err) {
      console.error('❌ Error while merging JSON:', err);
    }
  })
  .on('error', (err) => {
    console.error('JSON watcher error:', err);
  });

// POST /api/transactions/:transactionId/decision
app.post('/api/transactions/:transactionId/decision', async (req, res) => {
  try {
    const { transactionId } = req.params;
    const { decision, analyst_notes, analyst_name } = req.body;

    console.log('📝 Received decision request:', { transactionId, decision, analyst_notes });

    // Validate input
    if (!['approved', 'blocked'].includes(decision)) {
      console.error('❌ Invalid decision:', decision);
      return res.status(400).json({ error: 'Invalid decision. Must be approved or blocked.' });
    }

    // Load existing audit log
    let auditLog = [];
    try {
      const data = await fs.readFile(AUDIT_LOG_PATH, 'utf-8');
      auditLog = JSON.parse(data);
      console.log(`📋 Loaded ${auditLog.length} existing audit entries`);
    } catch (err) {
      console.log('📄 Creating new audit log file');
      auditLog = [];
    }

    const fraudReportsPath = path.join(__dirname, '../frontend/public/fraud_reports.json');
    
    let fraudReports;
    try {
      const data = await fs.readFile(fraudReportsPath, 'utf-8');
      fraudReports = JSON.parse(data);
    } catch (err) {
      console.error('❌ Error reading fraud_reports.json:', err);
      return res.status(500).json({ error: 'Could not load fraud reports' });
    }

    const report = fraudReports[transactionId];

    if (!report) {
      console.error('❌ Transaction not found:', transactionId);
      return res.status(404).json({ error: 'Transaction not found in fraud reports' });
    }

    console.log('✅ Found transaction report');

    // Create audit entry
    const auditEntry = {
      transaction_id: transactionId,
      account_id: report.transaction.user_id,
      transaction_time: report.transaction.timestamp,
      transaction_amount: report.transaction.amount,
      mode_of_payment: 'Wallet',
      from_location: report.transaction.location,
      to_location: report.transaction.location,
      currency: report.transaction.currency,
      payment_route: 'P2P',
      merchant_id: report.transaction.merchant_id || 'nan',
      merchant_category: report.transaction.merchant,
      predicted_label: 1,
      final_score: report.risk_assessment.fraud_probability,
      
      // Analyst decision fields
      analyst_decision: decision,
      analyst_name: analyst_name || 'Fraud Analyst',
      analyst_notes: analyst_notes || '',
      decision_timestamp: new Date().toISOString(),
      original_risk_level: report.risk_assessment.risk_level
    };

    // Add to audit log
    auditLog.push(auditEntry);

    // Save audit log
    await fs.writeFile(AUDIT_LOG_PATH, JSON.stringify(auditLog, null, 2));

    console.log('✅ Decision saved to audit log');

    res.json({
      success: true,
      message: `Transaction ${decision} successfully`,
      audit_entry: auditEntry
    });

  } catch (error) {
    console.error('❌ Error processing decision:', error);
    res.status(500).json({ error: 'Server error processing decision', details: error.message });
  }
});

// GET /api/analyst-decisions (optional: view all decisions)
app.get('/api/analyst-decisions', async (req, res) => {
  try {
    const data = await fs.readFile(AUDIT_LOG_PATH, 'utf-8');
    const decisions = JSON.parse(data);
    res.json(decisions);
  } catch (error) {
    res.json([]); // Return empty array if file doesn't exist
  }
});

// ---- Start server ----
app.listen(PORT, () => console.log(`🚀 Server running on port ${PORT}`));
