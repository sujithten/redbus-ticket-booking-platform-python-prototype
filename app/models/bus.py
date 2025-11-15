"""
Bus entity representing a bus with its details
"""

from datetime import datetime
from typing import Dict, Any, List
from uuid import UUID, uuid4


class Bus:
    """Bus entity representing a bus with its details"""
    
    def __init__(self, operator_name: str, bus_type: str, total_seats: int,
                 amenities: List[str] = None, meta: Dict = None):
        self.id: UUID = uuid4()
        self.operator_name: str = operator_name
        self.bus_type: str = bus_type
        self.total_seats: int = total_seats
        self.amenities: List[str] = amenities or []
        self.meta: Dict = meta or {}
        self.is_active: bool = True
        self.created_at: datetime = datetime.now()
        self.updated_at: datetime = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert bus to dictionary"""
        return {
            "id": str(self.id),
            "operator_name": self.operator_name,
            "bus_type": self.bus_type,
            "total_seats": self.total_seats,
            "amenities": self.amenities,
            "is_active": self.is_active
        }

