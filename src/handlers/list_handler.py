import json
from chalice import Chalice, Response
from src.services.image_service import ImageService
from src.services.s3_service import S3Service
from src.services.dynamodb_service import DynamoDBService
from datetime import datetime
import logging

app = Chalice(app_name='instagram-image-service')
app.log.setLevel(logging.DEBUG)

s3_service = S3Service()
dynamodb_service = DynamoDBService()
image_service = ImageService(s3_service, dynamodb_service)

@app.route('/images', methods=['GET'])
def list_images():
    try:
        request = app.current_request
        # Handle case where query_params might be None
        query_params = request.query_params or {}
        
        user_id = query_params.get('user_id')
        content_type = query_params.get('content_type')
        limit = int(query_params.get('limit', 10))
        last_evaluated_key = query_params.get('last_evaluated_key')
        
        # Additional filters
        tags = query_params.get('tags')  # Comma-separated tags
        min_size = query_params.get('min_size')  # Minimum file size in bytes
        max_size = query_params.get('max_size')  # Maximum file size in bytes
        start_date = query_params.get('start_date')  # ISO date string
        end_date = query_params.get('end_date')  # ISO date string
        
        app.log.info(f"List request - user_id: {user_id}, content_type: {content_type}, limit: {limit}")
        
        # Parse last_evaluated_key if provided
        if last_evaluated_key:
            try:
                last_evaluated_key = json.loads(last_evaluated_key)
            except json.JSONDecodeError:
                return Response(body=json.dumps({'error': 'Invalid last_evaluated_key format'}), status_code=400)

        # Parse additional filters
        parsed_tags = [tag.strip() for tag in tags.split(',')] if tags else None
        parsed_min_size = int(min_size) if min_size else None
        parsed_max_size = int(max_size) if max_size else None
        
        # Parse date filters
        parsed_start_date = None
        parsed_end_date = None
        if start_date:
            try:
                parsed_start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            except ValueError:
                return Response(body=json.dumps({'error': 'Invalid start_date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)'}), status_code=400)
        
        if end_date:
            try:
                parsed_end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            except ValueError:
                return Response(body=json.dumps({'error': 'Invalid end_date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)'}), status_code=400)

        app.log.info(f"Calling image_service.list_images with filters")
        images, next_key = image_service.list_images(
            user_id=user_id, 
            content_type=content_type, 
            limit=limit, 
            last_evaluated_key=last_evaluated_key,
            tags=parsed_tags,
            min_size=parsed_min_size,
            max_size=parsed_max_size,
            start_date=parsed_start_date,
            end_date=parsed_end_date
        )
        
        app.log.info(f"Received {len(images)} images from service")
        
        # Convert images to dicts safely
        image_dicts = []
        for image in images:
            try:
                image_dict = image.to_dict()
                image_dicts.append(image_dict)
                app.log.info(f"Converted image {image.image_id} to dict")
            except Exception as e:
                app.log.error(f"Error converting image {image.image_id} to dict: {e}")
                continue
        
        # Handle last_evaluated_key serialization
        serializable_next_key = None
        if next_key:
            try:
                # Convert any Decimal objects to int/float for JSON serialization
                serializable_next_key = {}
                for key, value in next_key.items():
                    if hasattr(value, 'isoformat'):  # datetime object
                        serializable_next_key[key] = value.isoformat()
                    elif hasattr(value, '__int__'):  # Decimal or numeric
                        serializable_next_key[key] = int(value)
                    else:
                        serializable_next_key[key] = str(value)
                app.log.info(f"Serialized last_evaluated_key: {serializable_next_key}")
            except Exception as e:
                app.log.error(f"Error serializing last_evaluated_key: {e}")
                serializable_next_key = None
        
        result = {
            'images': image_dicts,
            'last_evaluated_key': serializable_next_key,
            'filters_applied': {
                'user_id': user_id,
                'content_type': content_type,
                'tags': parsed_tags,
                'min_size': parsed_min_size,
                'max_size': parsed_max_size,
                'start_date': start_date,
                'end_date': end_date
            },
            'total_found': len(image_dicts)
        }
        
        app.log.info(f"Prepared result with {len(image_dicts)} images")
        
        try:
            response_body = json.dumps(result)
            app.log.info(f"Successfully serialized response to JSON")
            return Response(body=response_body, status_code=200)
        except Exception as e:
            app.log.error(f"Error serializing response to JSON: {e}")
            return Response(body=json.dumps({'error': 'Failed to serialize response'}), status_code=500)
            
    except Exception as e:
        app.log.error(f"Error listing images: {str(e)}")
        import traceback
        app.log.error(f"Traceback: {traceback.format_exc()}")
        return Response(body=json.dumps({'error': 'Internal server error'}), status_code=500)

def lambda_handler(event, context):
    return app(event, context)