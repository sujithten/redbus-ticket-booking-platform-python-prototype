"""
Location entity representing a bus stop location
"""

from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID, uuid4


class Location:
    """Location entity representing a bus stop location"""
    
    def __init__(self, name: str, city: str, state: str, pincode: str = None,
                 latitude: float = None, longitude: float = None):
        self.id: UUID = uuid4()
        self.name: str = name
        self.city: str = city
        self.state: str = state
        self.pincode: Optional[str] = pincode
        self.latitude: Optional[float] = latitude
        self.longitude: Optional[float] = longitude
        self.created_at: datetime = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert location to dictionary"""
        return {
            "id": str(self.id),
            "name": self.name,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
            "latitude": self.latitude,
            "longitude": self.longitude
        }

