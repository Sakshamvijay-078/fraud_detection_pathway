// mergeIncremental.js
const fs = require('fs');
const path = require('path');

// Utility to load JSON safely
function loadJson(filepath, defaultValue) {
  if (!fs.existsSync(filepath)) return defaultValue;
  return JSON.parse(fs.readFileSync(filepath, 'utf-8'));
}

function processNewTransactions() {
  const base = './data/';

  const fraudTransactions = loadJson(path.join(base, 'fraud_transactions.json'), []);
  const fraudReport = loadJson(path.join(base, 'fraud_report.json'), []);
  const merged = loadJson(path.join(base, 'fraud_with_deviation.json'), []);
  const processedIdsArr = loadJson(path.join(base, 'processed_ids.json'), []);
  const processedIds = new Set(processedIdsArr);

  // Build report map: transaction_id -> deviations[]
  const reportMap = {};
  for (const r of fraudReport) {
    const tid = r.transaction_id;
    if (!reportMap[tid]) reportMap[tid] = [];

    // remove transaction_id
    const { transaction_id, ...rest } = r;
    reportMap[tid].push(rest);
  }

  // Find only NEW transactions
  const newTxns = fraudTransactions.filter(
    (txn) => !processedIds.has(txn.transaction_id)
  );

  if (newTxns.length === 0) {
    console.log('No new transactions to merge.');
    return;
  }

  // Merge new transactions
  const newMerged = newTxns.map((txn) => ({
    ...txn,
    deviation: reportMap[txn.transaction_id] || []
  }));

  // Append to existing merged output
  const updatedMerged = [...merged, ...newMerged];

  // Update processed IDs
  newTxns.forEach((txn) => processedIds.add(txn.transaction_id));

  // Save results back to data folder
  fs.writeFileSync(
    path.join(base, 'fraud_with_deviation.json'),
    JSON.stringify(updatedMerged, null, 2)
  );

  fs.writeFileSync(
    path.join(base, 'processed_ids.json'),
    JSON.stringify([...processedIds], null, 2)
  );

  console.log(`✔ Merged ${newTxns.length} new transactions.`);
}

// 👉 Export the function so server.js can use it
module.exports = processNewTransactions;

// Optional: allow running directly via `node mergeFraudData.js`
if (require.main === module) {
  processNewTransactions();
}