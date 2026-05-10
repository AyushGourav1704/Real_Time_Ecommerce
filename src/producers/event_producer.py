import json
import uuid
import time
import random
from datetime import datetime, timezone
from faker import Faker
from confluent_kafka import Producer
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from config.settings import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_ORDERS, KAFKA_TOPIC_VIEWS, KAFKA_TOPIC_CART

fake = Faker()

CATEGORIES = [
    "Electronics", "Sports", "Kitchen", "Clothing", "Books",
    "Home", "Beauty", "Toys", "Automotive", "Garden",
    "Office", "Pet Supplies", "Music", "Gaming", "Travel",
    "Food", "Health", "Baby", "Jewelry", "Tools",
]

random.seed(42)
PRODUCTS = [
    {
        "id": f"P{i:05d}",
        "name": f"{fake.word().capitalize()} {fake.word().capitalize()} {fake.word().capitalize()}",
        "category": random.choice(CATEGORIES),
        "price": round(random.uniform(5.99, 499.99), 2),
    }
    for i in range(1, 10001)
]
random.seed()

producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS})


def emit(topic, payload):
    producer.produce(topic, value=json.dumps(payload).encode("utf-8"))
    producer.poll(0)
    print(f"[{topic}] {payload['product_name'] if 'product_name' in payload else payload['product_id']}")


def generate_events():
    while True:
        user_id = str(fake.uuid4())[:8]
        product = random.choice(PRODUCTS)
        ts = datetime.now(timezone.utc).isoformat()

        emit(KAFKA_TOPIC_VIEWS, {
            "event_id": str(uuid.uuid4()),
            "user_id": user_id,
            "product_id": product["id"],
            "product_name": product["name"],
            "category": product["category"],
            "timestamp": ts,
        })

        emit(KAFKA_TOPIC_CART, {
            "event_id": str(uuid.uuid4()),
            "user_id": user_id,
            "product_id": product["id"],
            "action": "add" if random.random() > 0.3 else "remove",
            "quantity": random.randint(1, 3),
            "price": product["price"],
            "timestamp": ts,
        })

        if random.random() > 0.5:
            emit(KAFKA_TOPIC_ORDERS, {
                "event_id": str(uuid.uuid4()),
                "user_id": user_id,
                "product_id": product["id"],
                "product_name": product["name"],
                "category": product["category"],
                "quantity": random.randint(1, 2),
                "price": product["price"],
                "timestamp": ts,
            })

        time.sleep(random.uniform(0.5, 1.5))


if __name__ == "__main__":
    print(f"Starting event producer with {len(PRODUCTS)} products...")
    generate_events()
