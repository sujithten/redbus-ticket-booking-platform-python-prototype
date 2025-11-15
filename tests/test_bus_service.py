"""
Unit tests for BusService
"""

import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from app.services.bus_service import BusService
from app.models.bus import Bus


class TestBusService(unittest.TestCase):
    """Test cases for BusService"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Reset singleton before each test
        BusService._instance = None
        BusService._initialized = False
        
        # Create mock repository
        self.mock_bus_repo = Mock()
        
        # Create service instance with mocked repository
        self.bus_service = BusService()
        self.bus_service.bus_repo = self.mock_bus_repo
        
        # Create sample bus
        self.sample_bus = Bus("RedBus Premium", "AC Sleeper", 40, ["WiFi", "Charging", "AC"])
        self.sample_bus.id = uuid4()
    
    def test_create_bus(self):
        """Test creating a bus"""
        self.mock_bus_repo.save.return_value = self.sample_bus
        
        result = self.bus_service.create_bus(
            "RedBus Premium", "AC Sleeper", 40, ["WiFi", "Charging", "AC"]
        )
        
        self.assertEqual(result, self.sample_bus)
        self.mock_bus_repo.save.assert_called_once()
        self.assertIsInstance(self.mock_bus_repo.save.call_args[0][0], Bus)
    
    def test_get_bus_by_id(self):
        """Test getting bus by ID"""
        bus_id = self.sample_bus.id
        self.mock_bus_repo.find_by_id.return_value = self.sample_bus
        
        result = self.bus_service.get_bus_by_id(bus_id)
        
        self.assertEqual(result, self.sample_bus)
        self.mock_bus_repo.find_by_id.assert_called_once_with(bus_id)
    
    def test_get_bus_by_id_not_found(self):
        """Test getting bus by ID when not found"""
        bus_id = uuid4()
        self.mock_bus_repo.find_by_id.return_value = None
        
        result = self.bus_service.get_bus_by_id(bus_id)
        
        self.assertIsNone(result)
        self.mock_bus_repo.find_by_id.assert_called_once_with(bus_id)
    
    def test_get_all_buses(self):
        """Test getting all buses"""
        buses = [self.sample_bus]
        self.mock_bus_repo.find_all.return_value = buses
        
        result = self.bus_service.get_all_buses()
        
        self.assertEqual(result, buses)
        self.mock_bus_repo.find_all.assert_called_once()
    
    def test_get_active_buses(self):
        """Test getting active buses"""
        buses = [self.sample_bus]
        self.mock_bus_repo.find_active.return_value = buses
        
        result = self.bus_service.get_active_buses()
        
        self.assertEqual(result, buses)
        self.mock_bus_repo.find_active.assert_called_once()


if __name__ == '__main__':
    unittest.main()
