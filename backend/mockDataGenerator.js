// mockDataGenerator.js
const fs = require('fs');
const path = require('path');

const dataDir = path.join(__dirname, 'data');

// JSON file paths
const txnFile = path.join(dataDir, 'fraud_transactions.json');
const reportFile = path.join(dataDir, 'fraud_report.json');

// Load JSON safely (or create empty array)
function loadJson(path) {
  if (!fs.existsSync(path)) return [];
  return JSON.parse(fs.readFileSync(path, 'utf-8'));
}

// Save JSON
function saveJson(path, data) {
  fs.writeFileSync(path, JSON.stringify(data, null, 2), 'utf-8');
}

// Utility random pick
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

// Mock value pools
const cities = [
  "Mumbai, Maharashtra, India",
  "Pune, Maharashtra, India",
  "Bangalore, Karnataka, India",
  "Dubai, UAE",
  "Delhi, India",
];
const merchants = ["MER_123", "MER_456", "MER_789", "MER_999"];
const categories = ["Groceries", "Electronics", "Jewelry", "Travel", "Dining"];
const paymentModes = ["UPI", "Credit Card", "Debit Card", "NetBanking"];
const currencyList = ["INR", "USD"];

let txnCounter = 1000;

// Generate ONE mock transaction object
function generateTransaction() {
  const id = `TXN_${txnCounter++}`;
  return {
    transaction_id: id,
    account_id: "USR_001",
    transaction_time: new Date().toISOString(),
    transaction_amount: +(Math.random() * 50000).toFixed(2),
    mode_of_payment: pick(paymentModes),
    from_location: pick(cities),
    to_location: pick(cities),
    currency: pick(currencyList),
    payment_route: "P2M",
    merchant_id: pick(merchants),
    merchant_category: pick(categories),
    predicted_label: 1,
    final_score: +(Math.random()).toFixed(2),
  };
}

// Generate 8 deviation objects for a single transaction
function generateDeviations(transactionId) {
  const attributes = [
    "transaction_amount",
    "merchant_category",
    "to_location",
    "currency",
    "merchant_id",
    "from_location",
    "mode_of_payment",
    "payment_route"
  ];

  return attributes.map((attr) => ({
    transaction_id: transactionId,
    user_id: "USR_001",
    attribute_name: attr,
    attribute_type: "categorical",
    current_value: "mock_value",
    historical_avg: "mock_avg",
    historical_std: "mock_std",
    deviation_type: "AVF",
    deviation_score: +(Math.random()).toFixed(2),
    deviation_amount: "Mock deviation",
    deviation_percent: +(Math.random() * 100).toFixed(2),
    threshold: 0.05,
    threshold_exceeded: Math.random() > 0.5 ? "Yes" : "No",
    severity: Math.random() > 0.5 ? "CRITICAL" : "NORMAL",
  }));
}

// MAIN LOOP — generates 3 new transactions every 5 seconds
function startMockDataGeneration() {
  console.log("🚀 Mock data generator started...");

  setInterval(() => {
    console.log("⚙️ Generating 3 new transactions...");

    let transactions = loadJson(txnFile);
    let reports = loadJson(reportFile);

    for (let i = 0; i < 3; i++) {
      const txn = generateTransaction();
      transactions.push(txn);

      const deviations = generateDeviations(txn.transaction_id);
      reports.push(...deviations);
    }

    saveJson(txnFile, transactions);
    saveJson(reportFile, reports);

    console.log("✨ Added 3 transactions + 24 deviation rows");
  }, 5000);
}

// Start generator
startMockDataGeneration();
