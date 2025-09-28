import os
import boto3
from botocore.exceptions import ClientError
from src.models.image_metadata import ImageMetadata
from typing import Optional, List, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class DynamoDBService:
    def __init__(self, table_name: str = None):
        self.table_name = table_name or os.environ.get("DYNAMODB_TABLE_NAME", "ImageMetadata")
        self.dynamodb = boto3.resource("dynamodb", endpoint_url=os.environ.get("DYNAMODB_ENDPOINT_URL"))
        self.table = self.dynamodb.Table(self.table_name)

    def create_table(self):
        try:
            self.dynamodb.create_table(
                TableName=self.table_name,
                KeySchema=[
                    {"AttributeName": "image_id", "KeyType": "HASH"},
                ],
                AttributeDefinitions=[
                    {"AttributeName": "image_id", "AttributeType": "S"},
                    {"AttributeName": "user_id", "AttributeType": "S"},
                    {"AttributeName": "upload_date", "AttributeType": "S"},
                    {"AttributeName": "content_type", "AttributeType": "S"},
                ],
                ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
                GlobalSecondaryIndexes=[
                    {
                        "IndexName": "UserIdUploadDateIndex",
                        "KeySchema": [
                            {"AttributeName": "user_id", "KeyType": "HASH"},
                            {"AttributeName": "upload_date", "KeyType": "RANGE"},
                        ],
                        "Projection": {"ProjectionType": "ALL"},
                        "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
                    },
                    {
                        "IndexName": "ContentTypeIndex",
                        "KeySchema": [
                            {"AttributeName": "content_type", "KeyType": "HASH"},
                        ],
                        "Projection": {"ProjectionType": "ALL"},
                        "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
                    },
                ],
            )
            self.table.wait_until_exists()
            logger.info(f"Table {self.table_name} created successfully.")
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceInUseException":
                logger.info(f"Table {self.table_name} already exists.")
                return True
            logger.error(f"Error creating DynamoDB table: {str(e)}")
            return False

    def save_image_metadata(self, metadata: ImageMetadata) -> bool:
        try:
            self.table.put_item(Item=metadata.to_dict())
            logger.info(f"Metadata for image {metadata.image_id} saved successfully.")
            return True
        except ClientError as e:
            logger.error(f"Error saving image metadata: {str(e)}")
            return False

    def get_image_metadata(self, image_id: str) -> Optional[ImageMetadata]:
        try:
            response = self.table.get_item(Key={"image_id": image_id})
            item = response.get("Item")
            if item:
                return ImageMetadata.from_dict(item)
            return None
        except ClientError as e:
            logger.error(f"Error retrieving image metadata: {str(e)}")
            return None

    def list_image_metadata(self, user_id: Optional[str] = None, content_type: Optional[str] = None, 
                           limit: int = 10, last_evaluated_key: Optional[dict] = None,
                           tags: Optional[List[str]] = None, min_size: Optional[int] = None,
                           max_size: Optional[int] = None, start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None) -> Tuple[List[ImageMetadata], Optional[dict]]:
        try:
            logger.info(f"Starting list_image_metadata with user_id={user_id}, content_type={content_type}, limit={limit}")
            
            scan_kwargs = {
                "Limit": limit
            }
            if last_evaluated_key:
                scan_kwargs["ExclusiveStartKey"] = last_evaluated_key

            # Build filter expression
            filter_conditions = []
            
            if user_id:
                filter_conditions.append(boto3.dynamodb.conditions.Attr("user_id").eq(user_id))
                logger.info(f"Added user_id filter: {user_id}")
            
            if content_type:
                filter_conditions.append(boto3.dynamodb.conditions.Attr("content_type").eq(content_type))
                logger.info(f"Added content_type filter: {content_type}")
            
            if tags:
                # Check if any of the provided tags exist in the image's tags
                tag_conditions = []
                for tag in tags:
                    tag_conditions.append(boto3.dynamodb.conditions.Attr("tags").contains(tag))
                if tag_conditions:
                    # OR condition for tags (image has any of the specified tags)
                    tag_filter = tag_conditions[0]
                    for condition in tag_conditions[1:]:
                        tag_filter = tag_filter | condition
                    filter_conditions.append(tag_filter)
                logger.info(f"Added tags filter: {tags}")
            
            if min_size is not None:
                filter_conditions.append(boto3.dynamodb.conditions.Attr("size").gte(min_size))
                logger.info(f"Added min_size filter: {min_size}")
            
            if max_size is not None:
                filter_conditions.append(boto3.dynamodb.conditions.Attr("size").lte(max_size))
                logger.info(f"Added max_size filter: {max_size}")
            
            if start_date:
                filter_conditions.append(boto3.dynamodb.conditions.Attr("upload_date").gte(start_date.isoformat()))
                logger.info(f"Added start_date filter: {start_date}")
            
            if end_date:
                filter_conditions.append(boto3.dynamodb.conditions.Attr("upload_date").lte(end_date.isoformat()))
                logger.info(f"Added end_date filter: {end_date}")
            
            logger.info(f"Total filter conditions: {len(filter_conditions)}")
            
            # Combine all conditions with AND
            if filter_conditions:
                filter_expression = filter_conditions[0]
                for condition in filter_conditions[1:]:
                    filter_expression = filter_expression & condition
                logger.info("Executing scan with filter expression")
                response = self.table.scan(
                    FilterExpression=filter_expression,
                    **scan_kwargs
                )
            else:
                logger.info("Executing scan without filter expression")
                response = self.table.scan(**scan_kwargs)

            logger.info(f"Scan response type: {type(response)}")
            logger.info(f"Scan response: {response}")

            # Handle case where response might be None
            if response is None:
                logger.warning("DynamoDB scan returned None response")
                return [], None

            items = response.get("Items", [])
            logger.info(f"Found {len(items)} items in DynamoDB response")
            
            image_metadata_list = []
            for item in items:
                try:
                    metadata = ImageMetadata.from_dict(item)
                    image_metadata_list.append(metadata)
                except Exception as e:
                    logger.error(f"Error converting item to ImageMetadata: {e}, item: {item}")
            
            logger.info(f"Successfully converted {len(image_metadata_list)} items to ImageMetadata")
            return image_metadata_list, response.get("LastEvaluatedKey")
        except ClientError as e:
            logger.error(f"Error listing image metadata: {str(e)}")
            return [], None
        except Exception as e:
            logger.error(f"Unexpected error in list_image_metadata: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return [], None

    def delete_image_metadata(self, image_id: str) -> bool:
        try:
            self.table.delete_item(Key={"image_id": image_id})
            logger.info(f"Metadata for image {image_id} deleted successfully.")
            return True
        except ClientError as e:
            logger.error(f"Error deleting image metadata: {str(e)}")
            return False