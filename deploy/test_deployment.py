import requests
import json
import base64
from datetime import datetime, timedelta

# API Base URL - Update this with the current API ID
BASE_URL = "http://localhost:4566/restapis/6riryjgzqr/dev/_user_request_"

def upload_test_images():
    """Upload several test images with different properties"""
    print("📤 Uploading test images...")
    
    test_images = [
        {
            "content": b"Small JPEG image content",
            "file_name": "small_image.jpg",
            "content_type": "image/jpeg",
            "tags": ["small", "test", "jpeg"]
        },
        {
            "content": b"Large PNG image content with more data to make it bigger",
            "file_name": "large_image.png", 
            "content_type": "image/png",
            "tags": ["large", "test", "png"]
        },
        {
            "content": b"Medium GIF image content",
            "file_name": "medium_image.gif",
            "content_type": "image/gif", 
            "tags": ["medium", "test", "gif", "animated"]
        },
        {
            "content": b"Another JPEG for testing",
            "file_name": "another_jpeg.jpg",
            "content_type": "image/jpeg",
            "tags": ["test", "jpeg", "nature"]
        }
    ]
    
    uploaded_ids = []
    for i, img in enumerate(test_images):
        payload = {
            "image_content": base64.b64encode(img["content"]).decode('utf-8'),
            "file_name": img["file_name"],
            "content_type": img["content_type"],
            "tags": img["tags"]
        }
        
        headers = {
            "Content-Type": "application/json",
            "x-user-id": f"test_user_{i % 2}"  # Alternate between two users
        }
        
        try:
            response = requests.post(f"{BASE_URL}/images", headers=headers, json=payload, timeout=10)
            if response.status_code == 201:
                result = response.json()
                uploaded_ids.append(result['image_id'])
                print(f"  ✅ Uploaded {img['file_name']} -> {result['image_id']}")
            else:
                print(f"  ❌ Failed to upload {img['file_name']}: {response.text}")
        except Exception as e:
            print(f"  ❌ Error uploading {img['file_name']}: {e}")
    
    return uploaded_ids

