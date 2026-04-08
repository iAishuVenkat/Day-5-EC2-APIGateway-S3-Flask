# Flask S3 API Documentation

## Base URLs

### Via API Gateway (HTTPS) — Recommended
```
https://<api-id>.execute-api.<region>.amazonaws.com/dev
```

### Direct EC2 (HTTP)
```
http://<YOUR_EC2_PUBLIC_IP>
```

> Always use the API Gateway URL for external access. It provides HTTPS encryption, throttling, and keeps the EC2 IP hidden.

---

## Endpoints

### GET `/api/s3/buckets`

Returns a list of all S3 bucket names in the AWS account associated with the EC2 instance's IAM role.

---

### Request

**Via API Gateway:**
```
GET https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets
```

**Direct EC2:**
```
GET http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets
```

No request body, headers, or query parameters required.

---

### How It Works Internally

1. Client sends `GET /api/s3/buckets` to API Gateway over HTTPS
2. API Gateway forwards the request to EC2 over HTTP on port 80
3. Flask receives the request and invokes `get_s3_buckets()`
4. boto3 creates an S3 client and automatically reads credentials from the EC2 IAM role
5. boto3 calls the AWS `ListBuckets` API
6. AWS validates the IAM permissions and returns all buckets in the account
7. The code extracts only the `Name` field from each bucket object
8. Flask returns a JSON response back through API Gateway to the client

---

### Success Response

**Status: `200 OK`**

```json
{
  "buckets": ["my-bucket-1", "my-bucket-2", "my-bucket-3"],
  "count": 3
}
```

| Field | Type | Description |
|---|---|---|
| buckets | array of strings | Names of all S3 buckets in the AWS account |
| count | integer | Total number of buckets returned |

> If the account has no S3 buckets, `buckets` will be an empty array and `count` will be `0`.

```json
{
  "buckets": [],
  "count": 0
}
```

---

## Error Handling

The app handles two categories of errors from boto3, both returning HTTP `500` with a JSON error body.

### Error Response Format

```json
{
  "error": "<error message string>"
}
```

| Field | Type | Description |
|---|---|---|
| error | string | Human-readable error message from AWS or boto3 |

---

### ClientError (AWS-level errors)

Raised by boto3 when AWS returns an error response. The error message comes directly from `e.response['Error']['Message']`.

**Caught by:**
```python
except ClientError as e:
    return jsonify({"error": e.response['Error']['Message']}), 500
```

| Scenario | Error Message | Cause |
|---|---|---|
| No IAM role attached | `An error occurred (AccessDenied) when calling the ListBuckets operation` | EC2 has no IAM role or role lacks `s3:ListAllMyBuckets` |
| IAM role missing S3 permission | `An error occurred (AccessDenied) when calling the ListBuckets operation` | Role exists but policy doesn't include `s3:ListAllMyBuckets` |
| Invalid AWS credentials | `An error occurred (InvalidClientTokenId) when calling the ListBuckets operation` | Credentials are malformed or expired |
| Region endpoint issue | `An error occurred (RequestExpired) when calling the ListBuckets operation` | System clock is out of sync |

**Example response:**
```json
{
  "error": "An error occurred (AccessDenied) when calling the ListBuckets operation: User: arn:aws:sts::123456789:assumed-role/EC2Role/i-abc is not authorized to perform: s3:ListAllMyBuckets"
}
```

---

### BotoCoreError (SDK-level errors)

Raised by boto3 for lower-level failures before the request even reaches AWS. The error message comes from `str(e)`.

**Caught by:**
```python
except BotoCoreError as e:
    return jsonify({"error": str(e)}), 500
```

| Scenario | Error Message | Cause |
|---|---|---|
| No network connectivity | `An HTTP Client raised an unhandled exception` | EC2 cannot reach the AWS S3 endpoint |
| No credentials found | `Unable to locate credentials` | No IAM role attached and no credentials configured |
| Metadata service unreachable | `Error retrieving credentials from the instance metadata service` | EC2 instance metadata service (IMDS) is unavailable |
| Connection timeout | `Connect timeout on endpoint URL` | Network timeout reaching AWS |

**Example response:**
```json
{
  "error": "Unable to locate credentials"
}
```

---

### API Gateway-level errors

These are returned by API Gateway itself before the request reaches EC2. They are not handled by the Flask app.

| Status | Response Body | Cause |
|---|---|---|
| `404` | `{"message": "Not Found"}` | Route path doesn't match — check `GET /api/s3/buckets` is configured |
| `503` | `{"message": "Service Unavailable"}` | API Gateway cannot reach EC2 — Flask not running or port 80 blocked |
| `429` | `{"message": "Too Many Requests"}` | Throttling limit hit on the API Gateway stage |

---

## Status Codes Summary

| Code | Source | Description |
|---|---|---|
| `200` | Flask | Success — bucket list returned |
| `404` | API Gateway | Route not found |
| `429` | API Gateway | Throttling limit exceeded |
| `500` | Flask | AWS `ClientError` or boto3 `BotoCoreError` |
| `503` | API Gateway | EC2 unreachable — Flask not running or port 80 blocked |

---

## Prerequisites

The EC2 instance must have an IAM role with the following permission attached:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListAllMyBuckets",
      "Resource": "*"
    }
  ]
}
```

Without this, every request returns:
```json
{
  "error": "An error occurred (AccessDenied) when calling the ListBuckets operation"
}
```

---

## Testing

### curl (via API Gateway)
```bash
curl https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets
```

### curl (direct EC2)
```bash
curl http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets
```

### Postman
1. Set method to `GET`
2. Enter URL: `https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets`
3. Click Send

### PowerShell
```powershell
Invoke-RestMethod -Uri "https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets" -Method GET
```

### Browser
```
https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets
```

---

## Server Info

| Property | Value |
|---|---|
| File | app_api.py |
| Host | AWS EC2 t2.micro |
| OS | Amazon Linux 2023 |
| Port | 80 (internal) |
| Framework | Flask 3.0 (Python 3) |
| AWS SDK | boto3 1.34.0 |
| Gateway | AWS API Gateway (HTTP API) |
| External Protocol | HTTPS via API Gateway |
