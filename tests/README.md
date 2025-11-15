# Unit Tests for RedBus Services

This directory contains comprehensive unit tests for all services in the RedBus Ticket Booking Platform.

## Test Structure

- `test_location_service.py` - Tests for LocationService
- `test_bus_service.py` - Tests for BusService
- `test_admin_service.py` - Tests for AdminService
- `test_journey_search_service.py` - Tests for JourneySearchService
- `test_booking_service.py` - Tests for BookingService

## Running Tests

### Using unittest (built-in, no dependencies required)

```bash
# Run all tests
python -m unittest discover -s tests -p "test_*.py"

# Run specific test file
python -m unittest tests.test_location_service

# Run with verbose output
python -m unittest discover -s tests -p "test_*.py" -v

# Run specific test class
python -m unittest tests.test_location_service.TestLocationService

# Run specific test method
python -m unittest tests.test_location_service.TestLocationService.test_create_location
```

### Alternative: Run tests directly

```bash
# Run a test file directly (if it has __main__)
python tests/test_location_service.py
```

## Test Coverage

### LocationService Tests
- ✅ Create location
- ✅ Get location by ID (found and not found)
- ✅ Get location by name (found and not found)
- ✅ Get locations by city
- ✅ Get all locations

### BusService Tests
- ✅ Create bus
- ✅ Get bus by ID (found and not found)
- ✅ Get all buses
- ✅ Get active buses

### AdminService Tests
- ✅ Create journey (publishes journey_created and seats_created events)
- ✅ Update journey (publishes journey_updated event)
- ✅ Cancel journey (publishes journey_cancelled event)

### JourneySearchService Tests
- ✅ Search buses (with results and no results)
- ✅ Get journey details (found, not found, bus not found)
- ✅ Invalidate cache

### BookingService Tests
- ✅ Get available seats (filters locked seats)
- ✅ Lock seat (success, not found, already locked, not available)
- ✅ Create booking (success and various failure scenarios)
- ✅ Get user bookings (with pagination)
- ✅ Cleanup expired locks

## Test Patterns

All tests follow these patterns:

1. **Mocking Dependencies**: All external dependencies (repositories, services, utilities) are mocked using `unittest.mock`
2. **Singleton Reset**: Singleton services are reset before each test to ensure isolation
3. **setUp Method**: Common test data (sample objects) are created in `setUp()` method
4. **Assertions**: Clear assertions using `self.assert*` methods verify expected behavior and error handling
5. **tearDown Method**: Clean up patches and resources after each test

## Notes

- Tests use `unittest.mock.patch` to mock dependencies
- Singleton services are reset between tests for isolation
- All edge cases and error scenarios are covered
- Tests are independent and can run in any order

