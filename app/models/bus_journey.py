"""
Bus journey entity representing a scheduled journey
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4

from app.models.enums import JourneyStatus
from app.models.bus_stop import BusStop


class BusJourney:
    """Bus journey entity representing a scheduled journey"""
    
    def __init__(self, bus_id: UUID, start_date_time: datetime,
                 end_date_time: datetime, seats_remaining: int, 
                 journey_status: JourneyStatus = JourneyStatus.SCHEDULED,
                 bus_stops: List[BusStop] = None):
        self.id: UUID = uuid4()
        self.bus_id: UUID = bus_id
        self.seats_remaining: int = seats_remaining
        self.start_date_time: datetime = start_date_time
        self.end_date_time: datetime = end_date_time
        self.journey_status: JourneyStatus = journey_status
        self.bus_stops: List[BusStop] = bus_stops or []
        self.created_at: datetime = datetime.now()
        self.updated_at: datetime = datetime.now()
    
    def add_stop(self, stop: BusStop):
        """Add a bus stop to this journey"""
        self.bus_stops.append(stop)
        # Sort by stop_sequence
        self.bus_stops.sort(key=lambda s: s.stop_sequence)
    
    def get_source_stop(self) -> Optional[BusStop]:
        """Get the source stop for this journey"""
        return next((stop for stop in self.bus_stops if stop.is_source), None)
    
    def get_destination_stop(self) -> Optional[BusStop]:
        """Get the destination stop for this journey"""
        return next((stop for stop in self.bus_stops if stop.is_destination), None)
    
    def get_stops_between(self, from_location_id: UUID, to_location_id: UUID) -> Optional[tuple]:
        """
        Find from and to stops for this journey, ensuring to comes after from
        
        Returns:
            Tuple of (from_stop, to_stop) or None if not found
        """
        from_stop = next((stop for stop in self.bus_stops if stop.location_id == from_location_id), None)
        to_stop = next((stop for stop in self.bus_stops if stop.location_id == to_location_id), None)
        
        if from_stop and to_stop and to_stop.stop_sequence > from_stop.stop_sequence:
            return (from_stop, to_stop)
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert journey to dictionary"""
        return {
            "id": str(self.id),
            "bus_id": str(self.bus_id),
            "seats_remaining": self.seats_remaining,
            "start_date_time": self.start_date_time.isoformat(),
            "end_date_time": self.end_date_time.isoformat(),
            "journey_status": self.journey_status.value,
            "bus_stops": [stop.to_dict() for stop in self.bus_stops]
        }

