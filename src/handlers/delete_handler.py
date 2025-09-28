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

@app.route('/images/{image_id}', methods=['DELETE'])
def delete_image(image_id):
    try:
        success = image_service.delete_image(image_id)
        
        if success:
            return Response(body=json.dumps({'message': f'Image {image_id} deleted successfully'}), status_code=200)
        else:
            return Response(body=json.dumps({'error': f'Image {image_id} not found or deletion failed'}), status_code=404)
    except Exception as e:
        app.log.error(f"Error deleting image: {str(e)}")
        return Response(body=json.dumps({'error': 'Internal server error'}), status_code=500)

def lambda_handler(event, context):
    return app(event, context)