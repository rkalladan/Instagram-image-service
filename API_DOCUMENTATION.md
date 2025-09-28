# Instagram Image Service API Documentation

## Overview

The Instagram Image Service is a scalable serverless application built on AWS that provides APIs for uploading, storing, and managing images with metadata. The service uses AWS Lambda, API Gateway, S3, and DynamoDB to provide a robust and scalable image management solution.

## Architecture

- **API Gateway**: RESTful API endpoints
- **Lambda Functions**: Serverless compute for handling requests
- **S3**: Image storage and retrieval
- **DynamoDB**: Metadata storage with advanced filtering capabilities
- **LocalStack**: Local development environment

## Base URL

**Local Development:**
```
http://localhost:4566/_aws/execute-api/{api-id}/dev
```

**Production (when deployed to AWS):**
```
https://{api-id}.execute-api.{region}.amazonaws.com/{stage}
```

## Authentication

Currently, the service uses a simple header-based authentication system:
- Include `x-user-id` header in requests to identify the user
- No authentication required for viewing public endpoints

## API Endpoints

### 1. Upload Image

Upload an image with metadata to the service.

**Endpoint:** `POST /images`

**Content Types Supported:**
- `application/json` (with base64 encoded image)
- `image/jpeg`
- `image/png`
- `image/gif`

#### Headers

| Header | Required | Description |
|--------|----------|-------------|
| `x-user-id` | Yes | User identifier |
| `x-file-name` | No | Original filename (default: "untitled") |
| `x-tags` | No | Comma-separated tags |
| `Content-Type` | Yes | MIME type of the content |

#### Request Examples

**JSON Payload (Base64 encoded image):**
```bash
curl -X POST "http://localhost:4566/_aws/execute-api/{api-id}/dev/images" \
  -H "Content-Type: application/json" \
  -H "x-user-id: user123" \
  -H "x-file-name: vacation.jpg" \
  -H "x-tags: vacation,beach,sunset" \
  -d '{
    "image_content": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
    "file_name": "vacation.jpg",
    "content_type": "image/jpeg",
    "tags": ["vacation", "beach", "sunset"]
  }'
```

**Direct Image Upload:**
```bash
curl -X POST "http://localhost:4566/_aws/execute-api/{api-id}/dev/images" \
  -H "Content-Type: image/jpeg" \
  -H "x-user-id: user123" \
  -H "x-file-name: vacation.jpg" \
  -H "x-tags: vacation,beach,sunset" \
  --data-binary @vacation.jpg
```

#### Response

**Success (201 Created):**
```json
{
  "image_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user123",
  "file_name": "vacation.jpg",
  "content_type": "image/jpeg",
  "size": 1024,
  "tags": ["vacation", "beach", "sunset"],
  "upload_date": "2025-09-28T18:00:00.000Z",
  "last_modified": "2025-09-28T18:00:00.000Z"
}
```

**Error (400 Bad Request):**
```json
{
  "error": "x-user-id header is required"
}
```

### 2. List Images

Retrieve a list of images with advanced filtering capabilities.

**Endpoint:** `GET /images`

#### Query Parameters

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `user_id` | string | Filter by user ID | `user123` |
| `content_type` | string | Filter by MIME type | `image/jpeg` |
| `tags` | string | Comma-separated tags | `vacation,beach` |
| `min_size` | integer | Minimum file size in bytes | `1024` |
| `max_size` | integer | Maximum file size in bytes | `10485760` |
| `start_date` | string | Start date (ISO format) | `2025-09-01T00:00:00Z` |
| `end_date` | string | End date (ISO format) | `2025-09-30T23:59:59Z` |
| `limit` | integer | Number of results (default: 10) | `20` |
| `last_evaluated_key` | string | Pagination token | `{"image_id": "abc123"}` |

#### Request Examples

**List all images:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images"
```

**Filter by user:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?user_id=user123"
```

**Filter by content type:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?content_type=image/jpeg"
```

**Filter by tags:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?tags=vacation,beach"
```

**Filter by size range:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?min_size=1024&max_size=10485760"
```

**Filter by date range:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?start_date=2025-09-01T00:00:00Z&end_date=2025-09-30T23:59:59Z"
```

