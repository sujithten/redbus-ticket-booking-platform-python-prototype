"""
Unit tests for JourneySearchService
"""

import unittest
from unittest.mock import Mock, patch
from uuid import uuid4
from datetime import date, datetime

from app.services.journey_search_service import JourneySearchService
from app.models.bus_journey import BusJourney
from app.models.bus_stop import BusStop
from app.models.bus import Bus
from app.models.location import Location
from app.models.enums import JourneyStatus


class TestJourneySearchService(unittest.TestCase):
    """Test cases for JourneySearchService"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Reset singleton before each test
        JourneySearchService._instance = None
        JourneySearchService._initialized = False
        
        # Create mocked repositories
        self.mock_location_repo = Mock()
        self.mock_bus_repo = Mock()
        self.mock_journey_repo = Mock()
        self.mock_cache_repo = Mock()
        
        # Patch get_journey_cache_repository
        self.patcher = patch('app.services.journey_search_service.get_journey_cache_repository')
        self.mock_getter = self.patcher.start()
        self.mock_getter.return_value = self.mock_cache_repo
        
        # Create service instance with mocked repositories
        self.journey_search_service = JourneySearchService()
        self.journey_search_service.location_repo = self.mock_location_repo
        self.journey_search_service.bus_repo = self.mock_bus_repo
        self.journey_search_service.journey_repo = self.mock_journey_repo
        self.journey_search_service.journey_cache_repo = self.mock_cache_repo
        
        # Create sample location
        self.sample_location = Location("Bangalore Central", "Bangalore", "Karnataka", "560001")
        self.sample_location.id = uuid4()
        
        # Create sample bus
        self.sample_bus = Bus("RedBus Premium", "AC Sleeper", 40, ["WiFi", "Charging", "AC"])
        self.sample_bus.id = uuid4()
        
        # Create sample journey
        from_location_id = self.sample_location.id
        to_location_id = uuid4()
        
        start_dt = datetime(2024, 12, 25, 10, 30)
        end_dt = datetime(2024, 12, 25, 18, 45)
        
        source_stop = BusStop(
            location_id=from_location_id,
            bus_journey_id=uuid4(),
            bus_id=self.sample_bus.id,
            arrival_datetime=start_dt,
            departure_datetime=start_dt,
            stop_sequence=1,
            is_source=True,
            is_destination=False
        )
        
        dest_stop = BusStop(
            location_id=to_location_id,
            bus_journey_id=uuid4(),
            bus_id=self.sample_bus.id,
            arrival_datetime=end_dt,
            departure_datetime=end_dt,
            stop_sequence=2,
            is_source=False,
            is_destination=True
        )
        
        self.sample_journey = BusJourney(
            bus_id=self.sample_bus.id,
            start_date_time=start_dt,
            end_date_time=end_dt,
            seats_remaining=40,
            journey_status=JourneyStatus.SCHEDULED,
            bus_stops=[source_stop, dest_stop]
        )
        self.sample_journey.id = uuid4()
        self.from_location_id = from_location_id
        self.to_location_id = to_location_id
    
    def tearDown(self):
        """Clean up after each test"""
        self.patcher.stop()
    
    def test_search_buses(self):
        """Test searching for buses"""
        travel_date = date(2024, 12, 25)
        
        # Mock cache repository
        self.mock_cache_repo.find_by_route_and_date.return_value = [self.sample_journey]
        self.mock_bus_repo.find_by_id.return_value = self.sample_bus
        
        result = self.journey_search_service.search_buses(
            self.from_location_id, self.to_location_id, travel_date
        )
        
        self.assertIn("journeys", result)
        self.assertEqual(len(result["journeys"]), 1)
        journey_result = result["journeys"][0]
        self.assertEqual(journey_result["journey_id"], str(self.sample_journey.id))
        self.assertEqual(journey_result["bus_operator_name"], self.sample_bus.operator_name)
        self.assertEqual(journey_result["bus_type"], self.sample_bus.bus_type)
        self.assertEqual(journey_result["seats_remaining"], 40)
        
        self.mock_cache_repo.find_by_route_and_date.assert_called_once_with(
            self.from_location_id, self.to_location_id, travel_date, JourneyStatus.SCHEDULED
        )
    
    def test_search_buses_no_results(self):
        """Test searching for buses with no results"""
        from_location_id = uuid4()
        to_location_id = uuid4()
        travel_date = date(2024, 12, 25)
        
        self.mock_cache_repo.find_by_route_and_date.return_value = []
        
        result = self.journey_search_service.search_buses(
            from_location_id, to_location_id, travel_date
        )
        
        self.assertIn("journeys", result)
        self.assertEqual(len(result["journeys"]), 0)
    
    def test_get_journey_details(self):
        """Test getting journey details"""
        self.mock_journey_repo.find_by_id.return_value = self.sample_journey
        self.mock_bus_repo.find_by_id.return_value = self.sample_bus
        self.mock_location_repo.find_by_id.return_value = self.sample_location
        
        result = self.journey_search_service.get_journey_details(self.sample_journey.id)
        
        self.assertIsNotNone(result)
        self.assertEqual(result["journey_id"], str(self.sample_journey.id))
        self.assertEqual(result["bus"]["bus_id"], str(self.sample_bus.id))
        self.assertEqual(result["bus"]["operator_name"], self.sample_bus.operator_name)
        self.assertIn("start_date_time", result)
        self.assertIn("end_date_time", result)
        self.assertEqual(result["source"]["location_name"], self.sample_location.name)
    
    def test_get_journey_details_not_found(self):
        """Test getting journey details when journey not found"""
        journey_id = uuid4()
        self.mock_journey_repo.find_by_id.return_value = None
        
        result = self.journey_search_service.get_journey_details(journey_id)
        
        self.assertIsNone(result)
    
    def test_get_journey_details_bus_not_found(self):
        """Test getting journey details when bus not found"""
        self.mock_journey_repo.find_by_id.return_value = self.sample_journey
        self.mock_bus_repo.find_by_id.return_value = None
        
        result = self.journey_search_service.get_journey_details(self.sample_journey.id)
        
        self.assertIsNone(result)
    
    def test_invalidate_cache(self):
        """Test invalidating cache"""
        journey_id = uuid4()
        
        self.journey_search_service.invalidate_cache(journey_id)
        
        self.mock_cache_repo.invalidate_cache.assert_called_once_with(journey_id=journey_id)


if __name__ == '__main__':
    unittest.main()
