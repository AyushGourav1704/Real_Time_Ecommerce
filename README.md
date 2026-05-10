# Real-Time E-commerce Analytics System

A real-time data pipeline that tracks orders, product views, and cart events using Kafka, AWS DynamoDB, and S3 — exposed via a FastAPI analytics API.

## Architecture

```
Event Producer → Kafka Topics → Stream Processor → DynamoDB (live metrics)
                                                 → S3 (raw event archive)
                                                         ↓
                                              FastAPI Analytics API
```

## Project Structure

```
├── config/
│   └── settings.py          # Env-based config
├── src/
│   ├── models.py             # Pydantic event models
│   ├── producers/
│   │   └── event_producer.py # Simulates e-commerce events
│   ├── consumers/
│   │   └── stream_processor.py # Kafka consumer + metric aggregation
│   ├── storage/
│   │   └── aws_store.py      # DynamoDB + S3 helpers
│   └── api/
│       └── analytics_api.py  # FastAPI endpoints
├── docker/
│   └── docker-compose.yml    # Kafka + Zookeeper
├── setup_aws.py              # Provisions AWS resources
├── .env                      # Environment variables
└── requirements.txt
```

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Edit `.env` with your AWS credentials and S3 bucket name.

### 3. Start Kafka locally
```bash
docker-compose -f docker/docker-compose.yml up -d
```

### 4. Provision AWS resources
```bash
python setup_aws.py
```

### 5. Start the stream processor
```bash
python -m src.consumers.stream_processor
```

### 6. Start the event producer (in a new terminal)
```bash
python -m src.producers.event_producer
```

### 7. Start the API server (in a new terminal)
```bash
uvicorn src.api.analytics_api:app --reload --port 8000
```

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /analytics/summary` | Global totals (revenue, orders, views) |
| `GET /analytics/product/{product_id}` | Per-product metrics |
| `GET /analytics/category/{category}` | Per-category metrics |
| `GET /analytics/revenue/live` | Revenue per minute (last 5 min) |
| `GET /analytics/top-products` | Products ranked by orders |

Interactive docs: http://localhost:8000/docs

## Kafka Topics

| Topic | Events |
|---|---|
| `ecom.orders` | Purchase completions |
| `ecom.views` | Product page views |
| `ecom.cart` | Add/remove cart actions |

## DynamoDB Metric Keys

| Key Pattern | Tracks |
|---|---|
| `global` | System-wide totals |
| `product#<id>` | Per-product stats |
| `category#<name>` | Per-category stats |
| `minute#<YYYY-MM-DD HH:MM>` | Per-minute revenue/orders |
