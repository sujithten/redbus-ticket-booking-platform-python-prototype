# How To Use RedBus Demo - Step-by-Step Guide

This guide explains how to use the RedBus Ticket Booking Platform demo, including how to create journeys, search for buses, make bookings, and test various scenarios.

**Author:** Sujith Tenali  
**Email:** tsujithonline@gmail.com

## Table of Contents

1. [Quick Start](#quick-start)
2. [Running the Demo](#running-the-demo)
3. [Understanding the Demo Flow](#understanding-the-demo-flow)
4. [Creating Journeys (Admin)](#creating-journeys-admin)
5. [Searching for Buses](#searching-for-buses)
6. [Making a Booking](#making-a-booking)
7. [Viewing Bookings](#viewing-bookings)
8. [Updating a Journey](#updating-a-journey)
9. [Cancelling a Journey](#cancelling-a-journey)
10. [Test Cases](#test-cases)
11. [Customizing the Demo](#customizing-the-demo)

## Quick Start

### Prerequisites

- Python 3.8 or higher
- No external dependencies required (uses only Python standard library)

### Running the Complete Demo

```bash
python main.py
```

This will run the complete demo including:
- Setup of initial data (locations and buses)
- Journey creation
- Bus search
- Booking creation
- Journey updates and cancellations
- Test cases

## Understanding the Demo Flow

The demo follows this sequence:

1. **Setup Phase**: Creates locations and buses
2. **Admin Flow**: Creates journeys with multiple stops
3. **Search Flow**: Searches for buses between locations
4. **Booking Flow**: Books a seat with payment
5. **View Bookings**: Displays user bookings
6. **Journey Update**: Updates journey details
7. **Journey Cancellation**: Cancels a journey
8. **Test Cases**: Verifies booking cancellation on journey cancellation
9. **Corner Cases**: Tests edge scenarios

## Creating Journeys (Admin)

### Step 1: Understanding Journey Structure

A journey consists of:
- **Bus**: The vehicle making the journey
- **Start/End DateTime**: Journey start and end times (supports multi-day journeys)
- **Bus Stops**: List of stops with arrival/departure times
- **Seats**: List of seat numbers (e.g., ["A1", "A2", ...])

### Step 2: Creating a Journey Programmatically

```python
from app.services import get_admin_service
from datetime import datetime
from uuid import UUID

admin_service = get_admin_service()

# Get bus ID (from setup or existing bus)
bus_id = UUID("your-bus-id-here")

# Define journey times
start_datetime = datetime(2024, 12, 25, 10, 30)  # Dec 25, 2024 at 10:30 AM
end_datetime = datetime(2024, 12, 25, 18, 45)    # Dec 25, 2024 at 6:45 PM

# Define bus stops
bus_stops = [
    {
        "location_id": str(source_location_id),
        "arrival_datetime": start_datetime.isoformat(),
        "departure_datetime": start_datetime.isoformat(),
        "stop_sequence": 1,
        "is_source": True,
        "is_destination": False
    },
    {
        "location_id": str(intermediate_location_id),
        "arrival_datetime": datetime(2024, 12, 25, 14, 0).isoformat(),
        "departure_datetime": datetime(2024, 12, 25, 14, 15).isoformat(),
        "stop_sequence": 2,
        "is_source": False,
        "is_destination": False
    },
    {
        "location_id": str(destination_location_id),
        "arrival_datetime": end_datetime.isoformat(),
        "departure_datetime": end_datetime.isoformat(),
        "stop_sequence": 3,
        "is_source": False,
        "is_destination": True
    }
]

# Generate seat numbers (e.g., 40 seats: A1-A4, B1-B4, ..., J1-J4)
seat_numbers = [f"{row}{col}" for row in "ABCDEFGHIJ" for col in range(1, 5)]

# Create journey
result = admin_service.create_journey(
    bus_id=bus_id,
    start_date_time=start_datetime,
    end_date_time=end_datetime,
    total_seats=40,
    bus_stops=bus_stops,
    seat_numbers=seat_numbers
)

print(f"Journey created: {result['journey_id']}")
print(f"Status: {result['status']}")
```

### Step 3: Understanding the Response

The `create_journey` method returns immediately with:
- `status`: "accepted" (request accepted, processing asynchronously)
- `journey_id`: UUID of the created journey
- `request_id`: UUID for tracking the request

**Note**: The journey is created asynchronously via events. Wait 1-2 seconds for processing to complete.

### Step 4: Multi-Day Journey Example

For journeys spanning multiple days:

```python
# Journey starting on Dec 25 at 10 PM, ending on Dec 26 at 6 AM
start_datetime = datetime(2024, 12, 25, 22, 0)  # 10 PM on Dec 25
end_datetime = datetime(2024, 12, 26, 6, 0)     # 6 AM on Dec 26

# The journey will appear in searches for both Dec 25 and Dec 26
```

## Searching for Buses

### Step 1: Get Location IDs

```python
from app.services import get_location_service

location_service = get_location_service()

# Get location by name
bangalore = location_service.get_location_by_name("Bangalore Central")
mumbai = location_service.get_location_by_name("Mumbai Central")

if bangalore and mumbai:
    from_location_id = bangalore.id
    to_location_id = mumbai.id
```

### Step 2: Perform Search

```python
from app.services import get_journey_search_service
from datetime import date

journey_search_service = get_journey_search_service()

# Search for buses
result = journey_search_service.search_buses(
    from_location_id=from_location_id,
    to_location_id=to_location_id,
    travel_date=date(2024, 12, 25)  # Search for Dec 25, 2024
)

# Process results
print(f"Found {len(result['journeys'])} journeys")
for journey in result['journeys']:
    print(f"  - {journey['bus_operator_name']} ({journey['bus_type']})")
    print(f"    Departure: {journey['departure_time']}")
    print(f"    Arrival: {journey['arrival_time']}")
    print(f"    Seats Remaining: {journey['seats_remaining']}")
```

### Step 3: Understanding Search Results

The search returns:
- `journeys`: List of matching journeys with:
  - `journey_id`: UUID of the journey
  - `bus_operator_name`: Name of the bus operator
  - `bus_type`: Type of bus (AC Sleeper, Non-AC Seater, etc.)
  - `departure_time`: Departure time at source
  - `arrival_time`: Arrival time at destination
  - `seats_remaining`: Number of available seats
  - `journey_status`: Status of the journey

### Step 4: Intermediate Stop Search

You can search for journeys between any two stops, not just source-destination:

```python
# Search from Pune to Mumbai (intermediate stop)
pune = location_service.get_location_by_name("Pune Station")
result = journey_search_service.search_buses(
    from_location_id=pune.id,
    to_location_id=mumbai.id,
    travel_date=date(2024, 12, 25)
)
```

## Making a Booking

### Step 1: Get Available Seats

```python
from app.services import get_booking_service
from uuid import UUID

booking_service = get_booking_service()

# Get journey ID from search results
journey_id = UUID("journey-id-from-search")

# Get available seats
available_seats = booking_service.get_available_seats(journey_id)

print(f"Available seats: {len(available_seats)}")
for seat in available_seats[:10]:  # Show first 10
    print(f"  - {seat['seat_number']} (ID: {seat['id']})")
```

### Step 2: Lock a Seat

Before booking, you must lock a seat (10-minute hold):

```python
from uuid import uuid4

user_id = uuid4()  # Generate or use existing user ID
seat_id = UUID(available_seats[0]['id'])  # Select a seat

# Lock the seat
lock_result = booking_service.lock_seat(seat_id, user_id)

if lock_result.get('success'):
    print("Seat locked successfully")
    print(f"Lock expires in 10 minutes")
else:
    print(f"Failed to lock seat: {lock_result.get('error')}")
```

### Step 3: Create the Booking

```python
# Create booking (must be done within 10 minutes of locking)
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
    print(f"Booking confirmed!")
    print(f"  Booking ID: {booking['id']}")
    print(f"  Status: {booking['booking_status']}")
    print(f"  Route: {booking['source_location']} -> {booking['destination_location']}")
    print(f"  Payment: {booking_result['payment']['status']}")
else:
    print(f"Booking failed: {booking_result.get('error')}")
```

### Step 4: Understanding Booking Flow

1. **Lock Seat**: Reserves the seat for 10 minutes
2. **Create Booking**: Confirms the booking with payment
3. **Event Processing**: 
   - `booking_confirmed` event is published
   - Journey seats_remaining is updated asynchronously
   - Seat status changes to BOOKED

## Viewing Bookings

### Get User Bookings

```python
from app.services import get_booking_service

booking_service = get_booking_service()

# Get bookings for a user
user_id = UUID("your-user-id")

bookings_result = booking_service.get_user_bookings(
    user_id=user_id,
    page=1,
    limit=20
)

print(f"Total bookings: {bookings_result['pagination']['total_results']}")
print(f"Page: {bookings_result['pagination']['current_page']}")
print(f"Total pages: {bookings_result['pagination']['total_pages']}")

for booking in bookings_result['bookings']:
    print(f"\nBooking ID: {booking['id']}")
    print(f"  Status: {booking['booking_status']}")
    print(f"  Route: {booking['source_location']} -> {booking['destination_location']}")
    print(f"  Date: {booking['journey_travel_date']}")
    print(f"  Bus: {booking['bus_operator_name']} ({booking['bus_type']})")
```

## Updating a Journey

### Update Journey Details

```python
from app.services import get_admin_service
from datetime import datetime

admin_service = get_admin_service()
journey_id = UUID("journey-id-to-update")

# Update journey (e.g., change departure time)
update_result = admin_service.update_journey(
    bus_journey_id=journey_id,
    changes={
        "start_date_time": datetime(2024, 12, 25, 11, 0).isoformat(),
        "end_date_time": datetime(2024, 12, 25, 19, 0).isoformat()
    }
)

print(f"Update request status: {update_result['status']}")
print(f"Request ID: {update_result['request_id']}")

# Wait for processing (1-2 seconds)
import time
time.sleep(1.0)
```

### What Happens on Update

1. `journey_updated` event is published
2. Journey details are updated in database
3. Cache is invalidated
4. If start/end times change, non-booked seats are cancelled
5. Booked seats remain unchanged

## Cancelling a Journey

### Cancel a Journey

```python
from app.services import get_admin_service

admin_service = get_admin_service()
journey_id = UUID("journey-id-to-cancel")

cancel_result = admin_service.cancel_journey(
    bus_journey_id=journey_id,
    reason="Operator request"
)

print(f"Cancellation request status: {cancel_result['status']}")
print(f"Request ID: {cancel_result['request_id']}")

# Wait for processing
import time
time.sleep(1.0)
```

### What Happens on Cancellation

1. `journey_cancelled` event is published
2. Journey status changes to CANCELLED
3. **All seats** for the journey are cancelled
4. **All bookings** for the journey are automatically cancelled
5. Cache is invalidated
6. Journey no longer appears in search results

## Test Cases

### Test Case: Journey Cancellation with Bookings

The demo includes a test that verifies bookings are cancelled when a journey is cancelled:

```python
# This is automatically run in the demo
# It:
# 1. Creates a test journey
# 2. Creates 3 bookings for that journey
# 3. Verifies bookings are confirmed
# 4. Cancels the journey
# 5. Verifies all bookings are cancelled
```

### Running Corner Case Tests

The demo includes 12 corner case tests:
1. Search for non-existent route
2. Search for date with no journeys
3. Booking with invalid journey ID
4. Locking invalid seat ID
5. Multiple bookings until seats exhausted
6. Attempting to book already locked seat
7. Search after journey cancellation
8. Journey spanning multiple days
9. Cache behavior testing
10. Booking with expired lock
11. Search with invalid location IDs
12. Get journey details for invalid journey

## Customizing the Demo

### Adding Your Own Locations

```python
from app.services import get_location_service

location_service = get_location_service()

# Create a new location
new_location = location_service.create_location(
    name="Delhi Central",
    city="Delhi",
    state="Delhi",
    pincode="110001"
)

print(f"Created location: {new_location.name} (ID: {new_location.id})")
```

### Adding Your Own Buses

```python
from app.services import get_bus_service

bus_service = get_bus_service()

# Create a new bus
new_bus = bus_service.create_bus(
    operator_name="Express Travels",
    bus_type="AC Sleeper",
    total_seats=50,
    amenities=["WiFi", "Charging", "AC", "Entertainment"]
)

print(f"Created bus: {new_bus.operator_name} (ID: {new_bus.id})")
```

### Creating a Custom Journey

```python
from app.services import get_admin_service, get_location_service, get_bus_service
from datetime import datetime
from uuid import UUID

# Get services
admin_service = get_admin_service()
location_service = get_location_service()
bus_service = get_bus_service()

# Get locations
source = location_service.get_location_by_name("Bangalore Central")
destination = location_service.get_location_by_name("Mumbai Central")

# Get a bus
buses = bus_service.get_all_buses()
bus = buses[0]  # Use first available bus

# Define your journey
start_time = datetime(2024, 12, 27, 9, 0)   # Dec 27, 9 AM
end_time = datetime(2024, 12, 27, 17, 30)    # Dec 27, 5:30 PM

# Create journey
result = admin_service.create_journey(
    bus_id=bus.id,
    start_date_time=start_time,
    end_date_time=end_time,
    total_seats=bus.total_seats,
    bus_stops=[
        {
            "location_id": str(source.id),
            "arrival_datetime": start_time.isoformat(),
            "departure_datetime": start_time.isoformat(),
            "stop_sequence": 1,
            "is_source": True,
            "is_destination": False
        },
        {
            "location_id": str(destination.id),
            "arrival_datetime": end_time.isoformat(),
            "departure_datetime": end_time.isoformat(),
            "stop_sequence": 2,
            "is_source": False,
            "is_destination": True
        }
    ],
    seat_numbers=[f"{row}{col}" for row in "ABCDEFGHIJ" for col in range(1, 5)]
)

print(f"Journey created: {result['journey_id']}")
```

### Making Multiple Bookings

```python
from app.services import get_booking_service
from uuid import uuid4, UUID
import time

booking_service = get_booking_service()
journey_id = UUID("your-journey-id")

# Get available seats
available_seats = booking_service.get_available_seats(journey_id)

# Book multiple seats
bookings_created = []
for i, seat_info in enumerate(available_seats[:5]):  # Book first 5 seats
    user_id = uuid4()
    seat_id = UUID(seat_info['id'])
    
    # Lock seat
    lock_result = booking_service.lock_seat(seat_id, user_id)
    if lock_result.get('success'):
        # Create booking
        booking_result = booking_service.create_booking(
            user_id=user_id,
            seat_id=seat_id,
            bus_journey_id=journey_id,
            passenger_details={
                "name": f"Passenger {i+1}",
                "age": 25 + i,
                "gender": "Male"
            },
            payment_info={
                "method": "card",
                "card_last4": f"123{i}"
            }
        )
        
        if booking_result.get('success'):
            bookings_created.append(booking_result['booking'])
            print(f"Booking {i+1} created: {booking_result['booking']['id']}")
    
    # Small delay to avoid race conditions
    time.sleep(0.1)

print(f"\nTotal bookings created: {len(bookings_created)}")
```

## Common Patterns

### Pattern 1: Complete Booking Flow

```python
from app.services import (
    get_location_service, get_bus_service, get_admin_service,
    get_journey_search_service, get_booking_service
)
from datetime import datetime, date
from uuid import uuid4, UUID
import time

# 1. Setup
location_service = get_location_service()
bus_service = get_bus_service()
admin_service = get_admin_service()
journey_search_service = get_journey_search_service()
booking_service = get_booking_service()

# 2. Get locations
source = location_service.get_location_by_name("Bangalore Central")
dest = location_service.get_location_by_name("Mumbai Central")

# 3. Get bus
bus = bus_service.get_all_buses()[0]

# 4. Create journey
journey_result = admin_service.create_journey(
    bus_id=bus.id,
    start_date_time=datetime(2024, 12, 28, 10, 0),
    end_date_time=datetime(2024, 12, 28, 18, 0),
    total_seats=40,
    bus_stops=[...],
    seat_numbers=[...]
)
time.sleep(1.0)  # Wait for processing

# 5. Search for journey
search_result = journey_search_service.search_buses(
    from_location_id=source.id,
    to_location_id=dest.id,
    travel_date=date(2024, 12, 28)
)

# 6. Book a seat
if search_result['journeys']:
    journey_id = UUID(search_result['journeys'][0]['journey_id'])
    available_seats = booking_service.get_available_seats(journey_id)
    
    if available_seats:
        user_id = uuid4()
        seat_id = UUID(available_seats[0]['id'])
        
        # Lock and book
        booking_service.lock_seat(seat_id, user_id)
        booking_result = booking_service.create_booking(
            user_id=user_id,
            seat_id=seat_id,
            bus_journey_id=journey_id,
            passenger_details={"name": "Test User", "age": 30, "gender": "Male"},
            payment_info={"method": "card", "card_last4": "1234"}
        )
        
        print(f"Booking created: {booking_result['booking']['id']}")
```

### Pattern 2: Verify Journey Cancellation Cancels Bookings

```python
from app.services import get_admin_service, get_booking_service
from app.repositories import BookingRepository
from app.models.enums import BookingStatus
from uuid import UUID
import time

admin_service = get_admin_service()
booking_service = get_booking_service()
booking_repo = BookingRepository()

# 1. Create journey and bookings (as shown above)
journey_id = UUID("your-journey-id")
# ... create bookings ...

# 2. Verify bookings are confirmed
bookings = booking_repo.find_by_journey_id(journey_id)
for booking in bookings:
    assert booking.booking_status == BookingStatus.CONFIRMED

# 3. Cancel journey
admin_service.cancel_journey(journey_id, reason="Test")
time.sleep(1.0)

# 4. Verify all bookings are cancelled
bookings = booking_repo.find_by_journey_id(journey_id)
for booking in bookings:
    assert booking.booking_status == BookingStatus.CANCELLED
    print(f"Booking {booking.id} is cancelled")
```

## Troubleshooting

### Issue: Journey not appearing in search

**Solution**: 
- Wait 1-2 seconds after creating journey (async processing)
- Check if journey date matches search date
- Verify journey status is SCHEDULED (not CANCELLED)

### Issue: Seat lock expired

**Solution**:
- Lock expires after 10 minutes
- Create booking immediately after locking
- If expired, lock the seat again

### Issue: Booking failed - "Seat not found"

**Solution**:
- Verify seat ID is correct
- Check if seat belongs to the journey
- Ensure seat exists in the system

### Issue: No seats available

**Solution**:
- Check if all seats are booked
- Verify journey has seats created
- Check if seats are locked (they won't appear in available seats)

## Best Practices

1. **Always wait after async operations**: Wait 1-2 seconds after creating/updating journeys
2. **Lock before booking**: Always lock a seat before creating a booking
3. **Handle errors**: Check `success` field in all service responses
4. **Use UUIDs correctly**: Convert string UUIDs to UUID objects when needed
5. **Check availability**: Always check seat availability before attempting to book
6. **Verify status**: After operations, verify the expected state changes

## Advanced Usage

### Custom Event Handling

The demo uses event-driven architecture. Events are processed asynchronously:

- `journey_created`: Journey and seats are created
- `journey_updated`: Journey details updated, cache invalidated
- `journey_cancelled`: Journey, seats, and bookings cancelled
- `booking_confirmed`: Seats remaining updated
- `seats_created`: Seats are created for a journey

### Cache Management

```python
from app.services import get_journey_search_service

journey_search_service = get_journey_search_service()

# Invalidate cache for a specific journey
journey_id = UUID("journey-id")
journey_search_service.invalidate_cache(journey_id)

# Cache is automatically invalidated on:
# - Journey updates
# - Journey cancellations
# - Booking confirmations
```

### Direct Repository Access

For advanced scenarios, you can access repositories directly:

```python
from app.repositories import (
    BusJourneyRepository, BookingRepository, SeatRepository
)

journey_repo = BusJourneyRepository()
booking_repo = BookingRepository()
seat_repo = SeatRepository()

# Find all journeys
all_journeys = journey_repo.find_all()

# Find bookings by journey
bookings = booking_repo.find_by_journey_id(journey_id)

# Find seats by journey
seats = seat_repo.find_by_journey_id(journey_id)
```

## Summary

This guide covers:
- ✅ Creating journeys with multiple stops
- ✅ Searching for buses between locations
- ✅ Locking and booking seats
- ✅ Viewing user bookings
- ✅ Updating and cancelling journeys
- ✅ Understanding async event processing
- ✅ Testing edge cases

For more details, refer to the main [README.md](README.md) file.

---

**Author:** Sujith Tenali  
**Email:** tsujithonline@gmail.com  
**CV/Resume:** [View CV](https://drive.google.com/file/d/1_OX7wP0wvWeFwBWnLYx-MLnwgtqvviKl/view?usp=sharing)

