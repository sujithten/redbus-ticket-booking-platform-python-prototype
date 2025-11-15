"""
Booking entity representing a user booking
"""

from datetime import datetime, date, time
from typing import Optional, Dict, Any
from uuid import UUID, uuid4

from app.models.enums import BookingStatus


class Booking:
    """Booking entity representing a user booking"""
    
    def __init__(self, user_id: UUID, seat_id: UUID, bus_journey_id: UUID,
                 passenger_details: Dict, payment_info: Dict):
        self.id: UUID = uuid4()
        self.user_id: UUID = user_id
        self.seat_id: UUID = seat_id
        self.bus_journey_id: UUID = bus_journey_id
        self.meta: Dict = {
            "passenger_details": passenger_details,
            "payment_info": payment_info
        }
        self.booking_status: BookingStatus = BookingStatus.PENDING
        self.total_amount: float = 0.0  # No fare in this design
        # Denormalized journey data (snapshot at booking time)
        self.journey_travel_date: Optional[date] = None
        self.journey_departure_time: Optional[time] = None
        self.journey_arrival_time: Optional[time] = None
        self.source_location: Optional[str] = None
        self.destination_location: Optional[str] = None
        self.bus_operator_name: Optional[str] = None
        self.bus_type: Optional[str] = None
        self.created_at: datetime = datetime.now()
        self.updated_at: datetime = datetime.now()
    
    def confirm(self):
        """Confirm the booking"""
        self.booking_status = BookingStatus.CONFIRMED
        self.updated_at = datetime.now()
    
    def cancel(self):
        """Cancel the booking"""
        self.booking_status = BookingStatus.CANCELLED
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert booking to dictionary"""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "seat_id": str(self.seat_id),
            "bus_journey_id": str(self.bus_journey_id),
            "booking_status": self.booking_status.value,
            "total_amount": self.total_amount,
            "journey_travel_date": self.journey_travel_date.isoformat() if self.journey_travel_date else None,
            "journey_departure_time": self.journey_departure_time.isoformat() if self.journey_departure_time else None,
            "source_location": self.source_location,
            "destination_location": self.destination_location,
            "bus_operator_name": self.bus_operator_name,
            "bus_type": self.bus_type,
            "created_at": self.created_at.isoformat()
        }

