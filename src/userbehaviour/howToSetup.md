===========================================
FRAUD DETECTION SYSTEM - SETUP GUIDE
===========================================

📦 WHAT YOU RECEIVED:
--------------------
1. config.py                                  - Configuration
2. user_profile_manager_v2_with_fraud_flag.py - Profile manager
3. feedback_generator.py                      - Deviation analyzer
4. streaming_system.py                        - Main consumer
5. test_producer.py                           - Test data generator
6. requirements.txt                           - Dependencies
7. user_table.csv                             - User demographics
8. README.md                                  - Full documentation


🚀 QUICK START (5 MINUTES):
----------------------------

STEP 1: Install Python 3.8+
   - Download: https://www.python.org/downloads/

STEP 2: Install dependencies
   $ pip install -r requirements.txt

STEP 3: Start ClickHouse (Docker required)
   $ docker run -d --name clickhouse-server \
     -p 9000:9000 -p 8123:8123 \
     -e CLICKHOUSE_PASSWORD='mypassword' \
     --ulimit nofile=262144:262144 \
     clickhouse/clickhouse-server

   Wait 10 seconds, then verify:
   $ docker ps | grep clickhouse

STEP 4: Run the system

   Terminal 1:
   $ python streaming_system.py

   Terminal 2:
   $ python test_producer.py


✅ WHAT TO EXPECT:
------------------
- Terminal 2 will stream 200 transactions (190 normal, 10 fraud)
- Terminal 1 will process them in real-time
- You'll see "🚨 FRAUD DETECTED!" messages for fraud txns

OUTPUT FILES (created automatically):
- user_profiles_windowed.csv    (5 users with 21 features)
- fraud_transactions.csv         (10 fraud transactions)
- fraud_report.csv               (deviation analysis)


🔧 IF SOMETHING GOES WRONG:
---------------------------
1. ClickHouse not starting?
   $ docker logs clickhouse-server

2. Connection refused?
   $ docker start clickhouse-server
   $ sleep 10

3. Need to reset?
   $ docker exec -it clickhouse-server clickhouse-client \
     --password=mypassword \
     -q "DROP TABLE IF EXISTS fraud_detection.transactions;"
   $ docker exec -it clickhouse-server clickhouse-client \
     --password=mypassword \
     -q "DROP TABLE IF EXISTS fraud_detection.user_profiles;"


📖 FULL DOCUMENTATION:
----------------------
See README.md for:
- System architecture
- How to connect your own stream
- API endpoints
- Output file schemas
- Troubleshooting


===========================================
