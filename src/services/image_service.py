import uuid
from typing import List, Optional
from datetime import datetime
from src.models.image_metadata import ImageMetadata
from src.services.s3_service import S3Service
from src.services.dynamodb_service import DynamoDBService
import logging

logger = logging.getLogger(__name__)

class ImageService:
    def __init__(self, s3_service: S3Service, dynamodb_service: DynamoDBService):
        self.s3_service = s3_service
        self.dynamodb_service = dynamodb_service

    def upload_image(self, user_id: str, file_name: str, content_type: str, 
                    image_content: bytes, tags: Optional[List[str]] = None) -> Optional[ImageMetadata]:
        image_id = str(uuid.uuid4())
        size = len(image_content)
        upload_date = datetime.utcnow()

        metadata = ImageMetadata(
            image_id=image_id,
            user_id=user_id,
            file_name=file_name,
            content_type=content_type,
            size=size,
            tags=tags,
            upload_date=upload_date,
            last_modified=upload_date,
        )

        if not self.s3_service.upload_image(image_id, image_content, content_type):
            logger.error(f"Failed to upload image content for {image_id} to S3.")
            return None

        if not self.dynamodb_service.save_image_metadata(metadata):
            logger.error(f"Failed to save image metadata for {image_id} to DynamoDB. Attempting to delete S3 object.")
            self.s3_service.delete_image(image_id) # Rollback S3 upload
            return None

        logger.info(f"Image {image_id} uploaded and metadata saved successfully.")
        return metadata

    def get_image_metadata(self, image_id: str) -> Optional[ImageMetadata]:
        return self.dynamodb_service.get_image_metadata(image_id)

    def get_image_download_url(self, image_id: str) -> Optional[str]:
        # First, check if metadata exists to confirm the image is registered
        metadata = self.dynamodb_service.get_image_metadata(image_id)
        if not metadata:
            logger.warning(f"Metadata for image {image_id} not found, cannot generate download URL.")
            return None
        return self.s3_service.generate_presigned_url(image_id)

    def get_image_content(self, image_id: str) -> Optional[bytes]:
        # First, check if metadata exists to confirm the image is registered
        metadata = self.dynamodb_service.get_image_metadata(image_id)
        if not metadata:
            logger.warning(f"Metadata for image {image_id} not found, cannot retrieve image content.")
            return None
        return self.s3_service.get_image(image_id)

    def list_images(self, user_id: Optional[str] = None, content_type: Optional[str] = None, 
                   limit: int = 10, last_evaluated_key: Optional[dict] = None,
                   tags: Optional[List[str]] = None, min_size: Optional[int] = None,
                   max_size: Optional[int] = None, start_date: Optional[datetime] = None,
                   end_date: Optional[datetime] = None) -> tuple[List[ImageMetadata], Optional[dict]]:
        return self.dynamodb_service.list_image_metadata(
            user_id, content_type, limit, last_evaluated_key,
            tags, min_size, max_size, start_date, end_date
        )

    def delete_image(self, image_id: str) -> bool:
        metadata = self.dynamodb_service.get_image_metadata(image_id)
        if not metadata:
            logger.warning(f"Image metadata for {image_id} not found. Cannot delete.")
            return False

        s3_deleted = self.s3_service.delete_image(image_id)
        dynamodb_deleted = self.dynamodb_service.delete_image_metadata(image_id)

        if s3_deleted and dynamodb_deleted:
            logger.info(f"Image {image_id} and its metadata deleted successfully.")
            return True
        else:
            logger.error(f"Failed to delete image {image_id} completely. S3 deleted: {s3_deleted}, DynamoDB deleted: {dynamodb_deleted}")
            # Depending on business logic, you might want to re-attempt or log for manual intervention
            return False