def test_list_all_images():
    """Test listing all images without filters"""
    print("\n🧪 Testing List All Images...")
    
    try:
        response = requests.get(f"{BASE_URL}/images", timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {result['total_found']} images total")
            for img in result['images']:
                print(f"  - {img['file_name']} ({img['content_type']}) by {img['user_id']}")
            return result['images']
        else:
            print(f"❌ List failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ List error: {e}")
        return []

def test_filter_by_user():
    """Test filtering by user_id"""
    print("\n🧪 Testing Filter by User ID...")
    
    try:
        response = requests.get(f"{BASE_URL}/images?user_id=test_user_0", timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {result['total_found']} images for test_user_0")
            for img in result['images']:
                print(f"  - {img['file_name']} ({img['content_type']}) by {img['user_id']}")
            return result['images']
        else:
            print(f"❌ Filter by user failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ Filter by user error: {e}")
        return []

def test_filter_by_content_type():
    """Test filtering by content type"""
    print("\n🧪 Testing Filter by Content Type...")
    
    try:
        response = requests.get(f"{BASE_URL}/images?content_type=image/jpeg", timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {result['total_found']} JPEG images")
            for img in result['images']:
                print(f"  - {img['file_name']} ({img['content_type']})")
            return result['images']
        else:
            print(f"❌ Filter by content type failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ Filter by content type error: {e}")
        return []

def test_filter_by_tags():
    """Test filtering by tags"""
    print("\n🧪 Testing Filter by Tags...")
    
    try:
        response = requests.get(f"{BASE_URL}/images?tags=jpeg,test", timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {result['total_found']} images with 'jpeg' or 'test' tags")
            for img in result['images']:
                print(f"  - {img['file_name']} with tags: {img['tags']}")
            return result['images']
        else:
            print(f"❌ Filter by tags failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ Filter by tags error: {e}")
        return []

def test_filter_by_size():
    """Test filtering by file size"""
    print("\n🧪 Testing Filter by File Size...")
    
    try:
        # Filter for images larger than 30 bytes
        response = requests.get(f"{BASE_URL}/images?min_size=30", timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {result['total_found']} images larger than 30 bytes")
            for img in result['images']:
                print(f"  - {img['file_name']} ({img['size']} bytes)")
            return result['images']
        else:
            print(f"❌ Filter by size failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ Filter by size error: {e}")
        return []

def test_combined_filters():
    """Test combining multiple filters"""
    print("\n🧪 Testing Combined Filters...")
    
    try:
        # Filter for JPEG images by test_user_0 with 'test' tag
        response = requests.get(
            f"{BASE_URL}/images?user_id=test_user_0&content_type=image/jpeg&tags=test", 
            timeout=10
        )
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Found {result['total_found']} images matching all criteria")
            print(f"Applied filters: {result['filters_applied']}")
            for img in result['images']:
                print(f"  - {img['file_name']} by {img['user_id']} ({img['content_type']})")
            return result['images']
        else:
            print(f"❌ Combined filters failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ Combined filters error: {e}")
        return []

def test_pagination():
    """Test pagination with limit"""
    print("\n🧪 Testing Pagination...")
    
    try:
        # Get first page with limit of 2
        response = requests.get(f"{BASE_URL}/images?limit=2", timeout=10)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ First page: Found {result['total_found']} images (limit=2)")
            print(f"Last evaluated key: {result.get('last_evaluated_key', 'None')}")
            
            # If there's a next page, get it
            if result.get('last_evaluated_key'):
                print("  📄 Getting next page...")
                next_key = json.dumps(result['last_evaluated_key'])
                response2 = requests.get(f"{BASE_URL}/images?limit=2&last_evaluated_key={next_key}", timeout=10)
                if response2.status_code == 200:
                    result2 = response2.json()
                    print(f"  ✅ Second page: Found {result2['total_found']} more images")
                else:
                    print(f"  ❌ Second page failed: {response2.text}")
            
            return result['images']
        else:
            print(f"❌ Pagination test failed: {response.text}")
            return []
    except Exception as e:
        print(f"❌ Pagination error: {e}")
        return []

def main():
    print("🚀 Testing Enhanced Image Listing with Multiple Filters")
    print("=" * 60)
    
    # Upload test images
    uploaded_ids = upload_test_images()
    if not uploaded_ids:
        print("❌ No images uploaded, cannot test listing")
        return
    
    print(f"\n📊 Uploaded {len(uploaded_ids)} test images")
    
    # Test various filtering scenarios
    test_list_all_images()
    test_filter_by_user()
    test_filter_by_content_type()
    test_filter_by_tags()
    test_filter_by_size()
    test_combined_filters()
    test_pagination()
    
    print("\n🎉 Enhanced listing tests completed!")
    print("\n📋 Available Filters:")
    print("✅ user_id - Filter by specific user")
    print("✅ content_type - Filter by MIME type (image/jpeg, image/png, etc.)")
    print("✅ tags - Filter by tags (comma-separated, OR logic)")
    print("✅ min_size - Minimum file size in bytes")
    print("✅ max_size - Maximum file size in bytes")
    print("✅ start_date - Filter images uploaded after this date (ISO format)")
    print("✅ end_date - Filter images uploaded before this date (ISO format)")
    print("✅ limit - Number of results per page (default: 10)")
    print("✅ last_evaluated_key - For pagination")
    print("\n🔗 Example API calls:")
    print("GET /images?user_id=user123&content_type=image/jpeg")
    print("GET /images?tags=nature,landscape&min_size=1000")
    print("GET /images?start_date=2025-01-01T00:00:00&end_date=2025-12-31T23:59:59")

if __name__ == "__main__":
    main()