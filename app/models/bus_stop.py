"""
Bus stop entity representing a stop in a journey
"""

from datetime import datetime
from typing import Dict, Any
from uuid import UUID, uuid4


class BusStop:
    """Bus stop entity representing a stop in a journey"""
    
    def __init__(self, location_id: UUID, bus_journey_id: UUID, bus_id: UUID,
                 arrival_datetime: datetime, departure_datetime: datetime, stop_sequence: int,
                 is_source: bool = False, is_destination: bool = False):
        self.id: UUID = uuid4()
        self.location_id: UUID = location_id
        self.bus_journey_id: UUID = bus_journey_id
        self.bus_id: UUID = bus_id
        self.arrival_datetime: datetime = arrival_datetime
        self.departure_datetime: datetime = departure_datetime
        self.stop_sequence: int = stop_sequence
        self.is_source: bool = is_source
        self.is_destination: bool = is_destination
        self.created_at: datetime = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert bus stop to dictionary"""
        return {
            "id": str(self.id),
            "location_id": str(self.location_id),
            "bus_journey_id": str(self.bus_journey_id),
            "arrival_datetime": self.arrival_datetime.isoformat(),
            "departure_datetime": self.departure_datetime.isoformat(),
            "stop_sequence": self.stop_sequence,
            "is_source": self.is_source,
            "is_destination": self.is_destination
        }

