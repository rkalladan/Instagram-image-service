import boto3
import zipfile
import io
import os
import json

# Configure for LocalStack
os.environ["AWS_ACCESS_KEY_ID"] = "test"
os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"

lambda_client = boto3.client('lambda', endpoint_url='http://localhost:4566')
apigateway_client = boto3.client('apigateway', endpoint_url='http://localhost:4566')

def create_lambda_package():
    """Create a deployment package for Lambda functions"""
    package = io.BytesIO()
    
    with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Add source code
        for root, dirs, files in os.walk('src'):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    arc_path = file_path
                    zip_file.write(file_path, arc_path)
        
        # Add ALL dependencies (not just .py files)
        venv_path = 'venv/lib/python3.9/site-packages'
        if os.path.exists(venv_path):
            for root, dirs, files in os.walk(venv_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    # Skip __pycache__ and .pyc files
                    if '__pycache__' in file_path or file.endswith('.pyc'):
                        continue
                    arc_path = file_path.replace(venv_path + '/', '')
                    zip_file.write(file_path, arc_path)
    
    package.seek(0)
    return package.getvalue()

def deploy_lambda_function(function_name, handler_path, description):
    """Deploy a Lambda function"""
    print(f"Deploying {function_name}...")
    
    # Create deployment package
    package = create_lambda_package()
    
    try:
        # Try to update existing function
        lambda_client.update_function_code(
            FunctionName=function_name,
            ZipFile=package
        )
        print(f"Updated {function_name}")
    except lambda_client.exceptions.ResourceNotFoundException:
        # Create new function
        lambda_client.create_function(
            FunctionName=function_name,
            Runtime='python3.9',
            Role='arn:aws:iam::000000000000:role/lambda-role',  # Dummy role for LocalStack
            Handler=handler_path,
            Code={'ZipFile': package},
            Description=description,
            Timeout=30,
            MemorySize=128,
            Environment={
                'Variables': {
                    'S3_BUCKET_NAME': 'instagram-images-bucket',
                    'DYNAMODB_TABLE_NAME': 'ImageMetadata',
                    'S3_ENDPOINT_URL': 'http://localhost:4566',
                    'DYNAMODB_ENDPOINT_URL': 'http://localhost:4566'
                }
            }
        )
        print(f"Created {function_name}")

def create_api_gateway():
    """Create API Gateway and connect to Lambda functions"""
    print("Creating API Gateway...")
    
    # Create REST API
    api_response = apigateway_client.create_rest_api(
        name='instagram-image-service',
        description='Instagram Image Service API'
    )
    api_id = api_response['id']
    
    # Get root resource
    resources = apigateway_client.get_resources(restApiId=api_id)
    root_resource_id = None
    for resource in resources['items']:
        if resource['path'] == '/':
            root_resource_id = resource['id']
            break
    
    # Create /images resource
    images_resource = apigateway_client.create_resource(
        restApiId=api_id,
        parentId=root_resource_id,
        pathPart='images'
    )
    images_resource_id = images_resource['id']
    
    # Create /{image_id} resource
    image_id_resource = apigateway_client.create_resource(
        restApiId=api_id,
        parentId=images_resource_id,
        pathPart='{image_id}'
    )
    image_id_resource_id = image_id_resource['id']
    
    # Create /{image_id}/download resource
    download_resource = apigateway_client.create_resource(
        restApiId=api_id,
        parentId=image_id_resource_id,
        pathPart='download'
    )
    download_resource_id = download_resource['id']
    
    # Configure methods and integrations
    functions = {
        'upload-handler': 'src.handlers.upload_handler.lambda_handler',
        'list-handler': 'src.handlers.list_handler.lambda_handler',
        'view-handler': 'src.handlers.view_handler.lambda_handler',
        'download-handler': 'src.handlers.download_handler.lambda_handler',
        'delete-handler': 'src.handlers.delete_handler.lambda_handler'
    }
    
    # Deploy Lambda functions
    for func_name, handler_path in functions.items():
        deploy_lambda_function(func_name, handler_path, f'{func_name} for Instagram Image Service')
    
    # Configure API Gateway methods
    # POST /images
    apigateway_client.put_method(
        restApiId=api_id,
        resourceId=images_resource_id,
        httpMethod='POST',
        authorizationType='NONE'
    )
    apigateway_client.put_integration(
        restApiId=api_id,
        resourceId=images_resource_id,
        httpMethod='POST',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:upload-handler/invocations'
    )
    
    # GET /images
    apigateway_client.put_method(
        restApiId=api_id,
        resourceId=images_resource_id,
        httpMethod='GET',
        authorizationType='NONE'
    )
    apigateway_client.put_integration(
        restApiId=api_id,
        resourceId=images_resource_id,
        httpMethod='GET',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:list-handler/invocations'
    )
    
    # GET /images/{image_id}
    apigateway_client.put_method(
        restApiId=api_id,
        resourceId=image_id_resource_id,
        httpMethod='GET',
        authorizationType='NONE'
    )
    apigateway_client.put_integration(
        restApiId=api_id,
        resourceId=image_id_resource_id,
        httpMethod='GET',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:view-handler/invocations'
    )
    
    # GET /images/{image_id}/download
    apigateway_client.put_method(
        restApiId=api_id,
        resourceId=download_resource_id,
        httpMethod='GET',
        authorizationType='NONE'
    )
    apigateway_client.put_integration(
        restApiId=api_id,
        resourceId=download_resource_id,
        httpMethod='GET',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:download-handler/invocations'
    )
    
    # DELETE /images/{image_id}
    apigateway_client.put_method(
        restApiId=api_id,
        resourceId=image_id_resource_id,
        httpMethod='DELETE',
        authorizationType='NONE'
    )
    apigateway_client.put_integration(
        restApiId=api_id,
        resourceId=image_id_resource_id,
        httpMethod='DELETE',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:delete-handler/invocations'
    )
    
    # Deploy API
    apigateway_client.create_deployment(
        restApiId=api_id,
        stageName='dev'
    )
    
    print(f"API Gateway created successfully!")
    print(f"API ID: {api_id}")
    print(f"Base URL: http://localhost:4566/restapis/{api_id}/dev/_user_request_/")
    
    return api_id

if __name__ == "__main__":
    create_api_gateway()
    print("\n🎉 Deployment completed successfully!")
    print("\nAPI Endpoints:")
    print("POST   http://localhost:4566/restapis/{api_id}/dev/_user_request_/images")
    print("GET    http://localhost:4566/restapis/{api_id}/dev/_user_request_/images")
    print("GET    http://localhost:4566/restapis/{api_id}/dev/_user_request_/images/{image_id}")
    print("GET    http://localhost:4566/restapis/{api_id}/dev/_user_request_/images/{image_id}/download")
    print("DELETE http://localhost:4566/restapis/{api_id}/dev/_user_request_/images/{image_id}")