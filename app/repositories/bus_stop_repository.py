"""
Repository for managing bus stops - Singleton
"""

from typing import Dict, List, Optional
from uuid import UUID
from threading import Lock

from app.models.bus_stop import BusStop


class BusStopRepository:
    """Repository for managing bus stops - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BusStopRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._stops: Dict[UUID, BusStop] = {}
        self._stops_by_journey: Dict[UUID, List[BusStop]] = {}  # Index by journey_id
        self._initialized = True
    
    def save(self, stop: BusStop) -> BusStop:
        """Save or update a stop"""
        self._stops[stop.id] = stop
        # Update index
        if stop.bus_journey_id not in self._stops_by_journey:
            self._stops_by_journey[stop.bus_journey_id] = []
        if stop not in self._stops_by_journey[stop.bus_journey_id]:
            self._stops_by_journey[stop.bus_journey_id].append(stop)
        return stop
    
    def find_by_id(self, stop_id: UUID) -> Optional[BusStop]:
        """Find stop by ID"""
        return self._stops.get(stop_id)
    
    def find_by_journey_id(self, journey_id: UUID) -> List[BusStop]:
        """Find all stops for a journey"""
        return self._stops_by_journey.get(journey_id, [])
    
    def find_by_location_id(self, location_id: UUID) -> List[BusStop]:
        """Find all stops for a location"""
        return [stop for stop in self._stops.values() if stop.location_id == location_id]
    
    def find_source_stop(self, journey_id: UUID) -> Optional[BusStop]:
        """Find source stop for a journey"""
        stops = self.find_by_journey_id(journey_id)
        return next((stop for stop in stops if stop.is_source), None)
    
    def find_destination_stop(self, journey_id: UUID) -> Optional[BusStop]:
        """Find destination stop for a journey"""
        stops = self.find_by_journey_id(journey_id)
        return next((stop for stop in stops if stop.is_destination), None)
    
    def find_stops_between(self, journey_id: UUID, from_location_id: UUID, 
                          to_location_id: UUID) -> Optional[tuple]:
        """Find from and to stops for a journey, ensuring to comes after from"""
        stops = self.find_by_journey_id(journey_id)
        from_stop = next((stop for stop in stops if stop.location_id == from_location_id), None)
        to_stop = next((stop for stop in stops if stop.location_id == to_location_id), None)
        
        if from_stop and to_stop and to_stop.stop_sequence > from_stop.stop_sequence:
            return (from_stop, to_stop)
        return None

