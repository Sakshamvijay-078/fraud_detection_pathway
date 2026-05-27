# FraudShield Enterprise 🛡️

> Real-time Machine Learning Fraud Detection Pipeline built on Pathway, Kafka, and React.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![React](https://img.shields.io/badge/react-18.x-blue.svg)

FraudShield is a highly scalable, real-time streaming pipeline capable of processing transactions at 100+ TPS to detect fraudulent anomalies. It utilizes **Pathway** for stateful streaming, **Kafka** for message broking, **LightGBM/River** for dynamic online inference, and **TinyLlama** for natural language explanation generation.

---

## 🌟 Key Features
- **Real-Time Streaming**: Low-latency ingestion using Pathway and Apache Kafka.
- **Hybrid ML Inference**: Combines Rule-Based heuristics, Online Learning (River), and Batch models (LightGBM).
- **Explainable AI**: Generates automated, human-readable fraud reports using a local quantized TinyLlama model.
- **Analyst Command Center**: Modern, glassmorphic React dashboard with Tailwind CSS for human-in-the-loop review.
- **Production-Ready UI**: Premium dashboard with skeleton loaders, dark mode, and real-time streaming data integration.

---

## 🚀 Quick Start Guide

Setting up FraudShield is simple. Just follow these steps:

### 1. Prerequisites
Ensure you have the following installed on your machine:
- [Docker Desktop](https://www.docker.com/products/docker-desktop) (for Kafka/Zookeeper)
- [Node.js](https://nodejs.org/) (v18 or higher)
- [Python](https://www.python.org/) (v3.11 or higher)

### 2. Start Kafka Infrastructure
Open a terminal in the root directory and start the data streaming infrastructure:
```bash
docker compose up -d
```
*Wait ~30 seconds for Kafka to fully initialize.*

### 3. Download Models (Required)
Machine learning models and LLM weights are ignored from git due to their large size.
- Download `TinyLlama-1.1B-Chat-v1.0.Q4_K_M.gguf` (or your preferred LLM) and place it in the `worker/` directory.
- Download the trained River/LightGBM `.pkl` and `.txt` models and place them in the `trained_models/` directory.
*(Add download links here)*

### 4. Start the Data Pipeline (Python)
Open a new terminal. This runs the ML models and data stream processing:
```bash
# Create a virtual environment
python3 -m venv venv

# Activate it (Mac/Linux)
source venv/bin/activate
# Activate it (Windows)
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the pipeline
python -m pipeline.ingestion_pipeline
```

### 5. Start the Backend API (Node.js)
Open a third terminal for the Express API:
```bash
cd backend
npm install
npm start
```
*The API will run on http://localhost:5001*

### 6. Start the React Dashboard (Frontend)
Open a final terminal for the UI:
```bash
cd frontend
npm install
npm start
```
*The Dashboard will automatically open in your browser at http://localhost:3000*

---

## 🏗️ Architecture Flow

```mermaid
graph LR
    A[Mock Data/Producer] -->|Transactions| K[Kafka Topic: raw_transactions]
    K --> P[Pathway Engine]
    P -->|Data Enrichment| P
    P -->|River & LightGBM| UDF[Predict UDF]
    UDF --> O[Kafka Topic/CSV]
    O --> L[TinyLlama LLM Worker]
    L --> DB[Fraud Reports JSON/DB]
    DB --> E[Express.js Backend]
    E --> UI[React Dashboard]
```

## 🛠️ Initialize as a New Repository
If you cloned this project and want to make it your own clean repository:
1. Run the provided setup script:
```bash
chmod +x init_repo.sh
./init_repo.sh
```
2. Follow the prompt to connect your own GitHub repository URL!

---

## 🤝 Contributing
Contributions, issues, and feature requests are welcome! 
Please check the issues page and submit pull requests.

## 📄 License
This project is licensed under the MIT License - see the `LICENSE` file for details.
