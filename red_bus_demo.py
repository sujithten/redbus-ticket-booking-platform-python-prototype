"""
Demo File - RedBus Ticket Booking Platform
Demonstrates all major flows: Admin, Search, and Booking
"""

from datetime import datetime, date
from uuid import uuid4

from app.services import (
    get_journey_search_service,
    get_booking_service,
    get_admin_service,
    get_location_service,
    get_bus_service
)
from app.consumers import (
    get_booking_event_consumer,
    get_journey_search_event_consumer
)


def setup_data():
    """Setup initial data (locations and buses)"""
    print("=" * 80)
    print("SETTING UP INITIAL DATA")
    print("=" * 80)
    
    location_service = get_location_service()
    bus_service = get_bus_service()
    
    # Create locations
    bangalore = location_service.create_location("Bangalore Central", "Bangalore", "Karnataka", "560001")
    mumbai = location_service.create_location("Mumbai Central", "Mumbai", "Maharashtra", "400001")
    pune = location_service.create_location("Pune Station", "Pune", "Maharashtra", "411001")
    hyderabad = location_service.create_location("Hyderabad Central", "Hyderabad", "Telangana", "500001")
    
    print(f"Created locations:")
    print(f"  - {bangalore.name} (ID: {bangalore.id})")
    print(f"  - {mumbai.name} (ID: {mumbai.id})")
    print(f"  - {pune.name} (ID: {pune.id})")
    print(f"  - {hyderabad.name} (ID: {hyderabad.id})")
    
    # Create buses
    bus1 = bus_service.create_bus("RedBus Premium", "AC Sleeper", 40, ["WiFi", "Charging", "AC"])
    bus2 = bus_service.create_bus("Comfort Travels", "Non-AC Seater", 45, ["Charging"])
    bus3 = bus_service.create_bus("Luxury Express", "AC Semi-Sleeper", 35, ["WiFi", "Charging", "AC", "Entertainment"])
    
    print(f"\nCreated buses:")
    print(f"  - {bus1.operator_name} ({bus1.bus_type}) - {bus1.total_seats} seats (ID: {bus1.id})")
    print(f"  - {bus2.operator_name} ({bus2.bus_type}) - {bus2.total_seats} seats (ID: {bus2.id})")
    print(f"  - {bus3.operator_name} ({bus3.bus_type}) - {bus3.total_seats} seats (ID: {bus3.id})")
    
    return {
        "bus_ids": {
            "bus1_id": bus1.id,
            "bus2_id": bus2.id,
            "bus3_id": bus3.id
        }
    }


