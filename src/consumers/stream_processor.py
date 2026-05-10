import json
from confluent_kafka import Consumer
import sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from config.settings import (
    KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_ORDERS,
    KAFKA_TOPIC_VIEWS, KAFKA_TOPIC_CART,
)
from storage.aws_store import upsert_metric, archive_event_to_s3


def make_consumer(topics: list, group_id: str) -> Consumer:
    c = Consumer({
        'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
        'group.id': group_id,
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': True,
    })
    try:
        c.subscribe(topics)
    except Exception:
        c.close()
        raise
    return c


def process_order(event: dict):
    revenue = event["price"] * event["quantity"]
    minute_key = event["timestamp"][:16].replace("T", " ")  # YYYY-MM-DD HH:MM

    upsert_metric("global", "total_orders", 1)
    upsert_metric("global", "total_revenue", revenue)
    upsert_metric(f"minute#{minute_key}", "orders", 1)
    upsert_metric(f"minute#{minute_key}", "revenue", revenue)
    upsert_metric(f"product#{event['product_id']}", "orders", 1)
    upsert_metric(f"product#{event['product_id']}", "revenue", revenue)
    upsert_metric(f"category#{event['category']}", "orders", 1)
    archive_event_to_s3("orders", event)
    print(f"[ORDER] {event['product_name']} x{event['quantity']} = ${revenue:.2f}")


def process_view(event: dict):
    upsert_metric("global", "total_views", 1)
    upsert_metric(f"product#{event['product_id']}", "views", 1)
    upsert_metric(f"category#{event['category']}", "views", 1)
    archive_event_to_s3("views", event)
    print(f"[VIEW] {event['product_name']} by user {event['user_id']}")


def process_cart(event: dict):
    delta = 1 if event["action"] == "add" else -1
    upsert_metric("global", "cart_adds", delta)
    upsert_metric(f"product#{event['product_id']}", "cart_adds", delta)
    archive_event_to_s3("cart", event)
    print(f"[CART] {event['action'].upper()} product {event['product_id']}")


HANDLERS = {
    KAFKA_TOPIC_ORDERS: process_order,
    KAFKA_TOPIC_VIEWS: process_view,
    KAFKA_TOPIC_CART: process_cart,
}


def run_consumer():
    consumer = make_consumer(
        [KAFKA_TOPIC_ORDERS, KAFKA_TOPIC_VIEWS, KAFKA_TOPIC_CART],
        group_id="ecom-analytics-processor",
    )
    print("Stream processor running...")
    while True:
        msg = consumer.poll(1.0)
        if msg is None or msg.error():
            continue
        handler = HANDLERS.get(msg.topic())
        if handler:
            try:
                handler(json.loads(msg.value().decode('utf-8')))
            except Exception as e:
                print(f"Error processing {msg.topic()}: {e}")


if __name__ == "__main__":
    run_consumer()
