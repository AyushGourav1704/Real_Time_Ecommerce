import boto3
import sys, os

sys.path.append(os.path.dirname(__file__))
from config.settings import AWS_REGION, DYNAMODB_TABLE_METRICS, S3_BUCKET_RAW_EVENTS

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
s3 = boto3.client("s3", region_name=AWS_REGION)


def create_dynamodb_table():
    existing = [t.name for t in dynamodb.tables.all()]
    if DYNAMODB_TABLE_METRICS in existing:
        print(f"DynamoDB table '{DYNAMODB_TABLE_METRICS}' already exists.")
        return
    dynamodb.create_table(
        TableName=DYNAMODB_TABLE_METRICS,
        KeySchema=[{"AttributeName": "metric_key", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "metric_key", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    print(f"Created DynamoDB table: {DYNAMODB_TABLE_METRICS}")


def create_s3_bucket():
    try:
        if AWS_REGION == "us-east-1":
            s3.create_bucket(Bucket=S3_BUCKET_RAW_EVENTS)
        else:
            s3.create_bucket(
                Bucket=S3_BUCKET_RAW_EVENTS,
                CreateBucketConfiguration={"LocationConstraint": AWS_REGION},
            )
        s3.put_bucket_versioning(
            Bucket=S3_BUCKET_RAW_EVENTS,
            VersioningConfiguration={"Status": "Enabled"},
        )
        print(f"Created S3 bucket: {S3_BUCKET_RAW_EVENTS}")
    except s3.exceptions.BucketAlreadyOwnedByYou:
        print(f"S3 bucket '{S3_BUCKET_RAW_EVENTS}' already exists.")


if __name__ == "__main__":
    print("Setting up AWS resources...")
    create_dynamodb_table()
    create_s3_bucket()
    print("Setup complete.")
