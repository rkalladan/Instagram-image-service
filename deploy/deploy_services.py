import boto3
import os
import logging
from botocore.exceptions import ClientError
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.services.s3_service import S3Service
from src.services.dynamodb_service import DynamoDBService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    # Set environment variables for LocalStack endpoints
    os.environ["AWS_ACCESS_KEY_ID"] = "test"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
    os.environ["S3_ENDPOINT_URL"] = "http://localhost:4566"
    os.environ["DYNAMODB_ENDPOINT_URL"] = "http://localhost:4566"

    s3_service = S3Service()
    dynamodb_service = DynamoDBService()

    logger.info("Attempting to create S3 bucket...")
    if s3_service.create_bucket():
        logger.info("S3 bucket created or already exists.")
    else:
        logger.error("Failed to create S3 bucket.")
        return

    logger.info("Attempting to create DynamoDB table...")
    if dynamodb_service.create_table():
        logger.info("DynamoDB table created or already exists.")
    else:
        logger.error("Failed to create DynamoDB table.")
        return

    logger.info("LocalStack resources deployed successfully!")

if __name__ == "__main__":
    main()
