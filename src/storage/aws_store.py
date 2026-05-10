import boto3
import json
from datetime import datetime, timezone
from decimal import Decimal
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from config.settings import AWS_REGION, DYNAMODB_TABLE_METRICS, S3_BUCKET_RAW_EVENTS

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
s3 = boto3.client("s3", region_name=AWS_REGION)
table = dynamodb.Table(DYNAMODB_TABLE_METRICS)


def upsert_metric(metric_key: str, field: str, increment: float):
    """Atomically increment a metric in DynamoDB."""
    table.update_item(
        Key={"metric_key": metric_key},
        UpdateExpression="ADD #f :val SET #ts = :ts",
        ExpressionAttributeNames={"#f": field, "#ts": "last_updated"},
        ExpressionAttributeValues={
            ":val": Decimal(str(increment)),
            ":ts": datetime.now(timezone.utc).isoformat(),
        },
    )


def archive_event_to_s3(topic: str, event: dict):
    """Archive raw event to S3 partitioned by date/topic."""
    now = datetime.now(timezone.utc)
    key = f"raw/{topic}/{now.strftime('%Y/%m/%d/%H')}/{event['event_id']}.json"
    s3.put_object(
        Bucket=S3_BUCKET_RAW_EVENTS,
        Key=key,
        Body=json.dumps(event),
        ContentType="application/json",
    )


def setup_dynamodb_table():
    """Create DynamoDB table if it doesn't exist."""
    existing = [t.name for t in dynamodb.tables.all()]
    if DYNAMODB_TABLE_METRICS not in existing:
        dynamodb.create_table(
            TableName=DYNAMODB_TABLE_METRICS,
            KeySchema=[{"AttributeName": "metric_key", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "metric_key", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Created DynamoDB table: {DYNAMODB_TABLE_METRICS}")
