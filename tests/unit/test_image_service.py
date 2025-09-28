import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.services.image_service import ImageService
from src.models.image_metadata import ImageMetadata
from src.services.s3_service import S3Service
from src.services.dynamodb_service import DynamoDBService


class TestImageService:
    """Test cases for ImageService"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.s3_service = Mock(spec=S3Service)
        self.dynamodb_service = Mock(spec=DynamoDBService)
        self.image_service = ImageService(self.s3_service, self.dynamodb_service)
        
        # Add bucket_name attribute to s3_service mock
        self.s3_service.bucket_name = "test-bucket"
    
    def test_upload_image_success(self):
        """Test successful image upload"""
        # Setup
        user_id = "user123"
        file_name = "test.jpg"
        content_type = "image/jpeg"
        image_content = b"test image data"
        tags = ["test", "image"]
        
        self.s3_service.upload_image.return_value = True
        self.dynamodb_service.save_image_metadata.return_value = True
        
        # Execute
        result = self.image_service.upload_image(
            user_id, file_name, content_type, image_content, tags
        )
        
        # Verify
        assert result is not None
        assert isinstance(result, ImageMetadata)
        assert result.user_id == user_id
        assert result.file_name == file_name
        assert result.content_type == content_type
        assert result.size == len(image_content)
        assert result.tags == tags
        
        # Verify service calls
        self.s3_service.upload_image.assert_called_once()
        self.dynamodb_service.save_image_metadata.assert_called_once()
    
    def test_upload_image_s3_failure(self):
        """Test image upload with S3 failure"""
        # Setup
        user_id = "user123"
        file_name = "test.jpg"
        content_type = "image/jpeg"
        image_content = b"test image data"
        tags = ["test"]
        
        self.s3_service.upload_image.return_value = False
        
        # Execute
        result = self.image_service.upload_image(
            user_id, file_name, content_type, image_content, tags
        )
        
        # Verify
        assert result is None
        self.s3_service.upload_image.assert_called_once()
        self.dynamodb_service.save_image_metadata.assert_not_called()
    
    def test_upload_image_dynamodb_failure(self):
        """Test image upload with DynamoDB failure"""
        # Setup
        user_id = "user123"
        file_name = "test.jpg"
        content_type = "image/jpeg"
        image_content = b"test image data"
        tags = ["test"]
        
        self.s3_service.upload_image.return_value = True
        self.dynamodb_service.save_image_metadata.return_value = False
        
        # Execute
        result = self.image_service.upload_image(
            user_id, file_name, content_type, image_content, tags
        )
        
        # Verify
        assert result is None
        self.s3_service.upload_image.assert_called_once()
        self.dynamodb_service.save_image_metadata.assert_called_once()
        # Verify rollback
        self.s3_service.delete_image.assert_called_once()
    
    def test_get_image_metadata_success(self):
        """Test successful metadata retrieval"""
        # Setup
        image_id = "test-id"
        expected_metadata = ImageMetadata(
            image_id=image_id,
            user_id="user123",
            file_name="test.jpg",
            content_type="image/jpeg",
            size=1024,
            tags=["test"]
        )
        self.dynamodb_service.get_image_metadata.return_value = expected_metadata
        
        # Execute
        result = self.image_service.get_image_metadata(image_id)
        
        # Verify
        assert result == expected_metadata
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
    
    def test_get_image_metadata_not_found(self):
        """Test metadata retrieval for non-existent image"""
        # Setup
        image_id = "non-existent"
        self.dynamodb_service.get_image_metadata.return_value = None
        
        # Execute
        result = self.image_service.get_image_metadata(image_id)
        
        # Verify
        assert result is None
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
    
    def test_get_image_download_url_success(self):
        """Test successful download URL generation"""
        # Setup
        image_id = "test-id"
        expected_url = "https://test-url.com"
        metadata = ImageMetadata(
            image_id=image_id,
            user_id="user123",
            file_name="test.jpg",
            content_type="image/jpeg",
            size=1024
        )
        self.dynamodb_service.get_image_metadata.return_value = metadata
        self.s3_service.generate_presigned_url.return_value = expected_url
        
        # Execute
        result = self.image_service.get_image_download_url(image_id)
        
        # Verify
        assert result == expected_url
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.generate_presigned_url.assert_called_once_with(image_id)
    
    def test_get_image_download_url_not_found(self):
        """Test download URL generation for non-existent image"""
        # Setup
        image_id = "non-existent"
        self.dynamodb_service.get_image_metadata.return_value = None
        
        # Execute
        result = self.image_service.get_image_download_url(image_id)
        
        # Verify
        assert result is None
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.generate_presigned_url.assert_not_called()
    
    def test_get_image_content_success(self):
        """Test successful image content retrieval"""
        # Setup
        image_id = "test-id"
        expected_content = b"test image data"
        metadata = ImageMetadata(
            image_id=image_id,
            user_id="user123",
            file_name="test.jpg",
            content_type="image/jpeg",
            size=1024
        )
        self.dynamodb_service.get_image_metadata.return_value = metadata
        self.s3_service.get_image.return_value = expected_content
        
        # Execute
        result = self.image_service.get_image_content(image_id)
        
        # Verify
        assert result == expected_content
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.get_image.assert_called_once_with(image_id)
    
    def test_get_image_content_not_found(self):
        """Test image content retrieval for non-existent image"""
        # Setup
        image_id = "non-existent"
        self.dynamodb_service.get_image_metadata.return_value = None
        
        # Execute
        result = self.image_service.get_image_content(image_id)
        
        # Verify
        assert result is None
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.get_image.assert_not_called()
    
    def test_list_images_success(self):
        """Test successful image listing"""
        # Setup
        user_id = "user123"
        expected_images = [
            ImageMetadata(
                image_id="id1",
                user_id=user_id,
                file_name="test1.jpg",
                content_type="image/jpeg",
                size=1024,
                tags=["test"]
            ),
            ImageMetadata(
                image_id="id2",
                user_id=user_id,
                file_name="test2.jpg",
                content_type="image/jpeg",
                size=2048,
                tags=["test", "image"]
            )
        ]
        next_key = {"image_id": "id2"}
        
        self.dynamodb_service.list_image_metadata.return_value = (expected_images, next_key)
        
        # Execute
        images, last_key = self.image_service.list_images(user_id=user_id)
        
        # Verify
        assert images == expected_images
        assert last_key == next_key
        # Verify the call was made with positional arguments
        self.dynamodb_service.list_image_metadata.assert_called_once_with(
            user_id, None, 10, None, None, None, None, None, None
        )
    
    def test_list_images_with_filters(self):
        """Test image listing with filters"""
        # Setup
        user_id = "user123"
        content_type = "image/jpeg"
        tags = ["vacation", "beach"]
        min_size = 1024
        max_size = 10485760
        start_date = datetime(2025, 1, 1)
        end_date = datetime(2025, 12, 31)
        limit = 5
        
        expected_images = []
        self.dynamodb_service.list_image_metadata.return_value = (expected_images, None)
        
        # Execute
        images, last_key = self.image_service.list_images(
            user_id=user_id,
            content_type=content_type,
            tags=tags,
            min_size=min_size,
            max_size=max_size,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
        # Verify
        assert images == expected_images
        assert last_key is None
        # Verify the call was made with positional arguments
        self.dynamodb_service.list_image_metadata.assert_called_once_with(
            user_id, content_type, limit, None, tags, min_size, max_size, start_date, end_date
        )
    
    def test_delete_image_success(self):
        """Test successful image deletion"""
        # Setup
        image_id = "test-id"
        metadata = ImageMetadata(
            image_id=image_id,
            user_id="user123",
            file_name="test.jpg",
            content_type="image/jpeg",
            size=1024
        )
        self.dynamodb_service.get_image_metadata.return_value = metadata
        self.s3_service.delete_image.return_value = True
        self.dynamodb_service.delete_image_metadata.return_value = True
        
        # Execute
        result = self.image_service.delete_image(image_id)
        
        # Verify
        assert result is True
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.delete_image.assert_called_once_with(image_id)
        self.dynamodb_service.delete_image_metadata.assert_called_once_with(image_id)
    
    def test_delete_image_not_found(self):
        """Test deletion of non-existent image"""
        # Setup
        image_id = "non-existent"
        self.dynamodb_service.get_image_metadata.return_value = None
        
        # Execute
        result = self.image_service.delete_image(image_id)
        
        # Verify
        assert result is False
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.delete_image.assert_not_called()
        self.dynamodb_service.delete_image_metadata.assert_not_called()
    
    def test_delete_image_partial_failure(self):
        """Test image deletion with partial failure"""
        # Setup
        image_id = "test-id"
        metadata = ImageMetadata(
            image_id=image_id,
            user_id="user123",
            file_name="test.jpg",
            content_type="image/jpeg",
            size=1024
        )
        self.dynamodb_service.get_image_metadata.return_value = metadata
        self.s3_service.delete_image.return_value = True
        self.dynamodb_service.delete_image_metadata.return_value = False
        
        # Execute
        result = self.image_service.delete_image(image_id)
        
        # Verify
        assert result is False
        self.dynamodb_service.get_image_metadata.assert_called_once_with(image_id)
        self.s3_service.delete_image.assert_called_once_with(image_id)
        self.dynamodb_service.delete_image_metadata.assert_called_once_with(image_id)