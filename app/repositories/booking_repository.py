"""
Repository for managing bookings - Singleton
"""

from typing import Dict, List, Optional
from uuid import UUID
from threading import Lock

from app.models.booking import Booking
from app.models.enums import BookingStatus


class BookingRepository:
    """Repository for managing bookings - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BookingRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._bookings: Dict[UUID, Booking] = {}
        self._bookings_by_user: Dict[UUID, List[Booking]] = {}  # Index by user_id
        self._bookings_by_journey: Dict[UUID, List[Booking]] = {}  # Index by journey_id
        self._initialized = True
    
    def save(self, booking: Booking) -> Booking:
        """Save or update a booking"""
        self._bookings[booking.id] = booking
        # Update indexes
        if booking.user_id not in self._bookings_by_user:
            self._bookings_by_user[booking.user_id] = []
        if booking not in self._bookings_by_user[booking.user_id]:
            self._bookings_by_user[booking.user_id].append(booking)
        
        if booking.bus_journey_id not in self._bookings_by_journey:
            self._bookings_by_journey[booking.bus_journey_id] = []
        if booking not in self._bookings_by_journey[booking.bus_journey_id]:
            self._bookings_by_journey[booking.bus_journey_id].append(booking)
        return booking
    
    def find_by_id(self, booking_id: UUID) -> Optional[Booking]:
        """Find booking by ID"""
        return self._bookings.get(booking_id)
    
    def find_by_user_id(self, user_id: UUID, status: BookingStatus = None) -> List[Booking]:
        """Find bookings by user ID, optionally filtered by status"""
        bookings = self._bookings_by_user.get(user_id, [])
        if status:
            bookings = [b for b in bookings if b.booking_status == status]
        return sorted(bookings, key=lambda b: b.created_at, reverse=True)
    
    def find_by_journey_id(self, journey_id: UUID, status: BookingStatus = None) -> List[Booking]:
        """Find bookings by journey ID, optionally filtered by status"""
        bookings = self._bookings_by_journey.get(journey_id, [])
        if status:
            bookings = [b for b in bookings if b.booking_status == status]
        return bookings
    
    def update_status_by_journey(self, journey_id: UUID, status: BookingStatus):
        """Update status of all bookings for a journey"""
        from datetime import datetime
        bookings = self.find_by_journey_id(journey_id)
        for booking in bookings:
            booking.booking_status = status
            booking.updated_at = datetime.now()  # Update timestamp when status changes