def demo_admin_flow(data):
    """Demonstrate admin flow: Creating journeys"""
    from uuid import UUID
    
    print("\n" + "=" * 80)
    print("ADMIN FLOW: CREATING JOURNEYS")
    print("=" * 80)
    
    admin_service = get_admin_service()
    location_service = get_location_service()
    bus_service = get_bus_service()
    
    # Get locations from service
    bangalore = location_service.get_location_by_name("Bangalore Central")
    if not bangalore:
        raise ValueError("Bangalore Central location not found")
    
    mumbai = location_service.get_location_by_name("Mumbai Central")
    if not mumbai:
        raise ValueError("Mumbai Central location not found")
    
    pune = location_service.get_location_by_name("Pune Station")
    if not pune:
        raise ValueError("Pune Station location not found")
    
    # Get buses from service by hardcoded IDs
    bus1_id = data["bus_ids"]["bus1_id"]
    bus1 = bus_service.get_bus_by_id(bus1_id)
    if not bus1:
        raise ValueError(f"Bus with ID {bus1_id} not found")
    
    # Create journey: Bangalore -> Pune -> Mumbai
    print("\n1. Creating journey: Bangalore -> Pune -> Mumbai")
    print(f"   Bus Details:")
    print(f"     - Bus ID: {bus1.id}")
    print(f"     - Operator: {bus1.operator_name}")
    print(f"     - Bus Type: {bus1.bus_type}")
    print(f"     - Total Seats: {bus1.total_seats}")
    print(f"     - Amenities: {', '.join(bus1.amenities)}")
    # Define stop datetimes
    start_dt = datetime(2024, 12, 25, 10, 30)
    pune_arrival = datetime(2024, 12, 25, 14, 0)
    pune_departure = datetime(2024, 12, 25, 14, 15)
    end_dt = datetime(2024, 12, 25, 18, 45)
    
    journey1_result = admin_service.create_journey(
        bus_id=bus1.id,
        start_date_time=start_dt,
        end_date_time=end_dt,
        total_seats=40,
        bus_stops=[
            {
                "location_id": str(bangalore.id),
                "arrival_datetime": start_dt.isoformat(),
                "departure_datetime": start_dt.isoformat(),
                "stop_sequence": 1,
                "is_source": True,
                "is_destination": False
            },
            {
                "location_id": str(pune.id),
                "arrival_datetime": pune_arrival.isoformat(),
                "departure_datetime": pune_departure.isoformat(),
                "stop_sequence": 2,
                "is_source": False,
                "is_destination": False
            },
            {
                "location_id": str(mumbai.id),
                "arrival_datetime": end_dt.isoformat(),
                "departure_datetime": end_dt.isoformat(),
                "stop_sequence": 3,
                "is_source": False,
                "is_destination": True
            }
        ],
        seat_numbers=[f"{row}{col}" for row in "ABCDEFGHIJ" for col in range(1, 5)]
    )
    
    print(f"   Status: {journey1_result['status']}")
    print(f"   Journey ID: {journey1_result['journey_id']}")
    print(f"   Request ID: {journey1_result['request_id']}")
    
    # Wait a moment for consumers to process
    import time as time_module
    print("\n   Waiting for event consumers to process...")
    time_module.sleep(1.0)  # Increased wait time
    
    # Create another journey: Bangalore -> Mumbai (direct)
    print("\n2. Creating journey: Bangalore -> Mumbai (direct)")
    bus2_id = data["bus_ids"]["bus2_id"]
    bus2 = bus_service.get_bus_by_id(bus2_id)
    if not bus2:
        raise ValueError(f"Bus with ID {bus2_id} not found")
    print(f"   Bus Details:")
    print(f"     - Bus ID: {bus2.id}")
    print(f"     - Operator: {bus2.operator_name}")
    print(f"     - Bus Type: {bus2.bus_type}")
    print(f"     - Total Seats: {bus2.total_seats}")
    print(f"     - Amenities: {', '.join(bus2.amenities)}")
    # Define stop datetimes for second journey
    journey2_start = datetime(2024, 12, 25, 8, 0)
    journey2_end = datetime(2024, 12, 25, 16, 30)
    
    journey2_result = admin_service.create_journey(
        bus_id=bus2.id,
        start_date_time=journey2_start,
        end_date_time=journey2_end,
        total_seats=45,
        bus_stops=[
            {
                "location_id": str(bangalore.id),
                "arrival_datetime": journey2_start.isoformat(),
                "departure_datetime": journey2_start.isoformat(),
                "stop_sequence": 1,
                "is_source": True,
                "is_destination": False
            },
            {
                "location_id": str(mumbai.id),
                "arrival_datetime": journey2_end.isoformat(),
                "departure_datetime": journey2_end.isoformat(),
                "stop_sequence": 2,
                "is_source": False,
                "is_destination": True
            }
        ],
        seat_numbers=[f"{row}{col}" for row in "ABCDEFGHIJK" for col in range(1, 5)] + ["K5"]
    )
    
    print(f"   Status: {journey2_result['status']}")
    print(f"   Journey ID: {journey2_result['journey_id']}")
    
    time_module.sleep(1.0)  # Increased wait time
    
    return {
        "journey1_id": UUID(journey1_result['journey_id']),
        "journey2_id": UUID(journey2_result['journey_id'])
    }


