import pytest
import boto3
import json
import base64
from moto import mock_s3, mock_dynamodb
from src.services.image_service import ImageService
from src.models.image_metadata import ImageMetadata
from datetime import datetime


@mock_s3
@mock_dynamodb
class TestImageServiceIntegration:
    """Integration tests for ImageService with mocked AWS services"""
    
    def setup_method(self, method):
        """Setup test environment"""
        # Create S3 bucket
        self.s3_client = boto3.client('s3', region_name='us-east-1')
        self.s3_client.create_bucket(Bucket='test-bucket')
        
        # Create DynamoDB table
        self.dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        self.table = self.dynamodb.create_table(
            TableName='ImageMetadata',
            KeySchema=[
                {'AttributeName': 'image_id', 'KeyType': 'HASH'},
            ],
            AttributeDefinitions=[
                {'AttributeName': 'image_id', 'AttributeType': 'S'},
                {'AttributeName': 'user_id', 'AttributeType': 'S'},
                {'AttributeName': 'upload_date', 'AttributeType': 'S'},
            ],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5},
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'UserIdUploadDateIndex',
                    'KeySchema': [
                        {'AttributeName': 'user_id', 'KeyType': 'HASH'},
                        {'AttributeName': 'upload_date', 'KeyType': 'RANGE'},
                    ],
                    'Projection': {'ProjectionType': 'ALL'},
                    'ProvisionedThroughput': {'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5},
                },
            ],
        )
        
        # Wait for table to be created
        self.table.wait_until_exists()
        
        # Create services
        from src.services.s3_service import S3Service
        from src.services.dynamodb_service import DynamoDBService
        
        self.s3_service = S3Service(bucket_name='test-bucket')
        self.dynamodb_service = DynamoDBService(table_name='ImageMetadata')
        self.image_service = ImageService(self.s3_service, self.dynamodb_service)
    
    def test_upload_and_retrieve_image(self):
        """Test complete upload and retrieve workflow"""
        # Upload image
        user_id = "user123"
        file_name = "test.jpg"
        content_type = "image/jpeg"
        image_content = b"test image data"
        tags = ["test", "integration"]
        
        metadata = self.image_service.upload_image(
            user_id, file_name, content_type, image_content, tags
        )
        
        # Verify upload
        assert metadata is not None
        assert metadata.user_id == user_id
        assert metadata.file_name == file_name
        assert metadata.content_type == content_type
        assert metadata.size == len(image_content)
        assert metadata.tags == tags
        
        # Retrieve metadata
        retrieved_metadata = self.image_service.get_image_metadata(metadata.image_id)
        assert retrieved_metadata is not None
        assert retrieved_metadata.image_id == metadata.image_id
        assert retrieved_metadata.user_id == user_id
        
        # Retrieve image content
        retrieved_content = self.image_service.get_image_content(metadata.image_id)
        assert retrieved_content == image_content
        
        # Generate download URL
        download_url = self.image_service.get_image_download_url(metadata.image_id)
        assert download_url is not None
        assert download_url.startswith('http')
    
    def test_list_images_by_user(self):
        """Test listing images by user"""
        # Upload multiple images for different users
        user1_images = []
        user2_images = []
        
        for i in range(3):
            # User 1 images
            metadata1 = self.image_service.upload_image(
                "user1", f"image{i}.jpg", "image/jpeg", f"user1_image{i}".encode(), ["user1"]
            )
            user1_images.append(metadata1)
            
            # User 2 images
            metadata2 = self.image_service.upload_image(
                "user2", f"image{i}.jpg", "image/jpeg", f"user2_image{i}".encode(), ["user2"]
            )
            user2_images.append(metadata2)
        
        # List user1 images
        user1_list, _ = self.image_service.list_images(user_id="user1")
        assert len(user1_list) == 3
        for img in user1_list:
            assert img.user_id == "user1"
        
        # List user2 images
        user2_list, _ = self.image_service.list_images(user_id="user2")
        assert len(user2_list) == 3
        for img in user2_list:
            assert img.user_id == "user2"
        
        # List all images
        all_images, _ = self.image_service.list_images()
        assert len(all_images) == 6
    
    def test_list_images_with_filters(self):
        """Test listing images with various filters"""
        # Upload images with different properties
        images = []
        
        # JPEG image
        jpeg_metadata = self.image_service.upload_image(
            "user1", "test.jpg", "image/jpeg", b"jpeg data", ["vacation", "beach"]
        )
        images.append(jpeg_metadata)
        
        # PNG image
        png_metadata = self.image_service.upload_image(
            "user1", "test.png", "image/png", b"png data", ["work", "presentation"]
        )
        images.append(png_metadata)
        
        # Large image
        large_data = b"x" * 5000  # 5KB
        large_metadata = self.image_service.upload_image(
            "user1", "large.jpg", "image/jpeg", large_data, ["vacation"]
        )
        images.append(large_metadata)
        
        # Filter by content type
        jpeg_images, _ = self.image_service.list_images(content_type="image/jpeg")
        assert len(jpeg_images) == 2  # jpeg and large jpeg
        
        png_images, _ = self.image_service.list_images(content_type="image/png")
        assert len(png_images) == 1
        
        # Filter by tags
        vacation_images, _ = self.image_service.list_images(tags=["vacation"])
        assert len(vacation_images) == 2  # jpeg and large jpeg
        
        work_images, _ = self.image_service.list_images(tags=["work"])
        assert len(work_images) == 1
        
        # Filter by size
        large_images, _ = self.image_service.list_images(min_size=4000)
        assert len(large_images) == 1
        
        small_images, _ = self.image_service.list_images(max_size=1000)
        assert len(small_images) == 2  # jpeg and png
    
    def test_pagination(self):
        """Test pagination functionality"""
        # Upload multiple images
        images = []
        for i in range(5):
            metadata = self.image_service.upload_image(
                "user1", f"image{i}.jpg", "image/jpeg", f"data{i}".encode(), ["test"]
            )
            images.append(metadata)
        
        # Test pagination with limit
        page1, next_key = self.image_service.list_images(user_id="user1", limit=2)
        assert len(page1) == 2
        assert next_key is not None
        
        # Get next page
        page2, next_key2 = self.image_service.list_images(
            user_id="user1", limit=2, last_evaluated_key=next_key
        )
        assert len(page2) == 2
        assert next_key2 is not None
        
        # Get remaining pages
        page3, next_key3 = self.image_service.list_images(
            user_id="user1", limit=2, last_evaluated_key=next_key2
        )
        assert len(page3) == 1
        assert next_key3 is None
    
    def test_delete_image(self):
        """Test image deletion"""
        # Upload image
        metadata = self.image_service.upload_image(
            "user1", "test.jpg", "image/jpeg", b"test data", ["test"]
        )
        
        # Verify image exists
        retrieved = self.image_service.get_image_metadata(metadata.image_id)
        assert retrieved is not None
        
        # Delete image
        result = self.image_service.delete_image(metadata.image_id)
        assert result is True
        
        # Verify image is deleted
        retrieved_after = self.image_service.get_image_metadata(metadata.image_id)
        assert retrieved_after is None
        
        # Verify image content is deleted
        content_after = self.image_service.get_image_content(metadata.image_id)
        assert content_after is None
    
    def test_error_handling(self):
        """Test error handling scenarios"""
        # Test getting non-existent image
        metadata = self.image_service.get_image_metadata("non-existent")
        assert metadata is None
        
        # Test getting download URL for non-existent image
        download_url = self.image_service.get_image_download_url("non-existent")
        assert download_url is None
        
        # Test deleting non-existent image
        result = self.image_service.delete_image("non-existent")
        assert result is False
    
    def test_image_metadata_serialization(self):
        """Test image metadata serialization and deserialization"""
        # Create metadata
        original_metadata = ImageMetadata(
            image_id="test-id",
            user_id="user123",
            file_name="test.jpg",
            content_type="image/jpeg",
            size=1024,
            tags=["test", "serialization"],
            upload_date=datetime(2025, 9, 28, 12, 0, 0),
            last_modified=datetime(2025, 9, 28, 12, 0, 0)
        )
        
        # Test to_dict serialization
        metadata_dict = original_metadata.to_dict()
        assert isinstance(metadata_dict, dict)
        assert metadata_dict['image_id'] == "test-id"
        assert metadata_dict['user_id'] == "user123"
        assert metadata_dict['tags'] == ["test", "serialization"]
        
        # Test from_dict deserialization
        # Simulate DynamoDB item with Decimal types
        import decimal
        dynamodb_item = {
            'image_id': 'test-id',
            'user_id': 'user123',
            'file_name': 'test.jpg',
            'content_type': 'image/jpeg',
            'size': decimal.Decimal('1024'),
            'tags': ['test', 'serialization'],
            'upload_date': '2025-09-28T12:00:00',
            'last_modified': '2025-09-28T12:00:00'
        }
        
        deserialized_metadata = ImageMetadata.from_dict(dynamodb_item)
        assert deserialized_metadata is not None
        assert deserialized_metadata.image_id == "test-id"
        assert deserialized_metadata.size == 1024  # Should be converted from Decimal
        assert deserialized_metadata.tags == ["test", "serialization"]