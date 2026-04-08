# app_api.py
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