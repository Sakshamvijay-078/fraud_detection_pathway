const mongoose = require('mongoose');

const userSchema = new mongoose.Schema({
  user_id: { type: String, required: true },
  age: Number,
  city: String,
  state: String,
  country: String,
  primary_device: String,
  secondary_device: String,
  avg_amount_per_day: Number,
  velocity_of_transaction: Number,
  highest_payment: Number,
  account_age_months: Number,
  account_open_since: String
});

module.exports = mongoose.model('User', userSchema);