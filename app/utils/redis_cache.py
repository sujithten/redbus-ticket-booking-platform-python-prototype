"""
Redis Cache - In-memory Redis-like cache implementation
Mimics Redis behavior for caching bus journey entities
"""

from typing import Optional, Any, List
from uuid import UUID
from threading import Lock
import json
from datetime import datetime

from app.models.bus_journey import BusJourney


class RedisCache:
    """
    Redis-like cache implementation (in-memory)
    Mimics Redis SET/GET operations for caching journey entities
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(RedisCache, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize cache (only once due to singleton)"""
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        # In-memory storage mimicking Redis
        # Key format: "journey:{journey_id}" -> serialized journey
        self._cache: dict[str, str] = {}  # key -> JSON string
        self._lock = Lock()
        self._initialized = True
    
    def set(self, key: str, journey: BusJourney) -> bool:
        """
        Set a journey in cache (mimics Redis SET)
        
        Args:
            key: Cache key (e.g., "journey:{journey_id}")
            journey: BusJourney object to cache
        
        Returns:
            True if successful
        """
        try:
            # Serialize journey to JSON
            journey_dict = {
                "id": str(journey.id),
                "bus_id": str(journey.bus_id),
                "seats_remaining": journey.seats_remaining,
                "start_date_time": journey.start_date_time.isoformat(),
                "end_date_time": journey.end_date_time.isoformat(),
                "journey_status": journey.journey_status.value,
                "bus_stops": [stop.to_dict() for stop in journey.bus_stops]
            }
            
            with self._lock:
                self._cache[key] = json.dumps(journey_dict)
            return True
        except Exception as e:
            print(f"Error setting cache for key {key}: {e}")
            return False
    
    def get(self, key: str) -> Optional[BusJourney]:
        """
        Get a journey from cache (mimics Redis GET)
        
        Args:
            key: Cache key (e.g., "journey:{journey_id}")
        
        Returns:
            BusJourney object or None if not found
        """
        with self._lock:
            cached_data = self._cache.get(key)
        
        if not cached_data:
            return None
        
        try:
            # Deserialize from JSON
            journey_dict = json.loads(cached_data)
            
            # Reconstruct BusJourney object
            from app.models.bus_stop import BusStop
            from app.models.enums import JourneyStatus
            from uuid import UUID
            
            bus_stops = []
            for stop_dict in journey_dict.get("bus_stops", []):
                stop = BusStop(
                    location_id=UUID(stop_dict["location_id"]),
                    bus_journey_id=UUID(stop_dict["bus_journey_id"]),
                    bus_id=UUID(stop_dict["bus_id"]),
                    arrival_datetime=datetime.fromisoformat(stop_dict["arrival_datetime"]),
                    departure_datetime=datetime.fromisoformat(stop_dict["departure_datetime"]),
                    stop_sequence=stop_dict["stop_sequence"],
                    is_source=stop_dict.get("is_source", False),
                    is_destination=stop_dict.get("is_destination", False)
                )
                stop.id = UUID(stop_dict["id"])
                bus_stops.append(stop)
            
            journey = BusJourney(
                bus_id=UUID(journey_dict["bus_id"]),
                start_date_time=datetime.fromisoformat(journey_dict["start_date_time"]),
                end_date_time=datetime.fromisoformat(journey_dict["end_date_time"]),
                seats_remaining=journey_dict["seats_remaining"],
                journey_status=JourneyStatus(journey_dict["journey_status"]),
                bus_stops=bus_stops
            )
            journey.id = UUID(journey_dict["id"])
            
            return journey
        except Exception as e:
            print(f"Error getting cache for key {key}: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """
        Delete a key from cache (mimics Redis DEL)
        
        Args:
            key: Cache key to delete
        
        Returns:
            True if deleted, False if not found
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def exists(self, key: str) -> bool:
        """
        Check if key exists in cache (mimics Redis EXISTS)
        
        Args:
            key: Cache key to check
        
        Returns:
            True if exists, False otherwise
        """
        with self._lock:
            return key in self._cache
    
    def set_list(self, key: str, uuids: List[UUID]) -> bool:
        """
        Set a list of UUIDs in cache (mimics Redis SET for lists)
        
        Args:
            key: Cache key (e.g., "route:{from_id}:{to_id}:{date}")
            uuids: List of UUID objects to cache
        
        Returns:
            True if successful
        """
        try:
            # Serialize list of UUIDs to JSON
            uuid_strings = [str(uuid) for uuid in uuids]
            
            with self._lock:
                self._cache[key] = json.dumps(uuid_strings)
            return True
        except Exception as e:
            print(f"Error setting cache list for key {key}: {e}")
            return False
    
    def get_list(self, key: str) -> Optional[List[UUID]]:
        """
        Get a list of UUIDs from cache (mimics Redis GET for lists)
        
        Args:
            key: Cache key (e.g., "route:{from_id}:{to_id}:{date}")
        
        Returns:
            List of UUID objects or None if not found
        """
        with self._lock:
            cached_data = self._cache.get(key)
        
        if not cached_data:
            return None
        
        try:
            # Deserialize from JSON
            uuid_strings = json.loads(cached_data)
            return [UUID(uuid_str) for uuid_str in uuid_strings]
        except Exception as e:
            print(f"Error getting cache list for key {key}: {e}")
            return None
    
    def clear(self):
        """Clear all cache entries"""
        with self._lock:
            self._cache.clear()


# Global cache getter
def get_redis_cache() -> RedisCache:
    """Get singleton instance of RedisCache"""
    return RedisCache()

