import json
import uuid
from datetime import datetime, timezone
import boto3
import config

# Opens the connection to S3. No keys in the code: boto3 finds credentials on its own (the AWS credentials file on my laptop, the IAM role on EC2).
s3 = boto3.client("s3", region_name=config.REGION)

# Builds a small dictionary, turns it into JSON, and uploads it as one new object with put_object. Returns the key of the new object.
def save_entry(name, message):
    now = datetime.now(timezone.utc)
    entry = {
        "name": name,
        "message": message,
        "created_at": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    # Key = prefix + timestamp + random string. The timestamp makes keys sort by time, and the random part stops two posts in the same second colliding.
    key = f"{config.PREFIX}{now.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}.json"
    s3.put_object(
        Bucket=config.BUCKET,
        Key=key,
        Body=json.dumps(entry),
        ContentType="application/json",
    )
    return key

# Asks S3 for every object under entrie/ (list_objects_v2), sorts newest first, then downloads and decodes the latest 50 (get_object). Returns them as a list of dictionaries.
def list_entries(limit=50):
    response = s3.list_objects_v2(Bucket=config.BUCKET, Prefix=config.PREFIX)
    keys = [obj["Key"] for obj in response.get("Contents", [])]
    keys.sort(reverse=True)
    entries = []
    for key in keys[:limit]:
        body = s3.get_object(Bucket=config.BUCKET, Key=key)["Body"].read()
        entries.append(json.loads(body))
    return entries