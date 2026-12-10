import boto3

s3 = boto3.client("s3", region_name="eu-central-1")
ATTACHMENT_BUCKET = "acme-support-attachments-eu"


def store_attachment(ticket_id: str, name: str, data: bytes) -> None:
    s3.put_object(Bucket=ATTACHMENT_BUCKET, Key=f"{ticket_id}/{name}", Body=data)
