import os
from dotenv import load_dotenv

load_dotenv()

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC_ORDERS = os.getenv("KAFKA_TOPIC_ORDERS", "ecom.orders")
KAFKA_TOPIC_VIEWS = os.getenv("KAFKA_TOPIC_VIEWS", "ecom.views")
KAFKA_TOPIC_CART = os.getenv("KAFKA_TOPIC_CART", "ecom.cart")

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
DYNAMODB_TABLE_METRICS = os.getenv("DYNAMODB_TABLE_METRICS", "ecom_live_metrics")
S3_BUCKET_RAW_EVENTS = os.getenv("S3_BUCKET_RAW_EVENTS", "ecom-raw-events")
API_KEY = os.getenv("API_KEY", "ecom-secret-key-2024")
ALERT_REVENUE_THRESHOLD = float(os.getenv("ALERT_REVENUE_THRESHOLD", "10000"))
ALERT_ORDERS_THRESHOLD = int(os.getenv("ALERT_ORDERS_THRESHOLD", "100"))
