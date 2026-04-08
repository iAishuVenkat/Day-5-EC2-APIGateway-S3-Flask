# Flask S3 Buckets API on AWS EC2 with API Gateway

A REST API built with Python and Flask, deployed on an AWS EC2 instance and exposed securely through AWS API Gateway. The API Gateway acts as the front door — providing HTTPS, throttling, and hiding the EC2 IP — while the Flask app on EC2 handles the logic, calling AWS S3 via boto3 to list all bucket names in your AWS account.

---

## Project Structure

```
Day-3-Ec2-API/
├── app_api.py                # Main Flask application
├── requirements.txt          # Python dependencies
├── API_DOCUMENT.md           # API endpoint documentation
├── Architecture_Diagram.excalidraw.svg  # System architecture diagram
└── README.md                 # This file
```

---

## Tech Stack

| Layer       | Technology                  |
|-------------|-----------------------------|
| Language    | Python 3                    |
| Framework   | Flask 3.0                   |
| AWS SDK     | boto3                       |
| Server      | AWS EC2 t2.micro            |
| OS          | Amazon Linux 2023           |
| Protocol    | HTTPS (API Gateway) / HTTP (EC2) |
| Port        | 443 (API Gateway) / 80 (EC2)     |

---

## Architecture Overview

> Note: The architecture diagram file (`Architecture_Diagram.excalidraw.svg`) shows `app.py` — the correct filename is `app_api.py`. The diagram flow is otherwise accurate: Client → API Gateway → Security Group → EC2 → Flask → boto3 → IAM → S3.

![Architecture Diagram](Architecture_Diagram.excalidraw.svg)

```
                               ┌──────────────────────────────────────────────────────────────────────┐
                               │                          AWS Account                                  │
                               │                                                                      │
  ┌──────────────┐             │  ┌─────────────────┐    ┌──────────────────────────────────────────┐ │
  │    CLIENT    │             │  │   API Gateway   │    │  Security Group                          │ │
  │              │  HTTP GET   │  │                 │    │  TCP port 22  open  (SSH)                │ │
  │  Browser     │─Port 80────▶│  │  HTTPS endpoint │───▶│  TCP port 80  open  (API Gateway only)  │ │
  │  Postman     │  JSON res   │  │  (port 443)     │    └──────────────────┬───────────────────────┘ │
  │  curl        │             │  └─────────────────┘                       │                         │
  └──────┬───────┘             │                        ┌───────────────────▼───────────────────────┐ │
         │                     │                        │  EC2 Instance (t2.micro · Amazon Linux)   │ │
         │                     │                        │                                           │ │
         │                     │                        │  ┌─────────────────────────────────────┐  │ │
         │                     │                        │  │  Flask App (app_api.py) · port 80   │  │ │
         │                     │                        │  │  GET /api/s3/buckets                │  │ │
         │                     │                        │  │           │                         │  │ │
         │                     │                        │  │  ┌────────▼──────────────────────┐  │  │ │
         │                     │                        │  │  │  boto3 (AWS SDK for Python)   │  │  │ │
         │                     │                        │  │  │  Reads IAM role credentials   │  │  │ │
         │                     │                        │  │  └────────┬──────────────────────┘  │  │ │
         │                     │                        │  │           │                         │  │ │
         │                     │                        │  │  ┌────────▼──────────────────────┐  │  │ │
         │                     │                        │  │  │  IAM Role (attached to EC2)   │  │  │ │
         │                     │                        │  │  │  s3:ListAllMyBuckets          │  │  │ │
         │                     │                        │  │  └────────┬──────────────────────┘  │  │ │
         │                     │                        │  └───────────┼─────────────────────────┘  │ │
         │                     │                        └──────────────┼────────────────────────────┘ │
         │                     │                                       │ AWS API call (ListBuckets)    │
         │                     │                        ┌──────────────▼────────────────────────────┐ │
         │                     │                        │  Amazon S3                                │ │
         │                     │                        │  Returns all bucket names in the account  │ │
         │                     │                        └───────────────────────────────────────────┘ │
         │                     └──────────────────────────────────────────────────────────────────────┘
         │                                              │
         │◀──────────────── JSON Response ──────────────┘
         ▼
  {"buckets": [...], "count": N}


  ┌──────────────┐
  │  Developer   │──── SSH (port 22) ──▶ EC2 (to deploy and run app_api.py)
  └──────────────┘
```

