"""
Seat entity representing a seat in a journey
"""

from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID, uuid4

from app.models.enums import SeatStatus


class Seat:
    """Seat entity representing a seat in a journey"""
    
    def __init__(self, bus_journey_id: UUID, seat_number: str):
        self.id: UUID = uuid4()
        self.bus_journey_id: UUID = bus_journey_id
        self.status: SeatStatus = SeatStatus.AVAILABLE
        self.seat_number: str = seat_number
        self.locked_at: Optional[datetime] = None
        self.locked_by: Optional[UUID] = None
        self.created_at: datetime = datetime.now()
        self.updated_at: datetime = datetime.now()
    
    def lock(self, user_id: UUID):
        """Lock the seat for a user"""
        self.status = SeatStatus.LOCKED
        self.locked_at = datetime.now()
        self.locked_by = user_id
        self.updated_at = datetime.now()
    
    def unlock(self):
        """Unlock the seat"""
        self.status = SeatStatus.AVAILABLE
        self.locked_at = None
        self.locked_by = None
        self.updated_at = datetime.now()
    
    def book(self):
        """Mark seat as booked"""
        self.status = SeatStatus.BOOKED
        self.locked_at = None
        self.locked_by = None
        self.updated_at = datetime.now()
    
    def cancel(self):
        """Cancel the seat"""
        self.status = SeatStatus.CANCELLED
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert seat to dictionary"""
        return {
            "id": str(self.id),
            "bus_journey_id": str(self.bus_journey_id),
            "status": self.status.value,
            "seat_number": self.seat_number,
            "locked_at": self.locked_at.isoformat() if self.locked_at else None,
            "locked_by": str(self.locked_by) if self.locked_by else None
        }

