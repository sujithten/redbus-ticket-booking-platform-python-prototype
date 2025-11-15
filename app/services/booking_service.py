"""
Booking Service - Singleton
Manages seat reservations and user bookings
"""

from typing import List, Dict
from uuid import UUID
from datetime import datetime, timedelta, date, time
from threading import Lock

from app.models.booking import Booking
from app.models.event import Event
from app.models.enums import SeatStatus, BookingStatus
from app.repositories import SeatRepository, BookingRepository
from app.services.journey_search_service import get_journey_search_service
from app.utils.event_publisher import get_event_publisher
from app.utils.payment_processor import get_payment_processor


class BookingService:
    """
    Booking Service - Singleton
    Manages seat reservations and user bookings
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BookingService, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize service (only once due to singleton)"""
        if self._initialized:
            return
        
        self.seat_repo = SeatRepository()
        self.booking_repo = BookingRepository()
        self.journey_search_service = get_journey_search_service()
        self._seat_locks: Dict[UUID, Dict] = {}  # Redis-like in-memory locks
        self._initialized = True
    
    def get_available_seats(self, bus_journey_id: UUID) -> List[Dict]:
        """
        Get available seats for a journey
        
        Args:
            bus_journey_id: Journey ID
        
        Returns:
            List of available seat dictionaries
        """
        available_seats = self.seat_repo.find_available_by_journey_id(bus_journey_id)
        
        # Filter out locked seats
        result = []
        for seat in available_seats:
            # Check in-memory lock (Redis-like)
            if seat.id not in self._seat_locks:
                result.append(seat.to_dict())
        
        return result
    
    def lock_seat(self, seat_id: UUID, user_id: UUID) -> Dict:
        """
        Lock a seat for 10 minutes
        
        Args:
            seat_id: Seat ID
            user_id: User ID
        
        Returns:
            Dict with success status
        """
        seat = self.seat_repo.find_by_id(seat_id)
        if not seat:
            return {"success": False, "error": "Seat not found"}
        
        # Check if already locked (Redis check)
        if seat.id in self._seat_locks:
            return {"success": False, "error": "Seat already locked"}
        
        # Check DB status
        if seat.status != SeatStatus.AVAILABLE:
            return {"success": False, "error": f"Seat is {seat.status.value}"}
        
        # Create lock (Redis-like)
        expires_at = datetime.now() + timedelta(minutes=10)
        self._seat_locks[seat.id] = {
            "user_id": user_id,
            "locked_at": datetime.now(),
            "expires_at": expires_at
        }
        
        # Update DB
        seat.lock(user_id)
        self.seat_repo.save(seat)
        
        return {"success": True, "message": "Seat locked successfully"}
    
    def create_booking(self, user_id: UUID, seat_id: UUID, bus_journey_id: UUID,
                      passenger_details: Dict, payment_info: Dict) -> Dict:
        """
        Create a booking
        
        Args:
            user_id: User ID
            seat_id: Seat ID
            bus_journey_id: Journey ID
            passenger_details: Passenger information
            payment_info: Payment information
        
        Returns:
            Dict with booking details
        """
        # Validate seat is locked by user
        seat = self.seat_repo.find_by_id(seat_id)
        if not seat:
            return {"success": False, "error": "Seat not found"}
        
        # Check lock
        if seat.id not in self._seat_locks:
            return {"success": False, "error": "Seat is not locked"}
        
        lock_info = self._seat_locks[seat.id]
        if lock_info["user_id"] != user_id:
            return {"success": False, "error": "Seat locked by another user"}
        
        # Check if lock expired
        if datetime.now() > lock_info["expires_at"]:
            del self._seat_locks[seat.id]
            seat.unlock()
            self.seat_repo.save(seat)
            return {"success": False, "error": "Seat lock expired"}
        
        # Fetch journey details for denormalization
        journey_details = self.journey_search_service.get_journey_details(bus_journey_id)
        if not journey_details:
            return {"success": False, "error": "Journey not found"}
        
        # Process payment
        payment_processor = get_payment_processor()
        payment_result = payment_processor.process_payment(
            booking_id=seat_id,  # Using seat_id as temporary booking_id
            amount=100.0,  # Fixed fare of 100.0 for testing
            payment_method=payment_info.get("method", "card"),
            payment_details=payment_info
        )
        
        if payment_result["status"] != "success":
            return {"success": False, "error": "Payment processing failed"}
        
        # Create booking
        booking = Booking(user_id, seat_id, bus_journey_id, passenger_details, payment_info)
        
        # Denormalize journey data
        start_dt = datetime.fromisoformat(journey_details["start_date_time"])
        end_dt = datetime.fromisoformat(journey_details["end_date_time"])
        booking.journey_travel_date = start_dt.date()
        booking.journey_departure_time = start_dt.time()
        booking.journey_arrival_time = end_dt.time()
        booking.source_location = journey_details["source"]["location_name"]
        booking.destination_location = journey_details["destination"]["location_name"]
        booking.bus_operator_name = journey_details["bus"]["operator_name"]
        booking.bus_type = journey_details["bus"]["bus_type"]
        
        booking.confirm()
        self.booking_repo.save(booking)
        
        # Update seat status
        seat.book()
        self.seat_repo.save(seat)
        
        # Remove lock
        del self._seat_locks[seat.id]
        
        # Publish booking_confirmed event
        event_publisher = get_event_publisher()
        event = Event(
            event_type="booking_confirmed",
            bus_journey_id=bus_journey_id,
            payload={
                "booking_id": str(booking.id),
                "seat_count": 1,
                "seats_booked": [seat.seat_number],
                "user_id": str(user_id)
            }
        )
        event_publisher.publish("bus-journey-events", event)
        
        return {
            "success": True,
            "booking": booking.to_dict(),
            "payment": payment_result
        }
    
    def get_user_bookings(self, user_id: UUID, status: BookingStatus = None,
                         page: int = 1, limit: int = 20) -> Dict:
        """
        Get bookings for a user
        
        Args:
            user_id: User ID
            status: Optional booking status filter
            page: Page number
            limit: Results per page
        
        Returns:
            Dict with bookings and pagination
        """
        bookings = self.booking_repo.find_by_user_id(user_id, status)
        
        # Apply pagination
        total_results = len(bookings)
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        paginated_bookings = bookings[start_idx:end_idx]
        
        return {
            "bookings": [b.to_dict() for b in paginated_bookings],
            "pagination": {
                "current_page": page,
                "page_size": limit,
                "total_results": total_results,
                "total_pages": (total_results + limit - 1) // limit
            }
        }
    
    def cleanup_expired_locks(self):
        """Background job: Clean up expired seat locks"""
        expired_locks = []
        for seat_id, lock_info in list(self._seat_locks.items()):
            if datetime.now() > lock_info["expires_at"]:
                expired_locks.append(seat_id)
        
        for seat_id in expired_locks:
            seat = self.seat_repo.find_by_id(seat_id)
            if seat:
                seat.unlock()
                self.seat_repo.save(seat)
            del self._seat_locks[seat_id]


# Global service getter
def get_booking_service() -> BookingService:
    """Get singleton instance of BookingService"""
    return BookingService()

