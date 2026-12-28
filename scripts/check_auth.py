"""Show that unsigned inference is rejected and signed inference succeeds."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import boto3

endpoint = os.environ.get("WORKSHOP_STACK", "ticket-triage")
session = boto3.Session()
body = (Path(__file__).resolve().parents[1] / "events/complaint.json").read_bytes()
url = f"https://runtime.sagemaker.{session.region_name}.amazonaws.com/endpoints/{endpoint}/invocations"

try:
    urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}),
                           timeout=30)
    raise SystemExit("FAIL: unsigned request was accepted")
except urllib.error.HTTPError as error:
    if error.code != 403:
        raise
    print("Unsigned request rejected: HTTP 403")

response = session.client("sagemaker-runtime").invoke_endpoint(
    EndpointName=endpoint, ContentType="application/json", Body=body)
print("Signed request:", json.loads(response["Body"].read()))
