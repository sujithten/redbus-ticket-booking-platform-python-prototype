# RedBus Ticket Booking Platform - Python Prototype

A production-level Python prototype of the RedBus ticket booking platform with in-memory storage, implementing event-driven microservices architecture with asynchronous event processing.

**Author:** Sujith Tenali  
**Email:** tsujithonline@gmail.com  
**CV/Resume:** [View CV](https://drive.google.com/file/d/1_OX7wP0wvWeFwBWnLYx-MLnwgtqvviKl/view?usp=sharing)

## Architecture

This prototype implements:
- **Microservices Architecture**: Separate services for Journey Search, Booking, and Admin operations
- **Event-Driven Design**: Kafka-like in-memory event bus with asynchronous processing using ThreadPoolExecutor
- **Repository Pattern**: In-memory data storage mimicking database repositories
- **Cache-Aside Pattern**: Redis-like caching for journey queries with cache-aside implementation
- **Singleton Pattern**: All services and consumers use singleton pattern for single instance management
- **Design Patterns**: Repository, Service Layer, Event Publisher/Subscriber, Singleton, Cache-Aside

## Project Structure

```
.
├── app/                           # Main application package
│   ├── __init__.py
│   ├── models/                    # Domain entities
│   │   ├── __init__.py
│   │   ├── enums.py               # Enumerations (JourneyStatus, SeatStatus, etc.)
│   │   ├── location.py            # Location entity
│   │   ├── bus.py                 # Bus entity
│   │   ├── bus_journey.py         # BusJourney entity (with embedded bus stops)
│   │   ├── bus_stop.py            # BusStop entity
│   │   ├── seat.py                # Seat entity
│   │   ├── booking.py             # Booking entity
│   │   └── event.py               # Event entity
│   ├── repositories/              # Data access layer
│   │   ├── __init__.py
│   │   ├── location_repository.py
│   │   ├── bus_repository.py
│   │   ├── bus_journey_repository.py
│   │   ├── journey_cache_repository.py  # Cache-aside pattern for journey queries
│   │   ├── seat_repository.py
│   │   ├── booking_repository.py
│   │   └── processed_events_repository.py
│   ├── services/                  # Business logic layer
│   │   ├── __init__.py
│   │   ├── location_service.py
│   │   ├── bus_service.py
│   │   ├── journey_search_service.py
│   │   ├── booking_service.py
│   │   └── admin_service.py
│   ├── consumers/                 # Event consumers
│   │   ├── __init__.py
│   │   ├── booking_event_consumer.py
│   │   └── journey_search_event_consumer.py
│   └── utils/                     # Utility classes
│       ├── __init__.py
│       ├── event_publisher.py     # Kafka-like async event bus with ThreadPoolExecutor
│       ├── redis_cache.py         # Redis-like in-memory cache
│       └── payment_processor.py   # Payment processing
├── tests/                         # Unit tests
│   ├── __init__.py
│   ├── test_location_service.py
│   ├── test_bus_service.py
│   ├── test_admin_service.py
│   ├── test_journey_search_service.py
│   ├── test_booking_service.py
│   └── README.md                  # Test documentation
├── main.py                        # Entry point
├── red_bus_demo.py                # Comprehensive demo with test cases
└── README.md                      # This file
```

## Key Features

### 1. **Admin Service**
- Create journeys with multiple stops
- Update journey details
- Cancel journeys
- Fully async via event-driven architecture
- Publishes `journey_created`, `journey_updated`, and `journey_cancelled` events

### 2. **Journey Search Service**
- Search buses between any two stops (not just source-destination)
- Support for intermediate stops
- Multi-day journey support (journeys spanning multiple days)
- Redis-like caching with cache-aside pattern
- Cache invalidation on journey updates/cancellations

### 3. **Booking Service**
- View available seats
- Lock seats (10-minute hold with Redis-like in-memory locks)
- Create bookings with payment processing
- View user bookings with pagination
- Seat lock cleanup (background job)
- Automatic booking cancellation when journey is cancelled

### 4. **Event Consumers**
- **Booking Event Consumer**: Handles seat creation, journey updates, cancellations, booking cancellations
- **Journey Search Event Consumer**: Handles journey creation, booking confirmations, updates, cache invalidation
- Idempotent event processing
- Automatic event subscription
- Asynchronous event processing via ThreadPoolExecutor

### 5. **Caching Layer**
- **Redis-like Cache**: In-memory cache for journey entities
- **Cache-Aside Pattern**: Check cache first, fall back to database
- **Route Query Caching**: Cache search results by route and date
- **Automatic Cache Population**: Cache populated on event arrival and cache misses
- **Cache Invalidation**: Automatic invalidation on journey updates/cancellations

## Asynchronous Event Processing (Kafka-like Behavior)

### ThreadPoolExecutor Implementation

The platform uses `ThreadPoolExecutor` to replicate production-level Kafka asynchronous event processing:

```python
# Event Publisher uses ThreadPoolExecutor for async processing
from concurrent.futures import ThreadPoolExecutor

class EventPublisher:
    def __init__(self):
        self._executor = ThreadPoolExecutor(max_workers=10)
    
    def publish(self, topic: str, event: Event):
        # Submit callbacks to thread pool for non-blocking execution
        for callback in self._subscribers.get(topic, []):
            self._executor.submit(self._execute_callback, callback, event)
```

### How It Replicates Kafka Behavior

1. **Non-Blocking Publishing**: 
   - `publish()` method returns immediately
   - Event processing happens in background threads
   - Mimics Kafka's async message publishing

2. **Asynchronous Consumption**:
   - Consumers process events in separate threads
   - Multiple consumers can process events concurrently
   - No blocking of the main application flow

3. **Event Ordering**:
   - Events are processed in the order they arrive
   - Each consumer processes events sequentially per topic

4. **Error Handling**:
   - Errors in event processing don't crash the application
   - Errors are logged and processing continues
   - In production, failed events would go to Dead Letter Queue (DLQ)

5. **Idempotency**:
   - Events are tracked to prevent duplicate processing
   - Each consumer maintains its own processed events log
   - Mimics Kafka's offset management

### Event Flow Example

```python
# Admin Service publishes event (non-blocking)
admin_service.create_journey(...)
# Returns immediately with "accepted" status

# Event is processed asynchronously by consumers
# JourneySearchEventConsumer: Creates journey in cache and DB
# BookingEventConsumer: Creates seats
# All happens in background threads
```

### Production Kafka Equivalents

| This Implementation | Production Kafka |
|---------------------|-----------------|
| ThreadPoolExecutor | Kafka Brokers |
| EventPublisher | Kafka Producer |
| Event Consumers | Kafka Consumers |
| Topics (strings) | Kafka Topics |
| ProcessedEventsRepository | Kafka Offset Management |
| Thread-based async | Kafka's async message processing |

## Design Patterns Used

1. **Singleton Pattern**: All services and consumers are singletons
2. **Repository Pattern**: Data access abstraction
3. **Service Layer Pattern**: Business logic separation
4. **Event-Driven Architecture**: Pub-Sub pattern for async communication
5. **Cache-Aside Pattern**: Redis-like caching with fallback to database
6. **Factory Pattern**: Global getter functions for services/consumers

## Running the Demo

```bash
python main.py
```

Or directly:

```bash
python red_bus_demo.py
```

## Deployment Strategy

**🚀 For production deployment strategy using ArgoCD with canary rollouts (5% → 10% → 20% → 50% → 100%) for services and canary validation → full switch (0% → 100%) for consumers, see [DEPLOYMENT.md](DEPLOYMENT.md)**

The deployment guide includes:
- ArgoCD-based GitOps deployment configuration
- Canary rollout strategy for service pods (gradual traffic increase)
- Consumer deployment strategy (canary pods validation → full switch)
- Monitoring and automated rollback mechanisms
- Production-ready Kubernetes manifests

### Key Deployment Strategies

**Services:**
- Canary rollout: 5% → 10% → 20% → 50% → 100% traffic progression
- Gradual traffic increase with monitoring pauses
- Automated analysis for promotion decisions

**Consumers:**
- Canary pods: Deploy 1-2 pods in same consumer group for verification
- Real production validation: Canary pods process real events from assigned partitions
- Full switch: Single 0% → 100% switch after canary validation
- No duplicate processing: Same consumer group ensures each event processed once

## Step-by-Step Guide (HOWTO.md)

**📖 For detailed step-by-step instructions on how to use the demo, create custom journeys, make bookings, and verify custom test cases, see [HOWTO.md](HOWTO.md)**

The HOWTO guide includes:
- **Complete workflow examples**: Step-by-step code examples for all operations
- **Creating journeys**: How to create journeys with multiple stops, multi-day journeys
- **Making bookings**: Detailed booking flow from seat selection to payment
- **Custom test cases**: How to create and verify custom test scenarios
- **Troubleshooting**: Common issues and solutions
- **Best practices**: Tips for using the platform effectively
- **Advanced usage**: Direct repository access, cache management, event handling

**Use the HOWTO guide when you need to:**
- Create custom journeys for testing
- Verify specific scenarios (e.g., booking cancellation on journey cancellation)
- Understand the complete booking flow
- Test edge cases and custom scenarios
- Debug issues with journey creation or bookings

The demo includes:

1. **Setup**: Initial data (locations and buses)
2. **Admin Flow**: Create journeys via Admin Service
3. **Search Flow**: Search for buses between locations
4. **Booking Flow**: Book a seat with payment
5. **View Bookings**: Display user bookings
6. **Journey Update**: Update journey details
7. **Journey Cancellation**: Cancel a journey
8. **Test Case**: Verify bookings are cancelled when journey is cancelled
9. **Corner Cases**: Comprehensive edge case testing

### Demo Test Cases

The demo includes extensive test cases:

- **Journey Cancellation with Bookings**: Verifies that all bookings are automatically cancelled when a journey is cancelled
- **Non-existent Routes**: Search for routes that don't exist
- **Future Dates**: Search for dates with no journeys
- **Invalid IDs**: Test with invalid journey/seat/location IDs
- **Multiple Bookings**: Create multiple bookings on same journey
- **Concurrent Booking Attempts**: Test seat locking behavior
- **Multi-day Journeys**: Test journeys spanning multiple days
- **Cache Behavior**: Verify caching performance
- **Expired Locks**: Test seat lock expiration
- **Invalid Inputs**: Test error handling

**📖 For step-by-step instructions on creating and verifying custom test cases, see [HOWTO.md](HOWTO.md) - Section: "Test Cases" and "Customizing the Demo"**

## Unit Tests

Comprehensive unit tests are available for all services using Python's built-in `unittest` framework.

### Running Tests

```bash
# Run all tests
python -m unittest discover -s tests -p "test_*.py" -v

# Run specific test file
python -m unittest tests.test_location_service -v

# Run specific test class
python -m unittest tests.test_location_service.TestLocationService -v
```

### Test Coverage

- **LocationService**: 7 tests (create, get by ID/name, get by city, get all)
- **BusService**: 5 tests (create, get by ID, get all, get active)
- **AdminService**: 3 tests (create journey, update journey, cancel journey)
- **JourneySearchService**: 5 tests (search, get details, cache invalidation)
- **BookingService**: 17 tests (seats, locking, booking creation, pagination, cleanup)

**Total: 37 unit tests** - All passing ✅

See `tests/README.md` for detailed test documentation.

## Example Usage

### Search for Buses

```python
from app.services import get_journey_search_service
from datetime import date
from uuid import UUID

service = get_journey_search_service()
result = service.search_buses(
    from_location_id=UUID("..."),
    to_location_id=UUID("..."),
    travel_date=date(2024, 12, 25)
)
```

### Create a Booking

```python
from app.services import get_booking_service
from uuid import UUID

service = get_booking_service()

# Lock a seat
lock_result = service.lock_seat(seat_id=UUID("..."), user_id=UUID("..."))

# Create booking
booking_result = service.create_booking(
    user_id=UUID("..."),
    seat_id=UUID("..."),
    bus_journey_id=UUID("..."),
    passenger_details={"name": "John Doe", "age": 30, "gender": "Male"},
    payment_info={"method": "card", "card_last4": "1234"}
)
```

### Create a Journey (Admin)

```python
from app.services import get_admin_service
from datetime import datetime
from uuid import UUID

admin_service = get_admin_service()

result = admin_service.create_journey(
    bus_id=UUID("..."),
    start_date_time=datetime(2024, 12, 25, 10, 30),
    end_date_time=datetime(2024, 12, 25, 18, 45),
    total_seats=40,
    bus_stops=[
        {
            "location_id": str(UUID("...")),
            "arrival_datetime": datetime(2024, 12, 25, 10, 30).isoformat(),
            "departure_datetime": datetime(2024, 12, 25, 10, 30).isoformat(),
            "stop_sequence": 1,
            "is_source": True,
            "is_destination": False
        }
    ],
    seat_numbers=["A1", "A2", "A3", ...]
)
```

## Key Implementation Details

### In-Memory Storage
- All data stored in Python dictionaries (class attributes)
- No external database required
- Perfect for prototyping and testing

### Asynchronous Event Processing
- **ThreadPoolExecutor**: Events processed in background threads
- **Non-blocking**: Event publishing returns immediately
- **Concurrent Processing**: Multiple consumers process events simultaneously
- **Error Isolation**: Errors in one consumer don't affect others
- **Idempotency**: Duplicate event processing prevented

### Redis-like Caching
- **Journey Entity Cache**: Individual journeys cached by ID
- **Route Query Cache**: Search results cached by route and date
- **Cache-Aside Pattern**: Check cache first, fallback to database
- **Automatic Population**: Cache populated on event arrival and cache misses
- **Smart Invalidation**: Cache invalidated on relevant updates

### Seat Locking
- In-memory locks (Redis-like)
- 10-minute TTL
- Background cleanup job
- Prevents concurrent booking conflicts

### Payment Processing
- Simplified payment processor
- Always succeeds (for demo purposes)
- No actual payment gateway integration

### Journey Cancellation Flow
- When a journey is cancelled:
  1. `journey_cancelled` event is published
  2. `BookingEventConsumer` processes the event
  3. All seats for the journey are cancelled
  4. All bookings for the journey are automatically cancelled
  5. Cache is invalidated

## Data Models

### BusJourney
- Uses `start_date_time` and `end_date_time` (datetime objects) to support multi-day journeys
- Embeds `BusStop` objects directly (mimics SQL JOIN)
- Helper methods: `get_source_stop()`, `get_destination_stop()`, `get_stops_between()`

### BusStop
- Uses `arrival_datetime` and `departure_datetime` (datetime objects)
- Embedded within `BusJourney` for efficient querying

## Notes

- **No Fare Handling**: As per design requirements, fare details are not included
- **In-Memory Only**: All data is lost when program exits
- **Async Events**: Events are processed asynchronously using ThreadPoolExecutor
- **Simple Payment**: Payment always succeeds (no real gateway)
- **Redis-like Cache**: In-memory cache mimics Redis behavior
- **Multi-day Support**: Journeys can span multiple days

## Production Considerations

For production use, you would:

1. **Database**: Replace in-memory storage with PostgreSQL/MongoDB
2. **Event Streaming**: Use real Apache Kafka for event streaming
3. **Caching**: Use Redis for distributed caching
4. **Payment**: Integrate with payment gateways (Stripe, Razorpay, etc.)
5. **Authentication**: Add JWT-based authentication/authorization
6. **Error Handling**: Implement retry mechanisms and Dead Letter Queues
7. **Monitoring**: Add logging, metrics, and distributed tracing
8. **API Layer**: Add REST/GraphQL API endpoints
9. **Load Balancing**: Use load balancers for high availability
10. **Containerization**: Dockerize services for easy deployment

## Code Quality

- Production-level code structure
- Comprehensive comments explaining async behavior
- Type hints throughout
- Clear separation of concerns
- Easy to understand and extend
- **37 unit tests** covering all services
- Comprehensive demo with edge case testing

## Testing

### Unit Tests
- All services have comprehensive unit tests
- Tests use `unittest` framework (no external dependencies)
- Mocked dependencies for isolation
- 100% service method coverage

### Demo Tests
- Integration-style tests in demo file
- Edge cases and corner scenarios
- Journey cancellation verification
- Cache behavior testing

## License

This is a prototype/demo project for educational purposes.

---

**Author:** Sujith Tenali  
**Email:** tsujithonline@gmail.com  
**CV/Resume:** [View CV](https://drive.google.com/file/d/1_OX7wP0wvWeFwBWnLYx-MLnwgtqvviKl/view?usp=sharing)
