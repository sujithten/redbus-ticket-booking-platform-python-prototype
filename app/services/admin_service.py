"""
Admin Service - Singleton
Manages administrative activities (journey creation, updates, cancellations)
"""

from typing import List, Dict
from uuid import UUID, uuid4
from datetime import datetime
from threading import Lock

from app.models.event import Event
from app.models.enums import JourneyStatus
from app.utils.event_publisher import get_event_publisher


class AdminService:
    """
    Admin Service - Singleton
    Manages administrative activities (journey creation, updates, cancellations)
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(AdminService, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize service (only once due to singleton)"""
        if self._initialized:
            return
        
        self.event_publisher = get_event_publisher()
        self._initialized = True
    
    def create_journey(self, bus_id: UUID, start_date_time: datetime,
                      end_date_time: datetime, total_seats: int, bus_stops: List[Dict],
                      seat_numbers: List[str]) -> Dict:
        """
        Create a new journey (async via events)
        
        Args:
            bus_id: Bus ID
            start_date_time: Journey start datetime
            end_date_time: Journey end datetime
            total_seats: Total number of seats
            bus_stops: List of stop dictionaries with location_id, arrival_time, etc.
            seat_numbers: List of seat numbers (e.g., ["A1", "A2", ...])
        
        Returns:
            Dict with status and journey_id
        """
        journey_id = uuid4()
        request_id = uuid4()
        
        # Publish journey_created event
        journey_event = Event(
            event_type="journey_created",
            bus_journey_id=journey_id,
            payload={
                "bus_id": str(bus_id),
                "start_date_time": start_date_time.isoformat(),
                "end_date_time": end_date_time.isoformat(),
                "total_seats": total_seats,
                "journey_status": JourneyStatus.SCHEDULED.value,
                "bus_stops": bus_stops
            }
        )
        # Replicating Kafka behavior: Publishing journey_created event to topic "bus-journey-events"
        # The event will be consumed asynchronously by registered consumers (JourneySearchEventConsumer, etc.)
        # Using ThreadPoolExecutor, the event publisher processes callbacks in separate threads,
        # making this operation non-blocking. The publish() method returns immediately, and consumers
        # handle the event processing in the background. This mimics Kafka's async message processing.
        self.event_publisher.publish("bus-journey-events", journey_event)
        
        # Publish seats_created event
        seats_event = Event(
            event_type="seats_created",
            bus_journey_id=journey_id,
            payload={
                "seat_count": len(seat_numbers),
                "seat_numbers": seat_numbers
            }
        )
        # Replicating Kafka behavior: Publishing seats_created event to topic "bus-journey-events"
        # The event will be consumed asynchronously by registered consumers (BookingEventConsumer, etc.)
        # Using ThreadPoolExecutor, the event publisher processes callbacks in separate threads,
        # making this operation non-blocking. The publish() method returns immediately, and consumers
        # handle the event processing in the background. This mimics Kafka's async message processing.
        self.event_publisher.publish("bus-journey-events", seats_event)
        
        return {
            "status": "accepted",
            "message": "Journey and seats creation request accepted. Processing asynchronously.",
            "request_id": str(request_id),
            "journey_id": str(journey_id)
        }
    
    def update_journey(self, bus_journey_id: UUID, changes: Dict) -> Dict:
        """
        Update a journey (async via events)
        
        Args:
            bus_journey_id: Journey ID
            changes: Dictionary of fields to update
        
        Returns:
            Dict with status
        """
        request_id = uuid4()
        
        event = Event(
            event_type="journey_updated",
            bus_journey_id=bus_journey_id,
            payload={"changes": changes}
        )
        self.event_publisher.publish("bus-journey-events", event)
        
        return {
            "status": "accepted",
            "request_id": str(request_id)
        }
    
    def cancel_journey(self, bus_journey_id: UUID, reason: str) -> Dict:
        """
        Cancel a journey (async via events)
        
        Args:
            bus_journey_id: Journey ID
            reason: Cancellation reason
        
        Returns:
            Dict with status
        """
        request_id = uuid4()
        
        event = Event(
            event_type="journey_cancelled",
            bus_journey_id=bus_journey_id,
            payload={"reason": reason}
        )
        self.event_publisher.publish("bus-journey-events", event)
        
        return {
            "status": "accepted",
            "request_id": str(request_id)
        }


# Global service getter
def get_admin_service() -> AdminService:
    """Get singleton instance of AdminService"""
    return AdminService()

