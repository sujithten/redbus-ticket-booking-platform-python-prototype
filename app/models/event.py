"""
Event entity for event-driven architecture
"""

from datetime import datetime
from typing import Dict, Any
from uuid import UUID, uuid4


class Event:
    """Event entity for event-driven architecture"""
    
    def __init__(self, event_type: str, bus_journey_id: UUID, payload: Dict):
        self.event_id: UUID = uuid4()
        self.event_type: str = event_type
        self.timestamp: datetime = datetime.now()
        self.bus_journey_id: UUID = bus_journey_id
        self.payload: Dict = payload
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary"""
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
            "bus_journey_id": str(self.bus_journey_id),
            "payload": self.payload
        }