Flow summary:
```
Client → Internet → API Gateway → Security Group (port 80) → EC2 → Flask app_api.py → boto3 → IAM Role → S3 → JSON Response
```

Each component:

- Client — Browser, Postman, or curl on any machine sending the GET request
- Security Group — AWS firewall; port 80 open for API traffic, port 22 open for SSH
- EC2 Instance — t2.micro virtual server running the Flask app on port 80
- Flask app_api.py — receives the request and calls boto3
- boto3 — AWS SDK; automatically picks up IAM role credentials, calls S3 ListBuckets API
- IAM Role — attached to EC2, grants `s3:ListAllMyBuckets` permission without hardcoded keys
- Amazon S3 — returns the bucket list back through the chain as a JSON response
- Developer — SSHs into EC2 on port 22 to deploy and run the code

---

## What is boto3 and Why Do We Need It?

Think of AWS as a huge building with many rooms — S3, EC2, Lambda, and more. Each room has a door, and to open any door you need to speak a specific language that AWS understands.

boto3 is basically a translator.

Your Python code doesn't know how to talk to AWS directly. AWS has its own API with specific rules — you need to sign requests with credentials, format them correctly, handle responses, and deal with errors. Doing all of that manually would take hundreds of lines of code.

boto3 handles all of that for you. You just write simple Python like:

```python
s3 = boto3.client('s3')
response = s3.list_buckets()
```

And boto3 quietly does all the heavy lifting behind the scenes:
- Signs the request with your IAM credentials
- Sends it to the correct AWS endpoint
- Parses the response back into a Python dictionary
- Raises proper errors if something goes wrong

Without boto3, you would have to manually make raw HTTP requests to AWS, handle authentication signatures (AWS Signature Version 4), parse XML/JSON responses yourself, and handle retries and errors — all from scratch.

In short: boto3 is the official AWS SDK for Python. SDK stands for Software Development Kit — it's a ready-made toolkit that lets your code talk to AWS services without reinventing the wheel.

---

## Prerequisites

- An AWS account
- EC2 instance with an IAM role that has `s3:ListAllMyBuckets` permission
- Python 3 installed on EC2
- Port 80 open in the EC2 Security Group

---

## IAM Setup — Attach Policy to EC2 Instance

The EC2 instance needs an IAM role with S3 permissions so boto3 can call the AWS API without hardcoded credentials.

### Step 1 — Create the IAM Policy

1. Go to AWS Console → IAM → Policies → "Create policy"
2. Switch to the JSON tab and paste this:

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

3. Click Next → give it a name like `S3ListBucketsPolicy` → Create policy

### Step 2 — Create the IAM Role

1. Go to IAM → Roles → "Create role"
2. Select "AWS service" → "EC2" → Next
3. Search for and attach `S3ListBucketsPolicy` (the one you just created)
4. Click Next → name the role `EC2-S3-ReadRole` → Create role

### Step 3 — Attach the Role to your EC2 Instance

1. Go to EC2 → Instances → select your instance
2. Click Actions → Security → "Modify IAM role"
3. Select `EC2-S3-ReadRole` from the dropdown
4. Click "Update IAM role"

Once attached, boto3 automatically reads the credentials from the EC2 instance metadata — no environment variables or config files needed.

---

## Security Group — Open Port 80 (TCP)

Port 80 must be open in the EC2 Security Group so the API is reachable from the internet.

### Steps

1. Go to EC2 → Instances → select your instance
2. Click the "Security" tab → click the Security Group link
3. Click "Edit inbound rules" → "Add rule"
4. Fill in:

| Field | Value |
|---|---|
| Type | HTTP |
| Protocol | TCP |
| Port range | 80 |
| Source | `0.0.0.0/0` (public) or "My IP" (restricted) |

