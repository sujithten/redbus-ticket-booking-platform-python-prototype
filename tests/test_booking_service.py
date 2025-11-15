"""
Unit tests for BookingService
"""

import unittest
from unittest.mock import Mock, patch
from uuid import uuid4
from datetime import datetime, timedelta

from app.services.booking_service import BookingService
from app.models.seat import Seat
from app.models.booking import Booking
from app.models.enums import SeatStatus, BookingStatus


class TestBookingService(unittest.TestCase):
    """Test cases for BookingService"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Reset singleton before each test
        BookingService._instance = None
        BookingService._initialized = False
        
        # Create mocked repositories and services
        self.mock_seat_repo = Mock()
        self.mock_booking_repo = Mock()
        self.mock_journey_service = Mock()
        self.mock_event_publisher = Mock()
        self.mock_payment_processor = Mock()
        
        # Patch dependencies
        self.patchers = [
            patch('app.services.booking_service.get_journey_search_service'),
            patch('app.services.booking_service.get_event_publisher'),
            patch('app.services.booking_service.get_payment_processor')
        ]
        
        self.mock_getter_journey = self.patchers[0].start()
        self.mock_getter_event = self.patchers[1].start()
        self.mock_getter_payment = self.patchers[2].start()
        
        self.mock_getter_journey.return_value = self.mock_journey_service
        self.mock_getter_event.return_value = self.mock_event_publisher
        self.mock_getter_payment.return_value = self.mock_payment_processor
        
        # Create service instance with mocked dependencies
        self.booking_service = BookingService()
        self.booking_service.seat_repo = self.mock_seat_repo
        self.booking_service.booking_repo = self.mock_booking_repo
        self.booking_service.journey_search_service = self.mock_journey_service
        
        # Create sample seat
        self.sample_seat = Seat(
            bus_journey_id=uuid4(),
            seat_number="A1"
        )
        # Note: status defaults to AVAILABLE, no need to set it
        
        # Create sample journey details
        self.sample_journey_details = {
            "journey_id": str(uuid4()),
            "start_date_time": datetime(2024, 12, 25, 10, 30).isoformat(),
            "end_date_time": datetime(2024, 12, 25, 18, 45).isoformat(),
            "source": {
                "location_id": str(uuid4()),
                "location_name": "Bangalore Central"
            },
            "destination": {
                "location_id": str(uuid4()),
                "location_name": "Mumbai Central"
            },
            "bus": {
                "bus_id": str(uuid4()),
                "operator_name": "RedBus Premium",
                "bus_type": "AC Sleeper"
            }
        }
    
    def tearDown(self):
        """Clean up after each test"""
        for patcher in self.patchers:
            patcher.stop()
    
    def test_get_available_seats(self):
        """Test getting available seats"""
        journey_id = uuid4()
        self.mock_seat_repo.find_available_by_journey_id.return_value = [self.sample_seat]
        
        result = self.booking_service.get_available_seats(journey_id)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], str(self.sample_seat.id))
        self.assertEqual(result[0]["seat_number"], "A1")
        self.mock_seat_repo.find_available_by_journey_id.assert_called_once_with(journey_id)
    
    def test_get_available_seats_filters_locked(self):
        """Test that locked seats are filtered out"""
        journey_id = uuid4()
        self.mock_seat_repo.find_available_by_journey_id.return_value = [self.sample_seat]
        
        # Lock the seat
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": uuid4(),
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)
        }
        
        result = self.booking_service.get_available_seats(journey_id)
        
        self.assertEqual(len(result), 0)  # Locked seat should be filtered out
    
    def test_lock_seat_success(self):
        """Test successfully locking a seat"""
        user_id = uuid4()
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        result = self.booking_service.lock_seat(self.sample_seat.id, user_id)
        
        self.assertTrue(result["success"])
        self.assertIn(self.sample_seat.id, self.booking_service._seat_locks)
        lock_info = self.booking_service._seat_locks[self.sample_seat.id]
        self.assertEqual(lock_info["user_id"], user_id)
        self.mock_seat_repo.save.assert_called_once()
    
    def test_lock_seat_not_found(self):
        """Test locking a seat that doesn't exist"""
        seat_id = uuid4()
        user_id = uuid4()
        self.mock_seat_repo.find_by_id.return_value = None
        
        result = self.booking_service.lock_seat(seat_id, user_id)
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Seat not found")
    
    def test_lock_seat_already_locked(self):
        """Test locking a seat that's already locked"""
        user_id = uuid4()
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        # Lock the seat first
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": uuid4(),
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)
        }
        
        result = self.booking_service.lock_seat(self.sample_seat.id, user_id)
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Seat already locked")
    
    def test_lock_seat_not_available(self):
        """Test locking a seat that's not available"""
        user_id = uuid4()
        self.sample_seat.status = SeatStatus.BOOKED
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        result = self.booking_service.lock_seat(self.sample_seat.id, user_id)
        
        self.assertFalse(result["success"])
        self.assertIn("Seat is", result["error"])
    
    def test_create_booking_success(self):
        """Test successfully creating a booking"""
        user_id = uuid4()
        journey_id = uuid4()
        
        # Setup mocks
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        self.mock_journey_service.get_journey_details.return_value = self.sample_journey_details
        self.mock_payment_processor.process_payment.return_value = {
            "status": "success",  # PaymentStatus.SUCCESS.value is "success"
            "payment_id": str(uuid4()),
            "transaction_id": f"TXN{uuid4().hex[:12].upper()}"
        }
        
        # Lock the seat
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": user_id,
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)
        }
        
        # Create a mock booking
        mock_booking = Mock(spec=Booking)
        mock_booking.id = uuid4()
        mock_booking.to_dict.return_value = {
            "id": str(mock_booking.id),
            "user_id": str(user_id),
            "booking_status": BookingStatus.CONFIRMED.value
        }
        self.mock_booking_repo.save.return_value = mock_booking
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=self.sample_seat.id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe", "age": 30, "gender": "Male"},
            payment_info={"method": "card", "card_last4": "1234"}
        )
        
        self.assertTrue(result["success"])
        self.assertIn("booking", result)
        self.assertIn("payment", result)
        self.assertNotIn(self.sample_seat.id, self.booking_service._seat_locks)  # Lock should be removed
        self.mock_seat_repo.save.assert_called()  # Seat should be saved as booked
    
    def test_create_booking_seat_not_found(self):
        """Test creating booking with non-existent seat"""
        user_id = uuid4()
        seat_id = uuid4()
        journey_id = uuid4()
        
        self.mock_seat_repo.find_by_id.return_value = None
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=seat_id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe"},
            payment_info={"method": "card"}
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Seat not found")
    
    def test_create_booking_seat_not_locked(self):
        """Test creating booking when seat is not locked"""
        user_id = uuid4()
        journey_id = uuid4()
        
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=self.sample_seat.id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe"},
            payment_info={"method": "card"}
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Seat is not locked")
    
    def test_create_booking_locked_by_another_user(self):
        """Test creating booking when seat is locked by another user"""
        user_id = uuid4()
        other_user_id = uuid4()
        journey_id = uuid4()
        
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        # Lock by another user
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": other_user_id,
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)
        }
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=self.sample_seat.id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe"},
            payment_info={"method": "card"}
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Seat locked by another user")
    
    def test_create_booking_lock_expired(self):
        """Test creating booking when lock has expired"""
        user_id = uuid4()
        journey_id = uuid4()
        
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        # Create expired lock
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": user_id,
            "locked_at": datetime.now() - timedelta(minutes=15),
            "expires_at": datetime.now() - timedelta(minutes=5)  # Expired
        }
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=self.sample_seat.id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe"},
            payment_info={"method": "card"}
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Seat lock expired")
        self.assertNotIn(self.sample_seat.id, self.booking_service._seat_locks)  # Lock should be removed
    
    def test_create_booking_journey_not_found(self):
        """Test creating booking when journey is not found"""
        user_id = uuid4()
        journey_id = uuid4()
        
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        self.mock_journey_service.get_journey_details.return_value = None
        
        # Lock the seat
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": user_id,
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)
        }
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=self.sample_seat.id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe"},
            payment_info={"method": "card"}
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Journey not found")
    
    def test_create_booking_payment_failed(self):
        """Test creating booking when payment fails"""
        user_id = uuid4()
        journey_id = uuid4()
        
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        self.mock_journey_service.get_journey_details.return_value = self.sample_journey_details
        self.mock_payment_processor.process_payment.return_value = {
            "status": "failed",  # PaymentStatus.FAILED.value is "failed"
            "error": "Payment processing failed"
        }
        
        # Lock the seat
        self.booking_service._seat_locks[self.sample_seat.id] = {
            "user_id": user_id,
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)
        }
        
        result = self.booking_service.create_booking(
            user_id=user_id,
            seat_id=self.sample_seat.id,
            bus_journey_id=journey_id,
            passenger_details={"name": "John Doe"},
            payment_info={"method": "card"}
        )
        
        self.assertFalse(result["success"])
        self.assertIn("Payment processing failed", result["error"])
    
    def test_get_user_bookings(self):
        """Test getting user bookings"""
        user_id = uuid4()
        
        # Create mock bookings
        mock_booking1 = Mock(spec=Booking)
        mock_booking1.to_dict.return_value = {"id": str(uuid4()), "user_id": str(user_id)}
        mock_booking2 = Mock(spec=Booking)
        mock_booking2.to_dict.return_value = {"id": str(uuid4()), "user_id": str(user_id)}
        
        self.mock_booking_repo.find_by_user_id.return_value = [mock_booking1, mock_booking2]
        
        result = self.booking_service.get_user_bookings(user_id, page=1, limit=10)
        
        self.assertIn("bookings", result)
        self.assertIn("pagination", result)
        self.assertEqual(len(result["bookings"]), 2)
        self.assertEqual(result["pagination"]["total_results"], 2)
        self.assertEqual(result["pagination"]["current_page"], 1)
    
    def test_get_user_bookings_pagination(self):
        """Test pagination for user bookings"""
        user_id = uuid4()
        
        # Create 5 mock bookings
        mock_bookings = []
        for i in range(5):
            mock_booking = Mock(spec=Booking)
            mock_booking.to_dict.return_value = {"id": str(uuid4()), "user_id": str(user_id)}
            mock_bookings.append(mock_booking)
        
        self.mock_booking_repo.find_by_user_id.return_value = mock_bookings
        
        # Get first page
        result = self.booking_service.get_user_bookings(user_id, page=1, limit=2)
        
        self.assertEqual(len(result["bookings"]), 2)
        self.assertEqual(result["pagination"]["total_results"], 5)
        self.assertEqual(result["pagination"]["total_pages"], 3)
        
        # Get second page
        result2 = self.booking_service.get_user_bookings(user_id, page=2, limit=2)
        self.assertEqual(len(result2["bookings"]), 2)
    
    def test_cleanup_expired_locks(self):
        """Test cleaning up expired locks"""
        user_id = uuid4()
        
        # Create expired lock
        expired_seat_id = self.sample_seat.id
        self.booking_service._seat_locks[expired_seat_id] = {
            "user_id": user_id,
            "locked_at": datetime.now() - timedelta(minutes=15),
            "expires_at": datetime.now() - timedelta(minutes=5)  # Expired
        }
        
        # Create valid lock
        valid_seat = Seat(
            bus_journey_id=uuid4(),
            seat_number="A2"
        )
        self.booking_service._seat_locks[valid_seat.id] = {
            "user_id": user_id,
            "locked_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=10)  # Valid
        }
        
        self.mock_seat_repo.find_by_id.return_value = self.sample_seat
        
        self.booking_service.cleanup_expired_locks()
        
        # Expired lock should be removed
        self.assertNotIn(expired_seat_id, self.booking_service._seat_locks)
        # Valid lock should remain
        self.assertIn(valid_seat.id, self.booking_service._seat_locks)
        # Seat should be unlocked
        self.mock_seat_repo.save.assert_called()


if __name__ == '__main__':
    unittest.main()
