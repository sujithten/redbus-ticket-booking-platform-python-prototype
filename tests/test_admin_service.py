"""
Unit tests for AdminService
"""

import unittest
from unittest.mock import Mock, patch
from uuid import uuid4
from datetime import datetime

from app.services.admin_service import AdminService
from app.models.event import Event


class TestAdminService(unittest.TestCase):
    """Test cases for AdminService"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Reset singleton before each test
        AdminService._instance = None
        AdminService._initialized = False
        
        # Create mock event publisher
        self.mock_event_publisher = Mock()
        
        # Patch get_event_publisher
        self.patcher = patch('app.services.admin_service.get_event_publisher')
        self.mock_getter = self.patcher.start()
        self.mock_getter.return_value = self.mock_event_publisher
        
        # Create service instance
        self.admin_service = AdminService()
    
    def tearDown(self):
        """Clean up after each test"""
        self.patcher.stop()
    
    def test_create_journey(self):
        """Test creating a journey"""
        bus_id = uuid4()
        start_dt = datetime(2024, 12, 25, 10, 30)
        end_dt = datetime(2024, 12, 25, 18, 45)
        bus_stops = [
            {
                "location_id": str(uuid4()),
                "arrival_datetime": start_dt.isoformat(),
                "departure_datetime": start_dt.isoformat(),
                "stop_sequence": 1,
                "is_source": True,
                "is_destination": False
            }
        ]
        seat_numbers = ["A1", "A2", "A3"]
        
        result = self.admin_service.create_journey(
            bus_id=bus_id,
            start_date_time=start_dt,
            end_date_time=end_dt,
            total_seats=3,
            bus_stops=bus_stops,
            seat_numbers=seat_numbers
        )
        
        self.assertEqual(result["status"], "accepted")
        self.assertIn("journey_id", result)
        self.assertIn("request_id", result)
        self.assertEqual(result["message"], "Journey and seats creation request accepted. Processing asynchronously.")
        
        # Verify events were published
        self.assertEqual(self.mock_event_publisher.publish.call_count, 2)
        
        # Check journey_created event
        journey_call = self.mock_event_publisher.publish.call_args_list[0]
        self.assertEqual(journey_call[0][0], "bus-journey-events")
        journey_event = journey_call[0][1]
        self.assertEqual(journey_event.event_type, "journey_created")
        self.assertEqual(journey_event.payload["bus_id"], str(bus_id))
        self.assertEqual(journey_event.payload["total_seats"], 3)
        
        # Check seats_created event
        seats_call = self.mock_event_publisher.publish.call_args_list[1]
        self.assertEqual(seats_call[0][0], "bus-journey-events")
        seats_event = seats_call[0][1]
        self.assertEqual(seats_event.event_type, "seats_created")
        self.assertEqual(seats_event.payload["seat_count"], 3)
        self.assertEqual(seats_event.payload["seat_numbers"], seat_numbers)
    
    def test_update_journey(self):
        """Test updating a journey"""
        journey_id = uuid4()
        changes = {
            "start_date_time": datetime(2024, 12, 25, 11, 0).isoformat(),
            "end_date_time": datetime(2024, 12, 25, 19, 0).isoformat()
        }
        
        result = self.admin_service.update_journey(journey_id, changes)
        
        self.assertEqual(result["status"], "accepted")
        self.assertIn("request_id", result)
        
        # Verify event was published
        self.mock_event_publisher.publish.assert_called_once()
        call_args = self.mock_event_publisher.publish.call_args
        self.assertEqual(call_args[0][0], "bus-journey-events")
        event = call_args[0][1]
        self.assertEqual(event.event_type, "journey_updated")
        self.assertEqual(event.bus_journey_id, journey_id)
        self.assertEqual(event.payload["changes"], changes)
    
    def test_cancel_journey(self):
        """Test cancelling a journey"""
        journey_id = uuid4()
        reason = "Operator request"
        
        result = self.admin_service.cancel_journey(journey_id, reason)
        
        self.assertEqual(result["status"], "accepted")
        self.assertIn("request_id", result)
        
        # Verify event was published
        self.mock_event_publisher.publish.assert_called_once()
        call_args = self.mock_event_publisher.publish.call_args
        self.assertEqual(call_args[0][0], "bus-journey-events")
        event = call_args[0][1]
        self.assertEqual(event.event_type, "journey_cancelled")
        self.assertEqual(event.bus_journey_id, journey_id)
        self.assertEqual(event.payload["reason"], reason)


if __name__ == '__main__':
    unittest.main()
