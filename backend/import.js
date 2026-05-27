const path = require('path');
const mongoose = require('mongoose');
const XLSX = require('xlsx');
const User = require('./User');

const MONGO_URI = 'mongodb://127.0.0.1:27017/fraud_app';

const importFromXlsx = async () => {
  try {
    await mongoose.connect(MONGO_URI);
    console.log('✅ MongoDB Connected...');

    const XLSX_PATH = path.join(__dirname, 'users_table.xlsx');

    // Read workbook
    const workbook = XLSX.readFile(XLSX_PATH);
    const sheetName = workbook.SheetNames[0];           // first sheet
    const sheet = workbook.Sheets[sheetName];

    // Convert sheet to JSON rows
    const rows = XLSX.utils.sheet_to_json(sheet, { defval: '' });
    console.log('🔍 First Row Detected:', rows[0]);

    const users = rows
      .filter(r => r.user_id && String(r.user_id).trim() !== '')
      .map(r => ({
        user_id: String(r.user_id).trim(),
        age: parseInt(r.age) || 0,
        city: r.city,
        state: r.state,
        country: r.country,
        primary_device: r.primary_device,
        secondary_device: r.secondary_device,
        avg_amount_per_day: parseFloat(r.avg_amount_per_day) || 0,
        velocity_of_transaction: parseFloat(r.velocity_of_transaction) || 0,
        highest_payment: parseFloat(r.highest_payment) || 0,
        account_age_months: parseInt(r.account_age_months) || 0,
        account_open_since: r.account_open_since,
      }));

    console.log('📥 Parsed users:', users.length);

    if (users.length === 0) {
      console.error('❌ No valid users parsed from XLSX. Check column names.');
      process.exit(1);
    }

    await User.deleteMany({});
    await User.insertMany(users);
    console.log(`✅ SUCCESS! Imported ${users.length} users into MongoDB.`);
    process.exit(0);
  } catch (err) {
    console.error('❌ Import error:', err);
    process.exit(1);
  }
};

importFromXlsx();