def demo_search_flow(data):
    """Demonstrate search flow"""
    print("\n" + "=" * 80)
    print("SEARCH FLOW: SEARCHING FOR BUSES")
    print("=" * 80)
    
    journey_search_service = get_journey_search_service()
    location_service = get_location_service()
    
    # Get locations from service
    bangalore = location_service.get_location_by_name("Bangalore Central")
    if not bangalore:
        raise ValueError("Bangalore Central location not found")
    
    mumbai = location_service.get_location_by_name("Mumbai Central")
    if not mumbai:
        raise ValueError("Mumbai Central location not found")
    
    pune = location_service.get_location_by_name("Pune Station")
    if not pune:
        raise ValueError("Pune Station location not found")
    
    # Search: Bangalore to Mumbai
    print("\n1. Searching buses from Bangalore to Mumbai on 2024-12-25")
    search_result1 = journey_search_service.search_buses(
        from_location_id=bangalore.id,
        to_location_id=mumbai.id,
        travel_date=date(2024, 12, 25)
    )
    
    print(f"   Found {len(search_result1['journeys'])} journeys")
    for journey in search_result1['journeys']:
        print(f"   - {journey['bus_operator_name']} ({journey['bus_type']})")
        print(f"     Departure: {journey['departure_time']}, Arrival: {journey['arrival_time']}")
        print(f"     Seats Remaining: {journey['seats_remaining']}")
    
    # Search: Pune to Mumbai (intermediate stop)
    print("\n2. Searching buses from Pune to Mumbai on 2024-12-25 (intermediate stop)")
    search_result2 = journey_search_service.search_buses(
        from_location_id=pune.id,
        to_location_id=mumbai.id,
        travel_date=date(2024, 12, 25)
    )
    
    print(f"   Found {len(search_result2['journeys'])} journeys")
    for journey in search_result2['journeys']:
        print(f"   - {journey['bus_operator_name']} ({journey['bus_type']})")
        print(f"     Departure: {journey['departure_time']}, Arrival: {journey['arrival_time']}")
        print(f"     Seats Remaining: {journey['seats_remaining']}")
    
    return search_result1['journeys'][0] if search_result1['journeys'] else None


def demo_booking_flow(journey_info):
    """Demonstrate booking flow"""
    print("\n" + "=" * 80)
    print("BOOKING FLOW: BOOKING A SEAT")
    print("=" * 80)
    
    if not journey_info:
        print("No journey available for booking")
        return None
    
    booking_service = get_booking_service()
    from uuid import UUID
    
    journey_id = UUID(journey_info['journey_id'])
    user_id = uuid4()
    
    # Get available seats
    print(f"\n1. Getting available seats for journey {journey_id}")
    available_seats = booking_service.get_available_seats(journey_id)
    print(f"   Found {len(available_seats)} available seats")
    if available_seats:
        print(f"   Sample seats: {[s['seat_number'] for s in available_seats[:5]]}")
    
    if not available_seats:
        print("   No seats available!")
        return None
    
    # Lock a seat
    seat_to_book = available_seats[0]
    seat_id = UUID(seat_to_book['id'])
    print(f"\n2. Locking seat {seat_to_book['seat_number']} (ID: {seat_id})")
    lock_result = booking_service.lock_seat(seat_id, user_id)
    print(f"   Status: {lock_result.get('success', False)}")
    if not lock_result.get('success'):
        print(f"   Error: {lock_result.get('error')}")
        return None
    
    # Create booking
    print(f"\n3. Creating booking for seat {seat_to_book['seat_number']}")
    booking_result = booking_service.create_booking(
        user_id=user_id,
        seat_id=seat_id,
        bus_journey_id=journey_id,
        passenger_details={
            "name": "John Doe",
            "age": 30,
            "gender": "Male"
        },
        payment_info={
            "method": "card",
            "card_last4": "1234"
        }
    )
    
    if booking_result.get('success'):
        booking = booking_result['booking']
        print(f"   Booking ID: {booking['id']}")
        print(f"   Status: {booking['booking_status']}")
        print(f"   Source: {booking['source_location']}")
        print(f"   Destination: {booking['destination_location']}")
        print(f"   Bus: {booking['bus_operator_name']} ({booking['bus_type']})")
        print(f"   Payment Status: {booking_result['payment']['status']}")
        return booking
    else:
        print(f"   Error: {booking_result.get('error')}")
        return None


def demo_view_bookings(user_id):
    """Demonstrate viewing user bookings"""
    print("\n" + "=" * 80)
    print("VIEW BOOKINGS FLOW")
    print("=" * 80)
    
    booking_service = get_booking_service()
    
    print(f"\nGetting bookings for user {user_id}")
    bookings_result = booking_service.get_user_bookings(user_id, page=1, limit=10)
    
    print(f"   Total bookings: {bookings_result['pagination']['total_results']}")
    for booking in bookings_result['bookings']:
        print(f"\n   Booking ID: {booking['id']}")
        print(f"   Status: {booking['booking_status']}")
        print(f"   Route: {booking['source_location']} -> {booking['destination_location']}")
        print(f"   Date: {booking['journey_travel_date']}")
        print(f"   Bus: {booking['bus_operator_name']} ({booking['bus_type']})")


