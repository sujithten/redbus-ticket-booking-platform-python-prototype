"""
Journey Search Event Consumer - Singleton
Consumes events related to journey lifecycle for Journey Search Service
"""

from uuid import UUID
from datetime import datetime
from threading import Lock

from app.models.event import Event
from app.models.bus_journey import BusJourney
from app.models.bus_stop import BusStop
from app.models.enums import JourneyStatus
from app.repositories import (
    LocationRepository, BusRepository,
    ProcessedEventsRepository, get_journey_cache_repository
)
from app.utils.event_publisher import get_event_publisher


class JourneySearchEventConsumer:
    """
    Journey Search Event Consumer - Singleton
    Consumes events related to journey lifecycle for Journey Search Service
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(JourneySearchEventConsumer, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize consumer (only once due to singleton)"""
        if self._initialized:
            return
        
        self.consumer_group = "journey-search-event-consumer-service-group"
        self.location_repo = LocationRepository()
        self.bus_repo = BusRepository()
        self.journey_cache_repo = get_journey_cache_repository()  # Uses Redis cache + DB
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
            print(f"[JourneySearchConsumer] Event {event.event_id} already processed, skipping")
            return
        
        try:
            if event.event_type == "journey_created":
                self._handle_journey_created(event)
            elif event.event_type == "booking_confirmed":
                self._handle_booking_confirmed(event)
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
            print(f"[JourneySearchConsumer] Successfully processed event {event.event_id} ({event.event_type})")
        
        except Exception as e:
            print(f"[JourneySearchConsumer] Error processing event {event.event_id}: {e}")
            # In production, would retry or send to DLQ
    
    def _handle_journey_created(self, event: Event):
        """Handle journey_created event"""
        payload = event.payload
        bus_journey_id = event.bus_journey_id
        
        # Create bus stops first
        bus_stops_list = []
        bus_stops = payload.get("bus_stops", [])
        for idx, stop_data in enumerate(bus_stops):
            stop = BusStop(
                location_id=UUID(stop_data["location_id"]),
                bus_journey_id=bus_journey_id,
                bus_id=UUID(payload["bus_id"]),
                arrival_datetime=datetime.fromisoformat(stop_data["arrival_datetime"]),
                departure_datetime=datetime.fromisoformat(stop_data["departure_datetime"]),
                stop_sequence=stop_data.get("stop_sequence", idx + 1),
                is_source=stop_data.get("is_source", False),
                is_destination=stop_data.get("is_destination", False)
            )
            bus_stops_list.append(stop)
        
        # Create journey with embedded stops
        journey = BusJourney(
            bus_id=UUID(payload["bus_id"]),
            start_date_time=datetime.fromisoformat(payload["start_date_time"]),
            end_date_time=datetime.fromisoformat(payload["end_date_time"]),
            seats_remaining=payload["total_seats"],
            journey_status=JourneyStatus(payload["journey_status"]),
            bus_stops=bus_stops_list
        )
        journey.id = bus_journey_id  # Use event's journey_id
        
        # Save to cache repository (which saves to Redis cache and DB)
        # This populates Redis cache on event arrival, enabling fast lookups
        self.journey_cache_repo.save(journey)
        
        print(f"[JourneySearchConsumer] Created journey {bus_journey_id} with {len(bus_stops_list)} stops")
    
    def _handle_booking_confirmed(self, event: Event):
        """Handle booking_confirmed event"""
        payload = event.payload
        bus_journey_id = event.bus_journey_id
        seat_count = payload.get("seat_count", 1)
        
        # Update seats_remaining via cache repository (updates Redis cache and DB)
        self.journey_cache_repo.update_seats_remaining(bus_journey_id, seat_count)
        
        print(f"[JourneySearchConsumer] Updated seats_remaining for journey {bus_journey_id} (-{seat_count})")
    
    def _handle_journey_updated(self, event: Event):
        """Handle journey_updated event"""
        payload = event.payload
        changes = payload.get("changes", {})
        bus_journey_id = event.bus_journey_id
        
        # Get journey from cache (checks Redis first, then DB)
        journey = self.journey_cache_repo.find_by_id(bus_journey_id)
        if not journey:
            print(f"[JourneySearchConsumer] Journey {bus_journey_id} not found for update")
            return
        
        # Update journey fields
        if "start_date_time" in changes:
            journey.start_date_time = datetime.fromisoformat(changes["start_date_time"])
        if "end_date_time" in changes:
            journey.end_date_time = datetime.fromisoformat(changes["end_date_time"])
        if "journey_status" in changes:
            journey.journey_status = JourneyStatus(changes["journey_status"])
        
        journey.updated_at = datetime.now()  # Trigger update
        
        # Save to cache repository (which saves to Redis cache and DB)
        # This updates Redis cache with the latest journey data
        self.journey_cache_repo.save(journey)
        
        print(f"[JourneySearchConsumer] Updated journey {bus_journey_id}")
    
    def _handle_journey_cancelled(self, event: Event):
        """Handle journey_cancelled event"""
        bus_journey_id = event.bus_journey_id
        
        # Get journey from cache (checks Redis first, then DB)
        journey = self.journey_cache_repo.find_by_id(bus_journey_id)
        if journey:
            journey.journey_status = JourneyStatus.CANCELLED
            from datetime import datetime
            journey.updated_at = datetime.now()
            
            # Save to cache repository (which saves to Redis cache and DB)
            # This updates Redis cache with cancelled status
            self.journey_cache_repo.save(journey)
        
        print(f"[JourneySearchConsumer] Cancelled journey {bus_journey_id}")


# Global consumer getter
def get_journey_search_event_consumer() -> JourneySearchEventConsumer:
    """Get singleton instance of JourneySearchEventConsumer"""
    return JourneySearchEventConsumer()