5. Click "Save rules"

> For production, restrict the source to specific IPs instead of `0.0.0.0/0`.

Also make sure port 22 (SSH) is open if you need terminal access:

| Field | Value |
|---|---|
| Type | SSH |
| Protocol | TCP |
| Port range | 22 |
| Source | My IP |

---

## Running the App on EC2 via SSH

This section covers everything — from SSHing into your EC2 machine, deploying the code, running it, and then calling the API from a completely separate machine.

---

### Step 1 — Get your EC2 Public IP

1. Go to AWS Console → EC2 → Instances
2. Select your instance
3. Copy the "Public IPv4 address" (e.g. `3.238.49.153`)

You'll use this IP for both SSH and API calls.

---

### Step 2 — SSH into the EC2 Instance

From your local machine (Windows/Mac/Linux), open a terminal and run:

```bash
ssh -i "my-key.pem" ec2-user@<YOUR_EC2_PUBLIC_IP>
```

Example:
```bash
ssh -i "my-key.pem" ec2-user@3.238.49.153
```

> On Windows, run this from the folder where `my-key.pem` is saved, or provide the full path like `C:\Users\yourname\Downloads\my-key.pem`

If you get a `Permission denied` or `Connection timed out` error:
- Make sure port 22 is open in the Security Group (see Security Group section above)
- On Windows, the `.pem` file permissions must be restricted — only your user should have access

Once connected, your terminal prompt will change to:
```
[ec2-user@ip-172-31-xx-xx ~]$
```
This means you are now inside the EC2 machine.

---

### Step 3 — Create the app file on EC2

Copy and paste this entire block into the EC2 terminal to create `app_api.py`:

```bash
cat > app_api.py << 'EOF'
from flask import Flask, jsonify
import boto3
from botocore.exceptions import BotoCoreError, ClientError

app = Flask(__name__)

@app.route('/api/s3/buckets', methods=['GET'])
def get_s3_buckets():
    try:
        s3 = boto3.client('s3')
        response = s3.list_buckets()
        bucket_names = [bucket['Name'] for bucket in response.get('Buckets', [])]
        return jsonify({"buckets": bucket_names, "count": len(bucket_names)})
    except ClientError as e:
        return jsonify({"error": e.response['Error']['Message']}), 500
    except BotoCoreError as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
EOF
```

Verify the file was created:
```bash
ls -l app_api.py
```

---

### Step 4 — Install dependencies

```bash
sudo pip3 install flask boto3
```

---

### Step 5 — Run the app

```bash
sudo python3 app_api.py
```

You should see output like:
```
 * Running on http://0.0.0.0:80
 * Press CTRL+C to quit
```

This means the Flask server is live and listening on port 80.

To keep it running after you close the SSH terminal, use `nohup`:

```bash
nohup sudo python3 app_api.py > app.log 2>&1 &
```

The `&` runs it in the background. Logs are saved to `app.log`.

---

### Step 6 — Call the API from another machine

Now open a terminal on a completely different machine (your laptop, another EC2, anywhere) and run:

**Using curl:**
```bash
curl http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets
```

Example:
```bash
curl http://3.238.49.153/api/s3/buckets
```

**Using PowerShell (Windows):**
```powershell
Invoke-RestMethod -Uri "http://3.238.49.153/api/s3/buckets" -Method GET
```

**Using a browser:**

Just open this URL in any browser:
```
http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets
```

---

### Expected Result

If everything is set up correctly, you will get a JSON response like this:

```json
{
  "buckets": ["my-bucket-1", "my-bucket-2", "my-bucket-3"],
  "count": 3
}
```

This response is coming from your EC2 instance, which called the AWS S3 API using its IAM role and returned the bucket names to your machine over the internet.

---

### What is happening end to end

```
Your Machine (curl/browser)
        ↓  HTTP GET request over internet
EC2 Public IP (port 80 open in Security Group)
        ↓  Flask receives the request
boto3 calls AWS S3 ListBuckets using EC2 IAM role
        ↓  AWS returns bucket list
Flask sends JSON response back
        ↓
Your Machine receives the S3 bucket names
```