def demo_journey_update():
    """Demonstrate journey update flow"""
    print("\n" + "=" * 80)
    print("ADMIN FLOW: UPDATING JOURNEY")
    print("=" * 80)
    
    admin_service = get_admin_service()
    from uuid import UUID
    
    # Get a journey ID from the repository (for demo purposes)
    from app.repositories import BusJourneyRepository
    journey_repo = BusJourneyRepository()
    journeys = journey_repo.find_all()
    
    if not journeys:
        print("No journeys available to update")
        return
    
    journey = journeys[0]
    print(f"\nUpdating journey {journey.id}")
    print(f"   Current start datetime: {journey.start_date_time}")
    
    # Update start and end datetime (keeping same date, changing times)
    new_start = journey.start_date_time.replace(hour=11, minute=0)
    new_end = journey.end_date_time.replace(hour=19, minute=15)
    
    update_result = admin_service.update_journey(
        bus_journey_id=journey.id,
        changes={
            "start_date_time": new_start.isoformat(),
            "end_date_time": new_end.isoformat()
        }
    )
    
    print(f"   Status: {update_result['status']}")
    print(f"   Request ID: {update_result['request_id']}")
    
    import time as time_module
    time_module.sleep(0.5)
    
    # Check updated journey
    updated_journey = journey_repo.find_by_id(journey.id)
    if updated_journey:
        print(f"   Updated start datetime: {updated_journey.start_date_time}")


def demo_journey_cancellation():
    """Demonstrate journey cancellation flow"""
    print("\n" + "=" * 80)
    print("ADMIN FLOW: CANCELLING JOURNEY")
    print("=" * 80)
    
    admin_service = get_admin_service()
    from app.repositories import BusJourneyRepository
    journey_repo = BusJourneyRepository()
    journeys = journey_repo.find_all()
    
    if len(journeys) < 2:
        print("Need at least 2 journeys for cancellation demo")
        return
    
    # Cancel the second journey
    journey_to_cancel = journeys[1]
    print(f"\nCancelling journey {journey_to_cancel.id}")
    
    cancel_result = admin_service.cancel_journey(
        bus_journey_id=journey_to_cancel.id,
        reason="Operator request"
    )
    
    print(f"   Status: {cancel_result['status']}")
    print(f"   Request ID: {cancel_result['request_id']}")
    
    import time as time_module
    time_module.sleep(0.5)
    
    # Check cancelled journey
    cancelled_journey = journey_repo.find_by_id(journey_to_cancel.id)
    if cancelled_journey:
        print(f"   Journey status: {cancelled_journey.journey_status.value}")


