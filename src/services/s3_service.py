import os
import boto3
from botocore.exceptions import ClientError
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class S3Service:
    def __init__(self, bucket_name: str = None):
        self.bucket_name = bucket_name or os.environ.get("S3_BUCKET_NAME", "instagram-image-service-bucket")
        self.s3 = boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"))
        self.s3_resource = boto3.resource("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"))

    def create_bucket(self):
        try:
            # Check if bucket exists before creating
            self.s3.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket {self.bucket_name} already exists.")
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                # Bucket does not exist, create it
                try:
                    self.s3_resource.create_bucket(Bucket=self.bucket_name)
                    logger.info(f"Bucket {self.bucket_name} created successfully.")
                    return True
                except ClientError as create_error:
                    logger.error(f"Error creating S3 bucket: {str(create_error)}")
                    return False
            else:
                logger.error(f"Error checking bucket: {str(e)}")
                return False

    def upload_image(self, image_id: str, image_content: bytes, content_type: str) -> bool:
        try:
            self.s3.put_object(
                Bucket=self.bucket_name,
                Key=image_id,
                Body=image_content,
                ContentType=content_type
            )
            logger.info(f"Image {image_id} uploaded to S3 successfully.")
            return True
        except ClientError as e:
            logger.error(f"Error uploading image to S3: {str(e)}")
            return False

    def get_image(self, image_id: str) -> Optional[bytes]:
        try:
            response = self.s3.get_object(Bucket=self.bucket_name, Key=image_id)
            return response["Body"].read()
        except ClientError as e:
            if e.response["Error"]["Code"] == "NoSuchKey":
                logger.warning(f"Image {image_id} not found in S3.")
                return None
            logger.error(f"Error retrieving image from S3: {str(e)}")
            return None

    def generate_presigned_url(self, image_id: str, expiration: int = 3600) -> Optional[str]:
        try:
            url = self.s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": image_id},
                ExpiresIn=expiration,
            )
            return url
        except ClientError as e:
            logger.error(f"Error generating presigned URL for image {image_id}: {str(e)}")
            return None

    def delete_image(self, image_id: str) -> bool:
        try:
            self.s3.delete_object(Bucket=self.bucket_name, Key=image_id)
            logger.info(f"Image {image_id} deleted from S3 successfully.")
            return True
        except ClientError as e:
            logger.error(f"Error deleting image from S3: {str(e)}")
            return False

    def get_image_metadata_from_s3(self, image_id: str) -> Optional[dict]:
        try:
            response = self.s3.head_object(Bucket=self.bucket_name, Key=image_id)
            return {
                "content_type": response.get("ContentType"),
                "size": response.get("ContentLength"),
                "last_modified": response.get("LastModified").isoformat(),
            }
        except ClientError as e:
            if e.response["Error"]["Code"] == "NotFound":
                logger.warning(f"Image {image_id} not found in S3 (head_object).")
                return None
            logger.error(f"Error retrieving image metadata from S3: {str(e)}")
            return None