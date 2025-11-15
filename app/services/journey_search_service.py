"""
Journey Search Service - Singleton
Handles bus search operations and journey information management
"""

from typing import List, Dict, Optional
from uuid import UUID
from datetime import date
from threading import Lock

from app.models.enums import JourneyStatus
from app.repositories import (
    LocationRepository, BusRepository, BusJourneyRepository,
    get_journey_cache_repository
)


class JourneySearchService:
    """
    Journey Search Service - Singleton
    Handles bus search operations and journey information management
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(JourneySearchService, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize service (only once due to singleton)"""
        if self._initialized:
            return
        
        self.location_repo = LocationRepository()
        self.bus_repo = BusRepository()
        self.journey_repo = BusJourneyRepository()
        self.journey_cache_repo = get_journey_cache_repository()
        self._initialized = True
    
    def search_buses(self, from_location_id: UUID, to_location_id: UUID, 
                    travel_date: date) -> Dict:
        """
        Search for buses between two locations on a given date
        
        Args:
            from_location_id: Source location ID
            to_location_id: Destination location ID
            travel_date: Travel date
        
        Returns:
            Dict with journeys list
        """
        # Use cache repository (implements cache-aside pattern)
        matching_journeys = self.journey_cache_repo.find_by_route_and_date(
            from_location_id, to_location_id, travel_date, JourneyStatus.SCHEDULED
        )
        
        # Fetch full journey details for all matching journeys
        journeys = []
        for journey in matching_journeys:
            bus = self.bus_repo.find_by_id(journey.bus_id)
            stops = journey.get_stops_between(from_location_id, to_location_id)
            
            if bus and stops:
                from_stop, to_stop = stops
                journeys.append({
                    "journey_id": str(journey.id),
                    "bus_operator_name": bus.operator_name,
                    "bus_type": bus.bus_type,
                    "departure_time": from_stop.departure_datetime.time().isoformat(),
                    "arrival_time": to_stop.arrival_datetime.time().isoformat(),
                    "seats_remaining": journey.seats_remaining,
                    "journey_status": journey.journey_status.value
                })
        
        return {
            "journeys": journeys
        }
    
    def get_journey_details(self, bus_journey_id: UUID) -> Optional[Dict]:
        """
        Get detailed journey information
        Used by Booking Service for denormalization
        
        Args:
            bus_journey_id: Journey ID
        
        Returns:
            Dict with journey details or None if not found
        """
        journey = self.journey_repo.find_by_id(bus_journey_id)
        if not journey:
            return None
        
        bus = self.bus_repo.find_by_id(journey.bus_id)
        if not bus:
            return None
        
        # Use embedded stops from journey
        source_stop = journey.get_source_stop()
        dest_stop = journey.get_destination_stop()
        
        source_location = None
        dest_location = None
        if source_stop:
            source_location = self.location_repo.find_by_id(source_stop.location_id)
        if dest_stop:
            dest_location = self.location_repo.find_by_id(dest_stop.location_id)
        
        return {
            "journey_id": str(journey.id),
            "start_date_time": journey.start_date_time.isoformat(),
            "end_date_time": journey.end_date_time.isoformat(),
            "source": {
                "location_id": str(source_stop.location_id) if source_stop else None,
                "location_name": source_location.name if source_location else None
            },
            "destination": {
                "location_id": str(dest_stop.location_id) if dest_stop else None,
                "location_name": dest_location.name if dest_location else None
            },
            "bus": {
                "bus_id": str(bus.id),
                "operator_name": bus.operator_name,
                "bus_type": bus.bus_type
            }
        }
    
    def invalidate_cache(self, journey_id: UUID = None):
        """Invalidate cache entries"""
        self.journey_cache_repo.invalidate_cache(journey_id=journey_id)


# Global service getter
def get_journey_search_service() -> JourneySearchService:
    """Get singleton instance of JourneySearchService"""
    return JourneySearchService()

