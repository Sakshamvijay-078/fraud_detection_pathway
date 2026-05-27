#!/bin/bash

# FraudShield - Repository Initialization Script
# Run this script to clear existing git history and start fresh for your own GitHub.

echo "🧹 Cleaning up old git history..."
rm -rf .git

echo "🌱 Initializing new git repository..."
git init

echo "✅ Adding files to staging..."
git add .

echo "📝 Creating initial commit..."
git commit -m "Initial commit: FraudShield Enterprise setup"

echo ""
echo "🎉 Successfully initialized a new local repository!"
echo ""
echo "To push this to your own GitHub, run the following commands:"
echo "  git branch -M main"
echo "  git remote add origin <YOUR_GITHUB_REPO_URL>"
echo "  git push -u origin main"
echo ""
