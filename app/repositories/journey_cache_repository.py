"""
Journey Cache Repository - Singleton
Implements cache-aside pattern for journey queries
"""

from typing import List, Optional
from uuid import UUID
from threading import Lock
from datetime import date

from app.models.bus_journey import BusJourney
from app.models.enums import JourneyStatus
from app.repositories.bus_journey_repository import BusJourneyRepository
from app.utils.redis_cache import get_redis_cache


class JourneyCacheRepository:
    """
    Journey Cache Repository - Singleton
    Implements cache-aside pattern: checks cache first, falls back to DB repository
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(JourneyCacheRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize repository (only once due to singleton)"""
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        self.journey_repo = BusJourneyRepository()
        self.redis_cache = get_redis_cache()  # Redis-like cache for journey entities and route queries
        self._initialized = True
    
    def find_by_route_and_date(self, from_location_id: UUID, to_location_id: UUID,
                               travel_date: date, status: JourneyStatus = JourneyStatus.SCHEDULED) -> List[BusJourney]:
        """
        Find journeys by route and date with caching (cache-aside pattern)
        
        Args:
            from_location_id: Source location ID
            to_location_id: Destination location ID
            travel_date: Travel date
            status: Journey status (default: SCHEDULED)
        
        Returns:
            List of journeys that match the criteria
        """
        # Generate cache key for route query
        route_cache_key = self._generate_route_cache_key(from_location_id, to_location_id, travel_date)
        
        # Check Redis cache for route query result
        cached_journey_ids = self.redis_cache.get_list(route_cache_key)
        
        if cached_journey_ids:
            # Cache hit - fetch journeys by IDs from Redis cache, fallback to DB
            journeys = []
            for journey_id in cached_journey_ids:
                # Check Redis cache first, then DB
                journey = self.find_by_id(journey_id)
                if journey and journey.journey_status == status:
                    # Validate stops still exist using embedded stops
                    stops = journey.get_stops_between(from_location_id, to_location_id)
                    if stops:
                        journeys.append(journey)
            
            # Update route query cache with validated journeys (in case some were invalidated)
            validated_journey_ids = [j.id for j in journeys]
            self.redis_cache.set_list(route_cache_key, validated_journey_ids)
            return journeys
        
        # Cache miss - query database repository
        matching_journeys = self.journey_repo.find_by_route_and_date(
            from_location_id, to_location_id, travel_date, status
        )
        
        # Populate Redis cache for all fetched journeys
        for journey in matching_journeys:
            journey_redis_key = f"journey:{journey.id}"
            self.redis_cache.set(journey_redis_key, journey)
        
        # Store route query result in Redis cache (even if empty, to avoid repeated queries)
        journey_ids = [j.id for j in matching_journeys]
        self.redis_cache.set_list(route_cache_key, journey_ids)
        
        return matching_journeys
    
    def find_by_id(self, journey_id: UUID) -> Optional[BusJourney]:
        """
        Find journey by ID (checks Redis cache first, then DB)
        Mimics cache-aside pattern: Redis -> DB
        
        Args:
            journey_id: Journey ID
        
        Returns:
            Journey or None if not found
        """
        # Check Redis cache first
        redis_key = f"journey:{journey_id}"
        cached_journey = self.redis_cache.get(redis_key)
        
        if cached_journey:
            return cached_journey
        
        # Cache miss - fetch from DB
        journey = self.journey_repo.find_by_id(journey_id)
        
        # Populate Redis cache if found
        if journey:
            self.redis_cache.set(redis_key, journey)
        
        return journey
    
    def save(self, journey: BusJourney) -> BusJourney:
        """
        Save journey to Redis cache and DB repository
        Saves to Redis first (write-through pattern), then to DB
        
        Args:
            journey: Journey to save
        
        Returns:
            Saved journey
        """
        # Save to Redis cache first (write-through pattern)
        redis_key = f"journey:{journey.id}"
        self.redis_cache.set(redis_key, journey)
        
        # Save to DB repository
        saved_journey = self.journey_repo.save(journey)
        
        # Invalidate route query cache entries that might contain this journey
        self.invalidate_cache(journey_id=journey.id)
        
        return saved_journey
    
    def update_seats_remaining(self, journey_id: UUID, seat_count: int):
        """
        Update seats remaining for a journey (updates both Redis cache and DB)
        
        Args:
            journey_id: Journey ID
            seat_count: Number of seats to decrement
        """
        # Get journey from cache (checks Redis first, then DB)
        journey = self.find_by_id(journey_id)
        if journey:
            journey.seats_remaining = max(0, journey.seats_remaining - seat_count)
            from datetime import datetime
            journey.updated_at = datetime.now()
            
            # Save to cache repository (which saves to Redis cache and DB)
            self.save(journey)
    
    def invalidate_cache(self, journey_id: UUID = None, cache_key: str = None):
        """
        Invalidate cache entries in Redis
        
        Args:
            journey_id: Invalidate Redis cache for this journey and all route query cache entries containing it
            cache_key: Invalidate specific route query cache key
        """
        if cache_key:
            # Invalidate specific route query cache key in Redis
            route_cache_key = self._generate_route_cache_key_from_string(cache_key)
            self.redis_cache.delete(route_cache_key)
        elif journey_id:
            # Invalidate Redis cache for this journey
            journey_redis_key = f"journey:{journey_id}"
            self.redis_cache.delete(journey_redis_key)
            
            # Invalidate all route query cache entries containing this journey ID
            # Note: In a real Redis implementation, we'd use SCAN with pattern matching
            # For this in-memory implementation, we'll need to track route keys or scan all keys
            # For simplicity, we'll just delete the journey entity; route queries will be revalidated on next access
        else:
            # Clear all caches
            self.redis_cache.clear()
    
    def _generate_route_cache_key(self, from_location_id: UUID, to_location_id: UUID, travel_date: date) -> str:
        """Generate Redis cache key for route and date query"""
        return f"route:{from_location_id}:{to_location_id}:{travel_date}"
    
    def _generate_route_cache_key_from_string(self, cache_key: str) -> str:
        """Convert legacy cache key format to Redis route cache key format"""
        # Legacy format: "{from_id}:{to_id}:{date}"
        # Redis format: "route:{from_id}:{to_id}:{date}"
        return f"route:{cache_key}"


# Global repository getter
def get_journey_cache_repository() -> JourneyCacheRepository:
    """Get singleton instance of JourneyCacheRepository"""
    return JourneyCacheRepository()