def demo_journey_cancellation_with_bookings():
    """Demonstrate that bookings are cancelled when journey is cancelled"""
    print("\n" + "=" * 80)
    print("TEST CASE: JOURNEY CANCELLATION WITH EXISTING BOOKINGS")
    print("=" * 80)
    
    from uuid import UUID, uuid4
    from datetime import datetime
    import time as time_module
    
    admin_service = get_admin_service()
    booking_service = get_booking_service()
    location_service = get_location_service()
    bus_service = get_bus_service()
    from app.repositories import BusJourneyRepository, BookingRepository
    from app.models.enums import BookingStatus
    
    journey_repo = BusJourneyRepository()
    booking_repo = BookingRepository()
    
    # Get locations and bus
    bangalore = location_service.get_location_by_name("Bangalore Central")
    mumbai = location_service.get_location_by_name("Mumbai Central")
    
    if not bangalore or not mumbai:
        print("   Error: Required locations not found")
        return
    
    # Get a bus
    buses = bus_service.get_all_buses()
    if not buses:
        print("   Error: No buses available")
        return
    
    test_bus = buses[0]
    
    # Create a test journey for cancellation
    print("\n1. Creating a test journey for cancellation test")
    test_journey_start = datetime(2024, 12, 26, 10, 0)
    test_journey_end = datetime(2024, 12, 26, 18, 0)
    
    test_journey_result = admin_service.create_journey(
        bus_id=test_bus.id,
        start_date_time=test_journey_start,
        end_date_time=test_journey_end,
        total_seats=10,
        bus_stops=[
            {
                "location_id": str(bangalore.id),
                "arrival_datetime": test_journey_start.isoformat(),
                "departure_datetime": test_journey_start.isoformat(),
                "stop_sequence": 1,
                "is_source": True,
                "is_destination": False
            },
            {
                "location_id": str(mumbai.id),
                "arrival_datetime": test_journey_end.isoformat(),
                "departure_datetime": test_journey_end.isoformat(),
                "stop_sequence": 2,
                "is_source": False,
                "is_destination": True
            }
        ],
        seat_numbers=[f"A{i}" for i in range(1, 11)]
    )
    
    test_journey_id = UUID(test_journey_result['journey_id'])
    print(f"   Created test journey: {test_journey_id}")
    
    # Wait for seats to be created
    time_module.sleep(1.0)
    
    # Create multiple bookings for this journey
    print("\n2. Creating bookings for the test journey")
    bookings_created = []
    user_ids = []
    
    available_seats = booking_service.get_available_seats(test_journey_id)
    print(f"   Available seats: {len(available_seats)}")
    
    # Create 3 bookings
    for i in range(min(3, len(available_seats))):
        user_id = uuid4()
        user_ids.append(user_id)
        seat_info = available_seats[i]
        seat_id = UUID(seat_info['id'])
        
        # Lock seat
        lock_result = booking_service.lock_seat(seat_id, user_id)
        if lock_result.get('success'):
            # Create booking
            booking_result = booking_service.create_booking(
                user_id=user_id,
                seat_id=seat_id,
                bus_journey_id=test_journey_id,
                passenger_details={
                    "name": f"Test Passenger {i+1}",
                    "age": 25 + i,
                    "gender": "Male"
                },
                payment_info={
                    "method": "card",
                    "card_last4": f"123{i}"
                }
            )
            
            if booking_result.get('success'):
                booking = booking_result['booking']
                bookings_created.append(booking)
                print(f"   Created booking {i+1}: {booking['id']} (Status: {booking['booking_status']})")
    
    print(f"\n   Total bookings created: {len(bookings_created)}")
    
    # Verify bookings are confirmed
    print("\n3. Verifying bookings are confirmed before cancellation")
    for booking in bookings_created:
        booking_id = UUID(booking['id'])
        stored_booking = booking_repo.find_by_id(booking_id)
        if stored_booking:
            print(f"   Booking {booking_id}: {stored_booking.booking_status.value}")
            assert stored_booking.booking_status == BookingStatus.CONFIRMED, \
                f"Booking {booking_id} should be CONFIRMED, but is {stored_booking.booking_status.value}"
    
    # Cancel the journey
    print("\n4. Cancelling the journey")
    cancel_result = admin_service.cancel_journey(
        bus_journey_id=test_journey_id,
        reason="Test cancellation - verifying booking cancellation"
    )
    print(f"   Cancellation request status: {cancel_result['status']}")
    
    # Wait for event processing
    time_module.sleep(1.0)
    
    # Verify journey is cancelled
    print("\n5. Verifying journey is cancelled")
    cancelled_journey = journey_repo.find_by_id(test_journey_id)
    if cancelled_journey:
        print(f"   Journey status: {cancelled_journey.journey_status.value}")
        assert cancelled_journey.journey_status.value == "cancelled", \
            f"Journey should be cancelled, but status is {cancelled_journey.journey_status.value}"
    
    # Verify all bookings are cancelled
    print("\n6. Verifying all bookings are cancelled")
    all_cancelled = True
    for booking in bookings_created:
        booking_id = UUID(booking['id'])
        stored_booking = booking_repo.find_by_id(booking_id)
        if stored_booking:
            status = stored_booking.booking_status.value
            print(f"   Booking {booking_id}: {status}")
            if status != "cancelled":
                all_cancelled = False
                print(f"   [ERROR] Booking {booking_id} is not cancelled!")
            else:
                print(f"   [OK] Booking {booking_id} is correctly cancelled")
        else:
            print(f"   [WARNING] Booking {booking_id} not found")
            all_cancelled = False
    
    # Also check by querying all bookings for the journey
    journey_bookings = booking_repo.find_by_journey_id(test_journey_id)
    print(f"\n   Total bookings for journey: {len(journey_bookings)}")
    cancelled_bookings = [b for b in journey_bookings if b.booking_status == BookingStatus.CANCELLED]
    print(f"   Cancelled bookings: {len(cancelled_bookings)}")
    
    if all_cancelled and len(cancelled_bookings) == len(bookings_created):
        print("\n   [SUCCESS] All bookings were correctly cancelled when journey was cancelled!")
    else:
        print("\n   [FAILURE] Not all bookings were cancelled!")
        print(f"   Expected {len(bookings_created)} cancelled bookings, found {len(cancelled_bookings)}")
    
    print("\n" + "-" * 80)
    print("TEST CASE COMPLETED")
    print("-" * 80)