---

## How the Code Works

Here is a step-by-step breakdown of what happens when you hit the API:

### 1. Flask receives the request
When a client sends `GET /api/s3/buckets`, Flask routes it to the `get_s3_buckets()` function.

### 2. boto3 creates an S3 client
```python
s3 = boto3.client('s3')
```
boto3 automatically picks up AWS credentials from the EC2 instance's IAM role — no hardcoded keys needed. It creates an S3 client to communicate with the AWS S3 service.

### 3. ListBuckets API call is made to AWS
```python
response = s3.list_buckets()
```
boto3 calls the AWS `ListBuckets` API behind the scenes. AWS checks the IAM permissions of the EC2 role. If `s3:ListAllMyBuckets` is allowed, AWS returns a list of all buckets in the account.

The raw response from AWS looks like this:
```json
{
  "Buckets": [
    { "Name": "my-bucket-1", "CreationDate": "..." },
    { "Name": "my-bucket-2", "CreationDate": "..." }
  ],
  "Owner": { "DisplayName": "...", "ID": "..." }
}
```

### 4. Only bucket names are extracted
```python
bucket_names = [bucket['Name'] for bucket in response.get('Buckets', [])]
```
A list comprehension loops through each bucket object and pulls out only the `Name` field, giving a clean list like `["my-bucket-1", "my-bucket-2"]`.

### 5. JSON response is returned to the client
```python
return jsonify({"buckets": bucket_names, "count": len(bucket_names)})
```
Flask converts the Python list into a JSON response and sends it back to whoever called the API.

### 6. Errors are handled gracefully
- `ClientError` — catches AWS-level errors like `AccessDenied` (wrong IAM permissions) or invalid requests
- `BotoCoreError` — catches lower-level errors like network issues or missing credentials

Both return a `500` status with a readable error message instead of crashing.

### Full flow summary
```
Client GET request
      ↓
Flask routes to get_s3_buckets()
      ↓
boto3 picks up IAM role credentials from EC2 metadata
      ↓
boto3 calls AWS S3 ListBuckets API
      ↓
AWS validates IAM permissions and returns bucket list
      ↓
Code extracts bucket names from response
      ↓
Flask returns JSON with bucket names and count
```

---

## API Endpoint

Base URL (API Gateway): `https://<api-id>.execute-api.<region>.amazonaws.com/dev`
Base URL (Direct EC2): `http://<YOUR_EC2_PUBLIC_IP>`

### GET `/api/s3/buckets`

Returns all S3 bucket names in the AWS account.

**Request**
```
GET http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets
```

**Response**
```json
{
  "buckets": ["my-bucket-1", "my-bucket-2"],
  "count": 2
}
```

**Error Response**
```json
{
  "error": "An error occurred (AccessDenied) when calling the ListBuckets operation"
}
```

---

## Testing

### curl
```bash
curl http://localhost:80/api/s3/buckets
curl http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets
```

### Postman
1. Set method to `GET`
2. Enter URL: `http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets`
3. Click Send

### PowerShell
```powershell
Invoke-RestMethod -Uri "http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets" -Method GET
```

---

## Managing the Process

```bash
# Check if running
ps aux | grep app_api.py

# View logs
cat app.log

# Stop the app
sudo pkill -f app_api.py

# Restart
nohup sudo python3 app_api.py > app.log 2>&1 &
```

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `Connection refused` on port 80 | App not running or port 80 blocked | Add inbound rule for TCP 80 in Security Group |
| `ModuleNotFoundError: flask` | Flask not installed for sudo | Run `sudo pip3 install flask boto3` |
| `AccessDenied` from S3 | IAM role missing S3 permission | Attach `s3:ListAllMyBuckets` policy to EC2 role |
| `Permission denied` on port 80 | Port 80 requires root | Run with `sudo python3 app_api.py` |

---

## Security Notes

- Port 80 is open to `0.0.0.0/0`. For production, restrict to specific IPs.
- Use an IAM role on the EC2 instance — never hardcode AWS credentials.
- For production, use Gunicorn behind Nginx instead of Flask's built-in server.

