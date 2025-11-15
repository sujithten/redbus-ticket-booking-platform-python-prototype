"""
Unit tests for LocationService
"""

import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from app.services.location_service import LocationService
from app.models.location import Location


class TestLocationService(unittest.TestCase):
    """Test cases for LocationService"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Reset singleton before each test
        LocationService._instance = None
        LocationService._initialized = False
        
        # Create mock repository
        self.mock_location_repo = Mock()
        
        # Create service instance with mocked repository
        self.location_service = LocationService()
        self.location_service.location_repo = self.mock_location_repo
        
        # Create sample location
        self.sample_location = Location("Bangalore Central", "Bangalore", "Karnataka", "560001")
        self.sample_location.id = uuid4()
    
    def test_create_location(self):
        """Test creating a location"""
        self.mock_location_repo.save.return_value = self.sample_location
        
        result = self.location_service.create_location(
            "Bangalore Central", "Bangalore", "Karnataka", "560001"
        )
        
        self.assertEqual(result, self.sample_location)
        self.mock_location_repo.save.assert_called_once()
        self.assertIsInstance(self.mock_location_repo.save.call_args[0][0], Location)
    
    def test_get_location_by_id(self):
        """Test getting location by ID"""
        location_id = self.sample_location.id
        self.mock_location_repo.find_by_id.return_value = self.sample_location
        
        result = self.location_service.get_location_by_id(location_id)
        
        self.assertEqual(result, self.sample_location)
        self.mock_location_repo.find_by_id.assert_called_once_with(location_id)
    
    def test_get_location_by_id_not_found(self):
        """Test getting location by ID when not found"""
        location_id = uuid4()
        self.mock_location_repo.find_by_id.return_value = None
        
        result = self.location_service.get_location_by_id(location_id)
        
        self.assertIsNone(result)
        self.mock_location_repo.find_by_id.assert_called_once_with(location_id)
    
    def test_get_location_by_name(self):
        """Test getting location by name"""
        self.mock_location_repo.find_by_name.return_value = self.sample_location
        
        result = self.location_service.get_location_by_name("Bangalore Central")
        
        self.assertEqual(result, self.sample_location)
        self.mock_location_repo.find_by_name.assert_called_once_with("Bangalore Central")
    
    def test_get_location_by_name_not_found(self):
        """Test getting location by name when not found"""
        self.mock_location_repo.find_by_name.return_value = None
        
        result = self.location_service.get_location_by_name("NonExistent")
        
        self.assertIsNone(result)
        self.mock_location_repo.find_by_name.assert_called_once_with("NonExistent")
    
    def test_get_locations_by_city(self):
        """Test getting locations by city"""
        locations = [self.sample_location]
        self.mock_location_repo.find_by_city.return_value = locations
        
        result = self.location_service.get_locations_by_city("Bangalore")
        
        self.assertEqual(result, locations)
        self.assertEqual(len(result), 1)
        self.mock_location_repo.find_by_city.assert_called_once_with("Bangalore")
    
    def test_get_all_locations(self):
        """Test getting all locations"""
        locations = [self.sample_location]
        self.mock_location_repo.find_all.return_value = locations
        
        result = self.location_service.get_all_locations()
        
        self.assertEqual(result, locations)
        self.mock_location_repo.find_all.assert_called_once()


if __name__ == '__main__':
    unittest.main()
