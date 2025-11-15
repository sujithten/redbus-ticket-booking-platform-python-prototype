"""
Repository for managing locations - Singleton
"""

from typing import Dict, List, Optional
from uuid import UUID
from threading import Lock

from app.models.location import Location


class LocationRepository:
    """Repository for managing locations - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(LocationRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._locations: Dict[UUID, Location] = {}
        self._initialized = True
    
    def save(self, location: Location) -> Location:
        """Save or update a location"""
        self._locations[location.id] = location
        return location
    
    def find_by_id(self, location_id: UUID) -> Optional[Location]:
        """Find location by ID"""
        return self._locations.get(location_id)
    
    def find_all(self) -> List[Location]:
        """Get all locations"""
        return list(self._locations.values())
    
    def find_by_city(self, city: str) -> List[Location]:
        """Find locations by city"""
        return [loc for loc in self._locations.values() if loc.city.lower() == city.lower()]
    
    def find_by_name(self, name: str) -> Optional[Location]:
        """Find location by name (case-insensitive)"""
        for loc in self._locations.values():
            if loc.name.lower() == name.lower():
                return loc
        return None

