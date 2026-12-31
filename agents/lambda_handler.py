"""AWS Lambda entry: run the catalog agents and store the results in S3."""

import json
import os
from pathlib import Path

import boto3

from .run import run_all

s3 = boto3.client("s3")


def handler(event, context=None):
    work = Path("/tmp/model-board")
    work.mkdir(parents=True, exist_ok=True)
    log_path = work / "events.jsonl"
    catalog_path = work / "models.json"
    bucket_site = os.environ["SITE_BUCKET"]
    bucket_events = os.environ["EVENT_BUCKET"]
    # Keep history: download the current event log if it exists.
    try:
        s3.download_file(bucket_events, "events.jsonl", str(log_path))
    except Exception:
        log_path.write_text("")
    summary = run_all(log_path, catalog_path)
    s3.upload_file(str(log_path), bucket_events, "events.jsonl",
                   ExtraArgs={"ContentType": "application/json"})
    if catalog_path.exists() and summary["publisher"].get("ok"):
        s3.upload_file(str(catalog_path), bucket_site, "models.json",
                       ExtraArgs={"ContentType": "application/json", "CacheControl": "max-age=60"})
    print(json.dumps(summary))
    return summary
