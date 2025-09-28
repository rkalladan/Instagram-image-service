# Instagram Image Service - Usage Guide

## Table of Contents

1. [Quick Start](#quick-start)
2. [Local Development Setup](#local-development-setup)
3. [API Usage Examples](#api-usage-examples)
4. [Advanced Filtering Examples](#advanced-filtering-examples)
5. [Integration Examples](#integration-examples)
6. [Troubleshooting](#troubleshooting)
7. [Production Deployment](#production-deployment)

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.7+
- curl (for testing)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd instagram-image-service
```

### 2. Start LocalStack

```bash
docker compose up -d
```

Wait for LocalStack to be ready (check logs):
```bash
docker logs instagram-localstack --tail 20
```

### 3. Deploy the Service

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Deploy to LocalStack
python3 deploy/deploy_lambda.py
```

### 4. Test the Service

```bash
python3 deploy/test_deployment.py
```

## Local Development Setup

### Environment Setup

1. **Create Virtual Environment:**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install Dependencies:**
```bash
pip install -r requirements.txt
```

3. **Environment Variables:**
```bash
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1
export S3_ENDPOINT_URL=http://localhost:4566
export DYNAMODB_ENDPOINT_URL=http://localhost:4566
export S3_BUCKET_NAME=instagram-image-service-bucket
export DYNAMODB_TABLE_NAME=ImageMetadata
```

### Docker Compose Configuration

The `docker-compose.yml` file includes:
- LocalStack for AWS services emulation
- Proper volume mounts for Lambda execution
- Environment variables for service configuration

### Project Structure

```
instagram-image-service/
├── src/
│   ├── models/
│   │   └── image_metadata.py          # Data model
│   ├── services/
│   │   ├── s3_service.py              # S3 operations
│   │   ├── dynamodb_service.py        # DynamoDB operations
│   │   └── image_service.py           # Business logic
│   └── handlers/
│       ├── upload_handler.py          # Upload endpoint
│       ├── list_handler.py            # List endpoint
│       ├── view_handler.py            # View metadata endpoint
│       ├── download_handler.py        # Download endpoint
│       └── delete_handler.py          # Delete endpoint
├── deploy/
│   ├── deploy_lambda.py               # Deployment script
│   ├── test_deployment.py             # Test script
│   └── test_dynamodb.py               # DynamoDB test
├── requirements.txt                   # Python dependencies
├── docker-compose.yml                 # LocalStack configuration
├── Makefile                          # Build commands
├── API_DOCUMENTATION.md              # API reference
└── USAGE_GUIDE.md                    # This file
```

## API Usage Examples

### 1. Upload Images

#### Upload with JSON Payload

```bash
# Prepare base64 encoded image
base64_image=$(base64 -i sample.jpg)

# Upload image
curl -X POST "http://localhost:4566/_aws/execute-api/{api-id}/dev/images" \
  -H "Content-Type: application/json" \
  -H "x-user-id: user123" \
  -H "x-file-name: sample.jpg" \
  -H "x-tags: nature,landscape" \
  -d "{
    \"image_content\": \"$base64_image\",
    \"file_name\": \"sample.jpg\",
    \"content_type\": \"image/jpeg\",
    \"tags\": [\"nature\", \"landscape\"]
  }"
```

#### Upload Direct Binary

```bash
curl -X POST "http://localhost:4566/_aws/execute-api/{api-id}/dev/images" \
  -H "Content-Type: image/jpeg" \
  -H "x-user-id: user123" \
  -H "x-file-name: sample.jpg" \
  -H "x-tags: nature,landscape" \
  --data-binary @sample.jpg
```

### 2. List Images

#### Basic Listing

```bash
# List all images
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images"

# List with limit
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?limit=5"
```

#### User-specific Images

```bash
# List images for specific user
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?user_id=user123"
```

#### Content Type Filtering

```bash
# List only JPEG images
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?content_type=image/jpeg"

# List only PNG images
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?content_type=image/png"
```

### 3. View Image Metadata

```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/{image-id}"
```

### 4. Download Images

```bash
# Get download URL
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/{image-id}/download"

# Download using the presigned URL
curl -O "$(curl -s "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/{image-id}/download" | jq -r '.download_url')"
```

### 5. Delete Images

```bash
curl -X DELETE "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/{image-id}"
```

## Advanced Filtering Examples

### 1. Tag-based Filtering

```bash
# Single tag
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?tags=vacation"

# Multiple tags (AND logic)
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?tags=vacation,beach"

# URL encoded for special characters
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?tags=vacation%2Cbeach%2Csunset"
```

### 2. Size-based Filtering

```bash
# Images larger than 1MB
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?min_size=1048576"

# Images smaller than 10MB
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?max_size=10485760"

# Size range
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?min_size=1048576&max_size=10485760"
```

### 3. Date-based Filtering

```bash
# Images uploaded today
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?start_date=2025-09-28T00:00:00Z&end_date=2025-09-28T23:59:59Z"

# Images from last week
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?start_date=2025-09-21T00:00:00Z&end_date=2025-09-28T23:59:59Z"
```

### 4. Complex Filtering

```bash
# User's JPEG images from last month with vacation tag, larger than 500KB
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?user_id=user123&content_type=image/jpeg&tags=vacation&min_size=512000&start_date=2025-08-28T00:00:00Z&end_date=2025-09-28T23:59:59Z"
```

### 5. Pagination

```bash
# First page
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?limit=2"

# Next page (using last_evaluated_key from previous response)
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?limit=2&last_evaluated_key=%7B%22image_id%22%3A%22abc123%22%7D"
```

## Integration Examples

### Python Integration

```python
import requests
import base64
import json

class InstagramImageService:
    def __init__(self, base_url, user_id):
        self.base_url = base_url
        self.user_id = user_id
    
    def upload_image(self, image_path, tags=None):
        """Upload an image file"""
        with open(image_path, 'rb') as f:
            image_data = f.read()
        
        # Encode to base64
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        headers = {
            'Content-Type': 'application/json',
            'x-user-id': self.user_id
        }
        
        data = {
            'image_content': base64_image,
            'file_name': image_path.split('/')[-1],
            'content_type': 'image/jpeg',
            'tags': tags or []
        }
        
        response = requests.post(f"{self.base_url}/images", 
                               headers=headers, json=data)
        return response.json()
    
    def list_images(self, **filters):
        """List images with optional filters"""
        params = {k: v for k, v in filters.items() if v is not None}
        response = requests.get(f"{self.base_url}/images", params=params)
        return response.json()
    
    def get_image_metadata(self, image_id):
        """Get metadata for a specific image"""
        response = requests.get(f"{self.base_url}/images/{image_id}")
        return response.json()
    
    def get_download_url(self, image_id):
        """Get download URL for an image"""
        response = requests.get(f"{self.base_url}/images/{image_id}/download")
        return response.json()
    
    def delete_image(self, image_id):
        """Delete an image"""
        response = requests.delete(f"{self.base_url}/images/{image_id}")
        return response.json()

# Usage
service = InstagramImageService("http://localhost:4566/_aws/execute-api/{api-id}/dev", "user123")

# Upload image
result = service.upload_image("sample.jpg", ["vacation", "beach"])
print(f"Uploaded image: {result['image_id']}")

# List images
images = service.list_images(user_id="user123", content_type="image/jpeg")
print(f"Found {len(images['images'])} images")

# Download image
download_info = service.get_download_url(result['image_id'])
print(f"Download URL: {download_info['download_url']}")
```

### JavaScript/Node.js Integration

```javascript
const axios = require('axios');
const fs = require('fs');

class InstagramImageService {
    constructor(baseUrl, userId) {
        this.baseUrl = baseUrl;
        this.userId = userId;
    }
    
    async uploadImage(imagePath, tags = []) {
        const imageData = fs.readFileSync(imagePath);
        const base64Image = imageData.toString('base64');
        
        const response = await axios.post(`${this.baseUrl}/images`, {
            image_content: base64Image,
            file_name: imagePath.split('/').pop(),
            content_type: 'image/jpeg',
            tags: tags
        }, {
            headers: {
                'Content-Type': 'application/json',
                'x-user-id': this.userId
            }
        });
        
        return response.data;
    }
    
    async listImages(filters = {}) {
        const params = Object.fromEntries(
            Object.entries(filters).filter(([_, v]) => v !== null)
        );
        
        const response = await axios.get(`${this.baseUrl}/images`, { params });
        return response.data;
    }
    
    async getImageMetadata(imageId) {
        const response = await axios.get(`${this.baseUrl}/images/${imageId}`);
        return response.data;
    }
    
    async getDownloadUrl(imageId) {
        const response = await axios.get(`${this.baseUrl}/images/${imageId}/download`);
        return response.data;
    }
    
    async deleteImage(imageId) {
        const response = await axios.delete(`${this.baseUrl}/images/${imageId}`);
        return response.data;
    }
}

// Usage
const service = new InstagramImageService("http://localhost:4566/_aws/execute-api/{api-id}/dev", "user123");

// Upload image
service.uploadImage("sample.jpg", ["vacation", "beach"])
    .then(result => console.log(`Uploaded image: ${result.image_id}`))
    .catch(console.error);

// List images
service.listImages({ user_id: "user123", content_type: "image/jpeg" })
    .then(images => console.log(`Found ${images.images.length} images`))
    .catch(console.error);
```

## Troubleshooting

### Common Issues

#### 1. LocalStack Not Ready

**Symptoms:** Connection refused or timeout errors

**Solution:**
```bash
# Check LocalStack status
docker logs instagram-localstack --tail 20

# Wait for "Ready" message
# If not ready, restart
docker compose down
docker compose up -d
```

#### 2. Lambda Function Not Found

**Symptoms:** 500 Internal Server Error

**Solution:**
```bash
# Redeploy Lambda functions
python3 deploy/deploy_lambda.py

# Check deployment logs
docker logs instagram-localstack --tail 50 | grep -i error
```

#### 3. DynamoDB Table Not Found

**Symptoms:** "Table not found" errors

**Solution:**
```bash
# Check if table exists
python3 deploy/test_dynamodb.py

# If not, redeploy
python3 deploy/deploy_lambda.py
```

#### 4. S3 Bucket Not Found

**Symptoms:** "Bucket not found" errors

**Solution:**
```bash
# Check S3 status
curl -X GET "http://localhost:4566/s3/instagram-image-service-bucket"

# If not found, redeploy
python3 deploy/deploy_lambda.py
```

#### 5. JSON Serialization Errors

**Symptoms:** "Object of type Decimal is not JSON serializable"

**Solution:** This should be fixed in the current version. If you see this error, ensure you're using the latest code.

### Debugging

#### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

#### Check Lambda Logs

```bash
docker logs instagram-localstack --tail 100 | grep -A 10 -B 5 "list-handler"
```

#### Test Individual Components

```bash
# Test DynamoDB
python3 deploy/test_dynamodb.py

# Test S3
curl -X GET "http://localhost:4566/s3/instagram-image-service-bucket"

# Test API Gateway
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images"
```

## Production Deployment

### AWS Deployment

1. **Create AWS Resources:**
   - S3 bucket for image storage
   - DynamoDB table for metadata
   - IAM roles and policies
   - Lambda functions
   - API Gateway

2. **Environment Variables:**
```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1
export S3_BUCKET_NAME=your-bucket-name
export DYNAMODB_TABLE_NAME=ImageMetadata
```

3. **Deploy:**
```bash
# Update deploy_lambda.py to use real AWS endpoints
python3 deploy/deploy_lambda.py
```

### Security Considerations

1. **Authentication:** Implement proper user authentication
2. **Authorization:** Add access control for image operations
3. **Input Validation:** Validate all input parameters
4. **File Type Validation:** Restrict allowed file types
5. **Size Limits:** Implement file size restrictions
6. **CORS:** Configure CORS for web applications

### Monitoring

1. **CloudWatch Logs:** Monitor Lambda function logs
2. **CloudWatch Metrics:** Track API usage and errors
3. **S3 Access Logs:** Monitor image access patterns
4. **DynamoDB Metrics:** Track database performance

### Scaling

1. **Lambda Concurrency:** Configure appropriate concurrency limits
2. **DynamoDB Capacity:** Set up auto-scaling
3. **S3 Transfer Acceleration:** Enable for faster uploads
4. **CDN:** Consider CloudFront for image delivery

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the API documentation
3. Check LocalStack logs
4. Test individual components
5. Create an issue in the repository

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request