---

## API Gateway Setup

### Why API Gateway?

Right now, clients hit your EC2 directly over HTTP. That works, but it has problems:

- No HTTPS — traffic is unencrypted
- EC2 public IP is exposed to the internet
- No throttling — anyone can flood your server with requests
- No centralized logging of API calls

API Gateway sits in front of your EC2 and solves all of this. You get a managed HTTPS URL, built-in throttling, CloudWatch logging, and your EC2 IP stays hidden. Clients never talk to EC2 directly — they only talk to API Gateway.

```
Before:  Client → HTTP → EC2 (port 80)
After:   Client → HTTPS → API Gateway → HTTP → EC2 (port 80)
```

---

### Updated Architecture with API Gateway

```
Client (Browser / curl / Postman)
        ↓  HTTPS (port 443)
API Gateway
  - Managed HTTPS endpoint
  - Throttling & logging
        ↓  HTTP (port 80)
EC2 Instance
  - Flask app running on port 80
  - Security Group: only accepts traffic from API Gateway
        ↓
boto3 → IAM Role → S3
        ↓
JSON response flows back up the chain
```

---

### Step 1 — Create the HTTP API

1. Go to AWS Console → API Gateway
2. Click "Create API"
3. Choose "HTTP API" → click "Build"

---

### Step 2 — Add Integration

1. Under "Integrations", click "Add integration"
2. Select "HTTP"
3. Set:
   - Method: `GET`
   - URL: `http://<YOUR_EC2_PUBLIC_IP>/api/s3/buckets`
4. Click Next

---

### Step 3 — Configure Route

1. Method: `GET`
2. Resource path: `/api/s3/buckets`
3. Integration target: the HTTP integration from Step 2
4. Click Next

---

### Step 4 — Set Stage

1. Stage name: `dev` (or `prod`)
2. Auto-deploy: ON
3. Click Next → Review → Create

---

### Step 5 — Get the Invoke URL

After creation, copy the "Invoke URL" from the API Gateway dashboard. It looks like:
```
https://<api-id>.execute-api.<region>.amazonaws.com/dev
```

Your full endpoint:
```
https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets
```

---

### Step 6 — Test

**Browser** — paste directly in address bar:
```
https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets
```

**curl:**
```bash
curl https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets
```

**PowerShell:**
```powershell
Invoke-RestMethod -Uri "https://<api-id>.execute-api.<region>.amazonaws.com/dev/api/s3/buckets"
```

Expected response:
```json
{
  "buckets": ["my-bucket-1", "my-bucket-2"],
  "count": 2
}
```

---

### Step 7 — Lock Down EC2 to Only Accept API Gateway Traffic

Once API Gateway is working, remove the open `0.0.0.0/0` rule on port 80 and replace it with the AWS managed prefix list for API Gateway. This blocks anyone from bypassing API Gateway and hitting EC2 directly.

1. Go to EC2 → Security Groups → select your EC2's security group
2. Edit inbound rules → delete the existing port 80 rule (`0.0.0.0/0`)
3. Add a new rule:

| Field | Value |
|---|---|
| Type | HTTP |
| Protocol | TCP |
| Port | 80 |
| Source | `pl-02cd2c6b` |

> `pl-02cd2c6b` is the AWS managed prefix list for API Gateway in `us-east-1`. It automatically covers all API Gateway IP ranges — no manual IP management needed.

4. Save rules

After this, direct HTTP calls to your EC2 IP will be blocked. Only API Gateway can reach it.

---

### Troubleshooting API Gateway

| Problem | Cause | Fix |
|---|---|---|
| `{"message":"Not Found"}` | Route path doesn't match | Check route is exactly `GET /api/s3/buckets` in API Gateway |
| `{"message":"Service Unavailable"}` | API Gateway can't reach EC2 | Confirm Flask is running and port 80 is open in Security Group |
| Timeout | EC2 IP changed | EC2 public IP changes on stop/start — update the integration URL or use an Elastic IP |