def demo_corner_cases(data, journey_ids):
    """Test various corner cases and edge scenarios"""
    print("\n" + "=" * 80)
    print("CORNER CASES & EDGE SCENARIOS TESTING")
    print("=" * 80)
    
    from uuid import UUID, uuid4
    journey_search_service = get_journey_search_service()
    booking_service = get_booking_service()
    location_service = get_location_service()
    admin_service = get_admin_service()
    
    # Test 1: Search for non-existent route
    print("\n1. Testing: Search for non-existent route")
    print("   Searching: Hyderabad -> Bangalore (no direct route)")
    hyderabad = location_service.get_location_by_name("Hyderabad Central")
    bangalore = location_service.get_location_by_name("Bangalore Central")
    if hyderabad and bangalore:
        result = journey_search_service.search_buses(
            from_location_id=hyderabad.id,
            to_location_id=bangalore.id,
            travel_date=date(2024, 12, 25)
        )
        print(f"   Result: Found {len(result['journeys'])} journeys (expected: 0)")
        assert len(result['journeys']) == 0, "Should find no journeys for non-existent route"
    
    # Test 2: Search for date with no journeys
    print("\n2. Testing: Search for date with no journeys")
    print("   Searching: Bangalore -> Mumbai on 2025-01-01 (future date)")
    mumbai = location_service.get_location_by_name("Mumbai Central")
    if bangalore and mumbai:
        result = journey_search_service.search_buses(
            from_location_id=bangalore.id,
            to_location_id=mumbai.id,
            travel_date=date(2025, 1, 1)
        )
        print(f"   Result: Found {len(result['journeys'])} journeys (expected: 0)")
        assert len(result['journeys']) == 0, "Should find no journeys for future date"
    
    # Test 3: Booking with invalid journey ID
    print("\n3. Testing: Booking with invalid journey ID")
    invalid_journey_id = uuid4()
    available_seats = booking_service.get_available_seats(invalid_journey_id)
    print(f"   Result: Found {len(available_seats)} seats (expected: 0)")
    assert len(available_seats) == 0, "Should find no seats for invalid journey"
    
    # Test 4: Booking with invalid seat ID
    print("\n4. Testing: Locking invalid seat ID")
    invalid_seat_id = uuid4()
    user_id = uuid4()
    lock_result = booking_service.lock_seat(invalid_seat_id, user_id)
    print(f"   Result: {lock_result.get('success', False)} - {lock_result.get('error', 'N/A')}")
    assert not lock_result.get('success'), "Should fail to lock invalid seat"
    
    # Test 5: Multiple bookings on same journey (until seats exhausted)
    print("\n5. Testing: Multiple bookings until seats exhausted")
    if journey_ids and 'journey1_id' in journey_ids:
        journey_id = journey_ids['journey1_id']
        available_seats = booking_service.get_available_seats(journey_id)
        print(f"   Initial available seats: {len(available_seats)}")
        
        # Try to book all available seats
        bookings_created = 0
        for i, seat_info in enumerate(available_seats[:5]):  # Limit to 5 for demo
            seat_id = UUID(seat_info['id'])
            test_user_id = uuid4()
            
            # Lock seat
            lock_result = booking_service.lock_seat(seat_id, test_user_id)
            if lock_result.get('success'):
                # Create booking
                booking_result = booking_service.create_booking(
                    user_id=test_user_id,
                    seat_id=seat_id,
                    bus_journey_id=journey_id,
                    passenger_details={"name": f"Test User {i+1}", "age": 25, "gender": "Male"},
                    payment_info={"method": "card", "card_last4": "1234"}
                )
                if booking_result.get('success'):
                    bookings_created += 1
        
        print(f"   Created {bookings_created} bookings")
        
        # Check remaining seats
        remaining_seats = booking_service.get_available_seats(journey_id)
        print(f"   Remaining available seats: {len(remaining_seats)}")
    
    # Test 6: Attempting to book already locked seat
    print("\n6. Testing: Attempting to book already locked seat")
    if journey_ids and 'journey2_id' in journey_ids:
        journey_id = journey_ids['journey2_id']
        available_seats = booking_service.get_available_seats(journey_id)
        if available_seats:
            seat_id = UUID(available_seats[0]['id'])
            user1_id = uuid4()
            user2_id = uuid4()
            
            # First user locks seat
            lock1 = booking_service.lock_seat(seat_id, user1_id)
            print(f"   User 1 lock: {lock1.get('success')}")
            
            # Second user tries to lock same seat
            lock2 = booking_service.lock_seat(seat_id, user2_id)
            print(f"   User 2 lock attempt: {lock2.get('success')} - {lock2.get('error', 'N/A')}")
            assert not lock2.get('success'), "Should fail to lock already locked seat"
    
    # Test 7: Booking after journey cancellation
    print("\n7. Testing: Search after journey cancellation")
    from app.repositories import BusJourneyRepository
    journey_repo = BusJourneyRepository()
    all_journeys = journey_repo.find_all()
    
    if len(all_journeys) > 0:
        # Find a cancelled journey
        cancelled_journey = None
        for j in all_journeys:
            if j.journey_status.value == "CANCELLED":
                cancelled_journey = j
                break
        
        if cancelled_journey:
            print(f"   Checking cancelled journey {cancelled_journey.id}")
            search_result = journey_search_service.search_buses(
                from_location_id=bangalore.id if bangalore else uuid4(),
                to_location_id=mumbai.id if mumbai else uuid4(),
                travel_date=date(2024, 12, 25)
            )
            # Cancelled journeys should not appear in search results
            found_cancelled = any(j['journey_id'] == str(cancelled_journey.id) 
                                for j in search_result['journeys'])
            print(f"   Cancelled journey in search results: {found_cancelled} (expected: False)")
            assert not found_cancelled, "Cancelled journeys should not appear in search"
    
    # Test 8: Journey spanning multiple days
    print("\n8. Testing: Journey spanning multiple days")
    bus_service = get_bus_service()
    bus3_id = data["bus_ids"]["bus3_id"]
    bus3 = bus_service.get_bus_by_id(bus3_id)
    
    if bus3 and bangalore and mumbai:
        # Create a journey that spans 2 days
        multi_day_start = datetime(2024, 12, 25, 22, 0)  # 10 PM on Dec 25
        multi_day_end = datetime(2024, 12, 26, 6, 0)    # 6 AM on Dec 26
        
        multi_day_result = admin_service.create_journey(
            bus_id=bus3.id,
            start_date_time=multi_day_start,
            end_date_time=multi_day_end,
            total_seats=35,
            bus_stops=[
                {
                    "location_id": str(bangalore.id),
                    "arrival_datetime": multi_day_start.isoformat(),
                    "departure_datetime": multi_day_start.isoformat(),
                    "stop_sequence": 1,
                    "is_source": True,
                    "is_destination": False
                },
                {
                    "location_id": str(mumbai.id),
                    "arrival_datetime": multi_day_end.isoformat(),
                    "departure_datetime": multi_day_end.isoformat(),
                    "stop_sequence": 2,
                    "is_source": False,
                    "is_destination": True
                }
            ],
            seat_numbers=[f"{row}{col}" for row in "ABCDEFG" for col in range(1, 6)]
        )
        print(f"   Created multi-day journey: {multi_day_result['journey_id']}")
        print(f"   Start: {multi_day_start}, End: {multi_day_end}")
        
        import time as time_module
        time_module.sleep(1.0)
        
        # Search for journey on start date
        search_result = journey_search_service.search_buses(
            from_location_id=bangalore.id,
            to_location_id=mumbai.id,
            travel_date=date(2024, 12, 25)
        )
        found_multi_day = any(j['journey_id'] == multi_day_result['journey_id'] 
                            for j in search_result['journeys'])
        print(f"   Multi-day journey found in search (Dec 25): {found_multi_day}")
        
        # Search for journey on end date
        search_result2 = journey_search_service.search_buses(
            from_location_id=bangalore.id,
            to_location_id=mumbai.id,
            travel_date=date(2024, 12, 26)
        )
        found_multi_day2 = any(j['journey_id'] == multi_day_result['journey_id'] 
                             for j in search_result2['journeys'])
        print(f"   Multi-day journey found in search (Dec 26): {found_multi_day2}")
    
    # Test 9: Cache behavior - search same route multiple times
    print("\n9. Testing: Cache behavior (multiple searches)")
    if bangalore and mumbai:
        import time as time_module
        start_time = time_module.time()
        result1 = journey_search_service.search_buses(
            from_location_id=bangalore.id,
            to_location_id=mumbai.id,
            travel_date=date(2024, 12, 25)
        )
        time1 = time_module.time() - start_time
        
        start_time = time_module.time()
        result2 = journey_search_service.search_buses(
            from_location_id=bangalore.id,
            to_location_id=mumbai.id,
            travel_date=date(2024, 12, 25)
        )
        time2 = time_module.time() - start_time
        
        print(f"   First search: {len(result1['journeys'])} journeys found in {time1:.4f}s")
        print(f"   Second search (cached): {len(result2['journeys'])} journeys found in {time2:.4f}s")
        print(f"   Cache should make second search faster (or similar)")
    
    # Test 10: Booking with expired lock (simulated)
    print("\n10. Testing: Booking with expired lock")
    if journey_ids and 'journey2_id' in journey_ids:
        journey_id = journey_ids['journey2_id']
        available_seats = booking_service.get_available_seats(journey_id)
        if available_seats:
            seat_id = UUID(available_seats[0]['id'])
            test_user_id = uuid4()
            
            # Lock seat
            lock_result = booking_service.lock_seat(seat_id, test_user_id)
            if lock_result.get('success'):
                # Manually expire the lock (simulating time passage)
                if hasattr(booking_service, '_seat_locks') and seat_id in booking_service._seat_locks:
                    from datetime import timedelta
                    booking_service._seat_locks[seat_id]['expires_at'] = datetime.now() - timedelta(minutes=1)
                    print(f"   Manually expired lock for seat {seat_id}")
                    
                    # Try to create booking with expired lock
                    booking_result = booking_service.create_booking(
                        user_id=test_user_id,
                        seat_id=seat_id,
                        bus_journey_id=journey_id,
                        passenger_details={"name": "Test User", "age": 25, "gender": "Male"},
                        payment_info={"method": "card", "card_last4": "1234"}
                    )
                    print(f"   Booking with expired lock: {booking_result.get('success')} - {booking_result.get('error', 'N/A')}")
    
    # Test 11: Search with invalid location IDs
    print("\n11. Testing: Search with invalid location IDs")
    invalid_from_id = uuid4()
    invalid_to_id = uuid4()
    result = journey_search_service.search_buses(
        from_location_id=invalid_from_id,
        to_location_id=invalid_to_id,
        travel_date=date(2024, 12, 25)
    )
    print(f"   Result: Found {len(result['journeys'])} journeys (expected: 0)")
    assert len(result['journeys']) == 0, "Should find no journeys for invalid locations"
    
    # Test 12: Get journey details for invalid journey
    print("\n12. Testing: Get journey details for invalid journey")
    invalid_journey_id = uuid4()
    journey_details = journey_search_service.get_journey_details(invalid_journey_id)
    print(f"   Result: {journey_details is None}")
    assert journey_details is None, "Should return None for invalid journey"
    
    print("\n" + "-" * 80)
    print("CORNER CASES TESTING COMPLETED")
    print("-" * 80)


def main():
    """Main demo function"""
    print("\n" + "=" * 80)
    print("REDBUS TICKET BOOKING PLATFORM - DEMO")
    print("=" * 80)
    
    # Initialize consumers (they will subscribe to events)
    print("\nInitializing event consumers...")
    get_booking_event_consumer()
    get_journey_search_event_consumer()
    print("Event consumers initialized and subscribed to events")
    
    # Setup initial data
    data = setup_data()
    
    # Admin flow: Create journeys
    journey_ids = demo_admin_flow(data)
    
    # Search flow
    journey_info = demo_search_flow(data)
    
    # Booking flow
    from uuid import UUID
    user_id = uuid4()
    booking = demo_booking_flow(journey_info)
    
    if booking:
        # View bookings
        demo_view_bookings(UUID(booking['user_id']))
    
    # Journey update flow
    demo_journey_update()
    
    # Journey cancellation flow
    demo_journey_cancellation()
    
    # Test case: Verify bookings are cancelled when journey is cancelled
    demo_journey_cancellation_with_bookings()
    
    # Corner cases testing
    demo_corner_cases(data, journey_ids)
    
    print("\n" + "=" * 80)
    print("DEMO COMPLETED")
    print("=" * 80)


if __name__ == "__main__":
    main()