**Complex filtering:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?user_id=user123&content_type=image/jpeg&tags=vacation&min_size=1024&limit=5"
```

**Pagination:**
```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images?limit=5&last_evaluated_key=%7B%22image_id%22%3A%22abc123%22%7D"
```

#### Response

**Success (200 OK):**
```json
{
  "images": [
    {
      "image_id": "550e8400-e29b-41d4-a716-446655440000",
      "user_id": "user123",
      "file_name": "vacation.jpg",
      "content_type": "image/jpeg",
      "size": 1024,
      "tags": ["vacation", "beach", "sunset"],
      "upload_date": "2025-09-28T18:00:00.000Z",
      "last_modified": "2025-09-28T18:00:00.000Z"
    }
  ],
  "last_evaluated_key": {
    "image_id": "550e8400-e29b-41d4-a716-446655440000"
  },
  "filters_applied": {
    "user_id": "user123",
    "content_type": "image/jpeg",
    "tags": ["vacation", "beach"],
    "min_size": 1024,
    "max_size": null,
    "start_date": null,
    "end_date": null
  },
  "total_found": 1
}
```

### 3. View Image Metadata

Get metadata for a specific image.

**Endpoint:** `GET /images/{image_id}`

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `image_id` | string | Unique identifier of the image |

#### Request Example

```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/550e8400-e29b-41d4-a716-446655440000"
```

#### Response

**Success (200 OK):**
```json
{
  "image_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user123",
  "file_name": "vacation.jpg",
  "content_type": "image/jpeg",
  "size": 1024,
  "tags": ["vacation", "beach", "sunset"],
  "upload_date": "2025-09-28T18:00:00.000Z",
  "last_modified": "2025-09-28T18:00:00.000Z"
}
```

**Error (404 Not Found):**
```json
{
  "error": "Image not found"
}
```

### 4. Download Image

Get a presigned URL for downloading an image.

**Endpoint:** `GET /images/{image_id}/download`

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `image_id` | string | Unique identifier of the image |

#### Request Example

```bash
curl -X GET "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/550e8400-e29b-41d4-a716-446655440000/download"
```

#### Response

**Success (200 OK):**
```json
{
  "download_url": "https://s3.amazonaws.com/bucket/550e8400-e29b-41d4-a716-446655440000?AWSAccessKeyId=...&Signature=...&Expires=1759086400"
}
```

**Error (404 Not Found):**
```json
{
  "error": "Image not found or download URL generation failed"
}
```

### 5. Delete Image

Delete an image and its metadata.

**Endpoint:** `DELETE /images/{image_id}`

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `image_id` | string | Unique identifier of the image |

#### Request Example

```bash
curl -X DELETE "http://localhost:4566/_aws/execute-api/{api-id}/dev/images/550e8400-e29b-41d4-a716-446655440000"
```

#### Response

**Success (200 OK):**
```json
{
  "message": "Image 550e8400-e29b-41d4-a716-446655440000 deleted successfully"
}
```

**Error (404 Not Found):**
```json
{
  "error": "Image 550e8400-e29b-41d4-a716-446655440000 not found or deletion failed"
}
```

## Error Handling

The API uses standard HTTP status codes:

| Status Code | Description |
|-------------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 404 | Not Found |
| 415 | Unsupported Media Type |
| 500 | Internal Server Error |

### Error Response Format

```json
{
  "error": "Error description"
}
```

## Rate Limiting

Currently, there are no rate limits implemented. In production, consider implementing rate limiting based on:
- User ID
- IP address
- API key

## Pagination

The list images endpoint supports pagination using the `last_evaluated_key` parameter:

1. Make an initial request without `last_evaluated_key`
2. If the response includes a `last_evaluated_key`, use it in the next request
3. Continue until `last_evaluated_key` is null

## Filtering Capabilities

The service supports multiple filtering options that can be combined:

### User-based Filtering
- Filter images by specific user ID
- Useful for multi-tenant applications

### Content Type Filtering
- Filter by MIME type (image/jpeg, image/png, etc.)
- Useful for organizing different image formats

### Tag-based Filtering
- Filter by one or more tags
- Tags are case-sensitive
- Multiple tags are combined with AND logic

### Size-based Filtering
- Filter by minimum and maximum file size
- Useful for finding large files or optimizing storage

### Date-based Filtering
- Filter by upload date range
- Uses ISO 8601 format
- Useful for time-based queries

## Data Models

### ImageMetadata

```json
{
  "image_id": "string (UUID)",
  "user_id": "string",
  "file_name": "string",
  "content_type": "string (MIME type)",
  "size": "integer (bytes)",
  "tags": ["string"],
  "upload_date": "string (ISO 8601)",
  "last_modified": "string (ISO 8601)"
}
```

## Best Practices

### Image Upload
1. Always include meaningful tags for better searchability
2. Use appropriate content types
3. Consider image compression before upload
4. Set reasonable file size limits

### Image Retrieval
1. Use pagination for large result sets
2. Combine filters to narrow down results
3. Cache frequently accessed images
4. Use presigned URLs for secure access

### Error Handling
1. Always check HTTP status codes
2. Implement retry logic for transient errors
3. Log errors for debugging
4. Provide meaningful error messages to users

## Security Considerations

1. **Authentication**: Implement proper user authentication
2. **Authorization**: Add access control for image operations
3. **Input Validation**: Validate all input parameters
4. **File Type Validation**: Restrict allowed file types
5. **Size Limits**: Implement file size restrictions
6. **CORS**: Configure CORS for web applications

## Monitoring and Logging

The service includes comprehensive logging for:
- Request/response details
- Error conditions
- Performance metrics
- User activities

Monitor these logs for:
- API usage patterns
- Error rates
- Performance bottlenecks
- Security incidents