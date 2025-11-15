"""
Repository for managing seats - Singleton
"""

from typing import Dict, List, Optional
from uuid import UUID
from threading import Lock

from app.models.seat import Seat
from app.models.enums import SeatStatus


class SeatRepository:
    """Repository for managing seats - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(SeatRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._seats: Dict[UUID, Seat] = {}
        self._seats_by_journey: Dict[UUID, List[Seat]] = {}  # Index by journey_id
        self._initialized = True
    
    def save(self, seat: Seat) -> Seat:
        """Save or update a seat"""
        self._seats[seat.id] = seat
        # Update index
        if seat.bus_journey_id not in self._seats_by_journey:
            self._seats_by_journey[seat.bus_journey_id] = []
        if seat not in self._seats_by_journey[seat.bus_journey_id]:
            self._seats_by_journey[seat.bus_journey_id].append(seat)
        return seat
    
    def find_by_id(self, seat_id: UUID) -> Optional[Seat]:
        """Find seat by ID"""
        return self._seats.get(seat_id)
    
    def find_by_journey_id(self, journey_id: UUID) -> List[Seat]:
        """Find all seats for a journey"""
        return self._seats_by_journey.get(journey_id, [])
    
    def find_available_by_journey_id(self, journey_id: UUID) -> List[Seat]:
        """Find available seats for a journey"""
        seats = self.find_by_journey_id(journey_id)
        return [seat for seat in seats if seat.status == SeatStatus.AVAILABLE]
    
    def find_locked_seats(self, journey_id: UUID = None) -> List[Seat]:
        """Find locked seats, optionally filtered by journey"""
        seats = self._seats.values() if not journey_id else self.find_by_journey_id(journey_id)
        return [seat for seat in seats if seat.status == SeatStatus.LOCKED]
    
    def update_status_by_journey(self, journey_id: UUID, status: SeatStatus):
        """Update status of all seats for a journey"""
        seats = self.find_by_journey_id(journey_id)
        for seat in seats:
            seat.status = status
            seat.updated_at = seat.updated_at

