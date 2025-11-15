"""
Bus Service - Singleton
Handles bus-related operations
"""

from typing import List, Optional
from uuid import UUID
from threading import Lock

from app.models.bus import Bus
from app.repositories import BusRepository


class BusService:
    """
    Bus Service - Singleton
    Handles bus-related operations
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BusService, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize service (only once due to singleton)"""
        if self._initialized:
            return
        
        self.bus_repo = BusRepository()
        self._initialized = True
    
    def create_bus(self, operator_name: str, bus_type: str, total_seats: int, 
                   amenities: List[str]) -> Bus:
        """
        Create a new bus
        
        Args:
            operator_name: Bus operator name
            bus_type: Type of bus (e.g., "AC Sleeper", "Non-AC Seater")
            total_seats: Total number of seats
            amenities: List of amenities
        
        Returns:
            Created Bus object
        """
        bus = Bus(operator_name, bus_type, total_seats, amenities)
        return self.bus_repo.save(bus)
    
    def get_bus_by_id(self, bus_id: UUID) -> Optional[Bus]:
        """
        Get bus by ID
        
        Args:
            bus_id: Bus ID
        
        Returns:
            Bus object or None if not found
        """
        return self.bus_repo.find_by_id(bus_id)
    
    def get_all_buses(self) -> List[Bus]:
        """
        Get all buses
        
        Returns:
            List of all Bus objects
        """
        return self.bus_repo.find_all()
    
    def get_active_buses(self) -> List[Bus]:
        """
        Get all active buses
        
        Returns:
            List of active Bus objects
        """
        return self.bus_repo.find_active()


def get_bus_service() -> BusService:
    """Get BusService singleton instance"""
    return BusService()

