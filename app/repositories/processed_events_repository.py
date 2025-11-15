"""
Repository for tracking processed events (idempotency) - Singleton
"""

from typing import Dict
from uuid import UUID
from threading import Lock
from datetime import datetime


class ProcessedEventsRepository:
    """Repository for tracking processed events (idempotency) - Singleton"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(ProcessedEventsRepository, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._processed_events: Dict[UUID, Dict] = {}  # event_id -> {consumer_group, processed_at}
        self._initialized = True
    
    def is_processed(self, event_id: UUID, consumer_group: str) -> bool:
        """Check if event was already processed by a consumer group"""
        event_record = self._processed_events.get(event_id)
        if not event_record:
            return False
        return event_record.get("consumer_group") == consumer_group
    
    def mark_processed(self, event_id: UUID, consumer_group: str, event_type: str):
        """Mark an event as processed"""
        self._processed_events[event_id] = {
            "consumer_group": consumer_group,
            "event_type": event_type,
            "processed_at": datetime.now()
        }

