import json
import base64
from chalice import Chalice, Response
from src.services.image_service import ImageService
from src.services.s3_service import S3Service
from src.services.dynamodb_service import DynamoDBService
import logging

app = Chalice(app_name='instagram-image-service')
app.log.setLevel(logging.DEBUG)

s3_service = S3Service()
dynamodb_service = DynamoDBService()
image_service = ImageService(s3_service, dynamodb_service)

@app.route('/images', methods=['POST'], content_types=['application/json', 'image/jpeg', 'image/png'])
def upload_image():
    try:
        request = app.current_request
        content_type = request.headers.get('content-type')
        user_id = request.headers.get('x-user-id') # Assuming user_id is passed in headers
        file_name = request.headers.get('x-file-name', 'untitled')
        tags_str = request.headers.get('x-tags')
        tags = [tag.strip() for tag in tags_str.split(',')] if tags_str else []

        if not user_id:
            return Response(body=json.dumps({'error': 'x-user-id header is required'}), status_code=400)

        if 'image' in content_type:
            image_content = request.raw_body
        elif content_type == 'application/json':
            body = app.current_request.json_body
            image_content_base64 = body.get('image_content')
            file_name = body.get('file_name', file_name)
            content_type = body.get('content_type', content_type)
            tags = body.get('tags', tags)
            if not image_content_base64:
                return Response(body=json.dumps({'error': 'image_content is required in JSON body'}), status_code=400)
            image_content = base64.b64decode(image_content_base64)
        else:
            return Response(body=json.dumps({'error': 'Unsupported Content-Type'}), status_code=415)

        metadata = image_service.upload_image(user_id, file_name, content_type, image_content, tags)

        if metadata:
            return Response(body=json.dumps(metadata.to_dict()), status_code=201)
        else:
            return Response(body=json.dumps({'error': 'Failed to upload image'}), status_code=500)
    except Exception as e:
        app.log.error(f"Error uploading image: {str(e)}")
        return Response(body=json.dumps({'error': 'Internal server error'}), status_code=500)

def lambda_handler(event, context):
    return app(event, context)