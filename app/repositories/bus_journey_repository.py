"""
Repository for managing bus journeys - Singleton
"""

from typing import Dict, List, Optional
from uuid import UUID
from threading import Lock
from datetime import datetime, date

from app.models.bus_journey import BusJourney
from app.models.enums import JourneyStatus


class BusJourneyRepository:
    """Repository for managing bus journeys - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BusJourneyRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._journeys: Dict[UUID, BusJourney] = {}
        self._initialized = True
    
    def save(self, journey: BusJourney) -> BusJourney:
        """Save or update a journey"""
        self._journeys[journey.id] = journey
        return journey
    
    def find_by_id(self, journey_id: UUID) -> Optional[BusJourney]:
        """Find journey by ID"""
        return self._journeys.get(journey_id)
    
    def find_all(self) -> List[BusJourney]:
        """Get all journeys"""
        return list(self._journeys.values())
    
    def find_by_date_and_status(self, travel_date: date, status: JourneyStatus) -> List[BusJourney]:
        """
        Find journeys by date and status
        A journey matches if the travel_date falls within the journey's start_date_time and end_date_time
        """
        matching_journeys = []
        for journey in self._journeys.values():
            if journey.journey_status != status:
                continue
            # Check if travel_date falls within the journey's datetime range
            journey_start_date = journey.start_date_time.date()
            journey_end_date = journey.end_date_time.date()
            if journey_start_date <= travel_date <= journey_end_date:
                matching_journeys.append(journey)
        return matching_journeys
    
    def find_by_route_and_date(self, from_location_id: UUID, to_location_id: UUID, 
                               travel_date: date, status: JourneyStatus = JourneyStatus.SCHEDULED) -> List[BusJourney]:
        """
        Find journeys by source location, destination location, and date
        Mimics SQL JOIN query: finds journeys that have stops matching the route
        
        Args:
            from_location_id: Source location ID
            to_location_id: Destination location ID
            travel_date: Travel date
            status: Journey status (default: SCHEDULED)
        
        Returns:
            List of journeys that match the criteria and have seats available (seats_remaining > 0)
        """
        matching_journeys = []
        for journey in self._journeys.values():
            # Check status
            if journey.journey_status != status:
                continue
            
            # Check if travel_date falls within the journey's datetime range
            journey_start_date = journey.start_date_time.date()
            journey_end_date = journey.end_date_time.date()
            if not (journey_start_date <= travel_date <= journey_end_date):
                continue
            
            # Filter: Only return journeys with available seats
            if journey.seats_remaining <= 0:
                continue
            
            # Check if journey has stops matching from and to locations
            # Using the embedded stops (mimics SQL JOIN)
            stops = journey.get_stops_between(from_location_id, to_location_id)
            if stops:
                matching_journeys.append(journey)
        
        return matching_journeys
    
    def update_seats_remaining(self, journey_id: UUID, seat_count: int):
        """Update seats remaining for a journey"""
        journey = self._journeys.get(journey_id)
        if journey:
            journey.seats_remaining = max(0, journey.seats_remaining - seat_count)
            journey.updated_at = datetime.now()

