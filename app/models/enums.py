"""
Enumerations for domain models
"""

from enum import Enum


class JourneyStatus(Enum):
    """Journey status enumeration"""
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class SeatStatus(Enum):
    """Seat status enumeration"""
    AVAILABLE = "available"
    LOCKED = "locked"
    BOOKED = "booked"
    CANCELLED = "cancelled"


class BookingStatus(Enum):
    """Booking status enumeration"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class PaymentStatus(Enum):
    """Payment status enumeration"""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

