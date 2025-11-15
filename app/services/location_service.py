"""
Location Service - Singleton
Handles location-related operations
"""

from typing import List, Optional
from uuid import UUID
from threading import Lock

from app.models.location import Location
from app.repositories import LocationRepository


class LocationService:
    """
    Location Service - Singleton
    Handles location-related operations
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(LocationService, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize service (only once due to singleton)"""
        if self._initialized:
            return
        
        self.location_repo = LocationRepository()
        self._initialized = True
    
    def create_location(self, name: str, city: str, state: str, pincode: str) -> Location:
        """
        Create a new location
        
        Args:
            name: Location name
            city: City name
            state: State name
            pincode: Pincode
        
        Returns:
            Created Location object
        """
        location = Location(name, city, state, pincode)
        return self.location_repo.save(location)
    
    def get_location_by_id(self, location_id: UUID) -> Optional[Location]:
        """
        Get location by ID
        
        Args:
            location_id: Location ID
        
        Returns:
            Location object or None if not found
        """
        return self.location_repo.find_by_id(location_id)
    
    def get_location_by_name(self, name: str) -> Optional[Location]:
        """
        Get location by name (case-insensitive)
        
        Args:
            name: Location name
        
        Returns:
            Location object or None if not found
        """
        return self.location_repo.find_by_name(name)
    
    def get_locations_by_city(self, city: str) -> List[Location]:
        """
        Get all locations in a city
        
        Args:
            city: City name
        
        Returns:
            List of Location objects
        """
        return self.location_repo.find_by_city(city)
    
    def get_all_locations(self) -> List[Location]:
        """
        Get all locations
        
        Returns:
            List of all Location objects
        """
        return self.location_repo.find_all()


def get_location_service() -> LocationService:
    """Get LocationService singleton instance"""
    return LocationService()

