import json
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

@app.route('/images/{image_id}/download', methods=['GET'])
def download_image(image_id):
    try:
        download_url = image_service.get_image_download_url(image_id)
        
        if download_url:
            return Response(body=json.dumps({'download_url': download_url}), status_code=200)
        else:
            return Response(body=json.dumps({'error': 'Image not found or download URL generation failed'}), status_code=404)
    except Exception as e:
        app.log.error(f"Error downloading image: {str(e)}")
        return Response(body=json.dumps({'error': 'Internal server error'}), status_code=500)

def lambda_handler(event, context):
    return app(event, context)