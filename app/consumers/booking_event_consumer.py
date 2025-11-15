"""
Booking Event Consumer - Singleton
Consumes events related to seat and journey lifecycle for Booking Service
"""

from threading import Lock

from app.models.event import Event
from app.models.seat import Seat
from app.models.enums import SeatStatus, BookingStatus
from app.repositories import (
    SeatRepository, BookingRepository, ProcessedEventsRepository
)
from app.utils.event_publisher import get_event_publisher


class BookingEventConsumer:
    """
    Booking Event Consumer - Singleton
    Consumes events related to seat and journey lifecycle for Booking Service
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BookingEventConsumer, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize consumer (only once due to singleton)"""
        if self._initialized:
            return
        
        self.consumer_group = "booking-event-consumer-service-group"
        self.seat_repo = SeatRepository()
        self.booking_repo = BookingRepository()
        self.processed_events_repo = ProcessedEventsRepository()
        self.event_publisher = get_event_publisher()
        
        # Subscribe to events
        self.event_publisher.subscribe("bus-journey-events", self.handle_event)
        
        self._initialized = True
    
    def handle_event(self, event: Event):
        """
        Handle incoming event
        
        Args:
            event: Event object
        """
        # Check idempotency
        if self.processed_events_repo.is_processed(event.event_id, self.consumer_group):
            print(f"[BookingConsumer] Event {event.event_id} already processed, skipping")
            return
        
        try:
            if event.event_type == "seats_created":
                self._handle_seats_created(event)
            elif event.event_type == "journey_updated":
                self._handle_journey_updated(event)
            elif event.event_type == "journey_cancelled":
                self._handle_journey_cancelled(event)
            else:
                # This consumer doesn't handle this event type (handled by other consumers)
                return
            
            # Mark as processed
            self.processed_events_repo.mark_processed(
                event.event_id, self.consumer_group, event.event_type
            )
            print(f"[BookingConsumer] Successfully processed event {event.event_id} ({event.event_type})")
        
        except Exception as e:
            print(f"[BookingConsumer] Error processing event {event.event_id}: {e}")
            # In production, would retry or send to DLQ
    
    def _handle_seats_created(self, event: Event):
        """Handle seats_created event"""
        payload = event.payload
        bus_journey_id = event.bus_journey_id
        seat_numbers = payload.get("seat_numbers", [])
        
        for seat_number in seat_numbers:
            seat = Seat(bus_journey_id, seat_number)
            self.seat_repo.save(seat)
        
        print(f"[BookingConsumer] Created {len(seat_numbers)} seats for journey {bus_journey_id}")
    
    def _handle_journey_updated(self, event: Event):
        """Handle journey_updated event"""
        payload = event.payload
        changes = payload.get("changes", {})
        bus_journey_id = event.bus_journey_id
        
        # If start or end datetime changed, cancel seats
        if "start_date_time" in changes or "end_date_time" in changes:
            seats = self.seat_repo.find_by_journey_id(bus_journey_id)
            for seat in seats:
                if seat.status != SeatStatus.BOOKED:
                    seat.cancel()
                    self.seat_repo.save(seat)
        
        print(f"[BookingConsumer] Updated seats for journey {bus_journey_id} based on journey update")
    
    def _handle_journey_cancelled(self, event: Event):
        """Handle journey_cancelled event"""
        bus_journey_id = event.bus_journey_id
        
        # Cancel all seats
        self.seat_repo.update_status_by_journey(bus_journey_id, SeatStatus.CANCELLED)
        
        # Cancel all bookings
        self.booking_repo.update_status_by_journey(bus_journey_id, BookingStatus.CANCELLED)
        
        print(f"[BookingConsumer] Cancelled all seats and bookings for journey {bus_journey_id}")


# Global consumer getter
def get_booking_event_consumer() -> BookingEventConsumer:
    """Get singleton instance of BookingEventConsumer"""
    return BookingEventConsumer()

