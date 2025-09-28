from datetime import datetime
from typing import List, Optional, Dict, Any
from decimal import Decimal

class ImageMetadata:
    def __init__(self, image_id: str, user_id: str, file_name: str, 
                 content_type: str, size: int, tags: Optional[List[str]] = None,
                 upload_date: Optional[datetime] = None, last_modified: Optional[datetime] = None):
        self.image_id = image_id
        self.user_id = user_id
        self.file_name = file_name
        self.content_type = content_type
        self.size = int(size) if isinstance(size, Decimal) else size
        self.tags = tags or []
        self.upload_date = upload_date or datetime.utcnow()
        self.last_modified = last_modified or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'image_id': self.image_id,
            'user_id': self.user_id,
            'file_name': self.file_name,
            'content_type': self.content_type,
            'size': int(self.size),
            'tags': self.tags,
            'upload_date': self.upload_date.isoformat(),
            'last_modified': self.last_modified.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ImageMetadata':
        """Create from dictionary"""
        # Convert Decimal to int for size
        size = data['size']
        if isinstance(size, Decimal):
            size = int(size)
        
        # Handle datetime conversion
        upload_date = data.get('upload_date')
        if isinstance(upload_date, str):
            upload_date = datetime.fromisoformat(upload_date)
        elif upload_date is None:
            upload_date = datetime.utcnow()
            
        last_modified = data.get('last_modified')
        if isinstance(last_modified, str):
            last_modified = datetime.fromisoformat(last_modified)
        elif last_modified is None:
            last_modified = datetime.utcnow()
        
        return cls(
            image_id=data['image_id'],
            user_id=data['user_id'],
            file_name=data['file_name'],
            content_type=data['content_type'],
            size=size,
            tags=data.get('tags', []),
            upload_date=upload_date,
            last_modified=last_modified
        )
    
    def __str__(self):
        return f"ImageMetadata(image_id={self.image_id}, user_id={self.user_id}, file_name={self.file_name})"