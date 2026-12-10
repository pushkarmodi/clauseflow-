"""Nightly job that exports each tenant's tickets to a CSV for self-service download."""
import csv
import io

import boto3

s3 = boto3.client("s3", region_name="eu-west-1")
EXPORT_BUCKET = "acme-support-exports-eu"


def export_tenant(tenant_id: str, rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["ticket_id", "requester_email", "requester_name", "body"])
    writer.writeheader()
    writer.writerows(rows)
    key = f"exports/{tenant_id}/tickets.csv"
    s3.put_object(Bucket=EXPORT_BUCKET, Key=key, Body=buf.getvalue().encode())
    return key
