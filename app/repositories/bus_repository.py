"""
Repository for managing buses - Singleton
"""

from typing import Dict, List, Optional
from uuid import UUID
from threading import Lock

from app.models.bus import Bus


class BusRepository:
    """Repository for managing buses - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(BusRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._buses: Dict[UUID, Bus] = {}
        self._initialized = True
    
    def save(self, bus: Bus) -> Bus:
        """Save or update a bus"""
        self._buses[bus.id] = bus
        return bus
    
    def find_by_id(self, bus_id: UUID) -> Optional[Bus]:
        """Find bus by ID"""
        return self._buses.get(bus_id)
    
    def find_all(self) -> List[Bus]:
        """Get all buses"""
        return list(self._buses.values())
    
    def find_active(self) -> List[Bus]:
        """Find all active buses"""
        return [bus for bus in self._buses.values() if bus.is_active]

