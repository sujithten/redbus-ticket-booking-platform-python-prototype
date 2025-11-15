"""
Event Publisher - In-memory Kafka-like event bus
Implements pub-sub pattern for event-driven architecture
"""

from typing import Dict, List, Callable
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
import atexit

from app.models.event import Event


class EventPublisher:
    """
    Singleton Event Publisher
    Mimics Kafka functionality with in-memory storage
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        """Singleton pattern implementation"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(EventPublisher, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize event publisher (only once due to singleton)"""
        if self._initialized:
            return
        
        self._topics: Dict[str, List[Event]] = {}  # topic_name -> list of events
        self._subscribers: Dict[str, List[Callable]] = {}  # topic_name -> list of callbacks
        self._lock = Lock()
        # ThreadPoolExecutor for async event processing
        self._executor = ThreadPoolExecutor(max_workers=10, thread_name_prefix="event-handler")
        # Register shutdown hook
        atexit.register(self._shutdown)
        self._initialized = True
    
    def _shutdown(self):
        """Shutdown thread pool executor"""
        if hasattr(self, '_executor'):
            self._executor.shutdown(wait=True)
    
    def publish(self, topic: str, event: Event):
        """
        Publish an event to a topic (asynchronously using ThreadPoolExecutor)
        
        Args:
            topic: Topic name (e.g., 'bus-journey-events')
            event: Event object to publish
        """
        with self._lock:
            if topic not in self._topics:
                self._topics[topic] = []
            
            self._topics[topic].append(event)
            
            # Notify subscribers asynchronously using ThreadPoolExecutor
            if topic in self._subscribers:
                # Create a copy of subscribers list to avoid holding lock during execution
                subscribers = self._subscribers[topic].copy()
                
                # Submit each callback to thread pool for async execution
                for callback in subscribers:
                    self._executor.submit(self._execute_callback, callback, event)
    
    def _execute_callback(self, callback: Callable, event: Event):
        """
        Execute callback with error handling
        
        Args:
            callback: Callback function to execute
            event: Event to pass to callback
        """
        try:
            callback(event)
        except Exception as e:
            print(f"Error in event subscriber callback: {e}")
    
    def subscribe(self, topic: str, callback: Callable):
        """
        Subscribe to events from a topic
        
        Args:
            topic: Topic name to subscribe to
            callback: Function to call when event is published
                     Signature: callback(event: Event) -> None
        """
        with self._lock:
            if topic not in self._subscribers:
                self._subscribers[topic] = []
            self._subscribers[topic].append(callback)
    
    def unsubscribe(self, topic: str, callback: Callable):
        """Unsubscribe from a topic"""
        with self._lock:
            if topic in self._subscribers and callback in self._subscribers[topic]:
                self._subscribers[topic].remove(callback)
    
    def get_events(self, topic: str) -> List[Event]:
        """Get all events for a topic (for debugging/monitoring)"""
        with self._lock:
            return self._topics.get(topic, []).copy()
    
    def clear_topic(self, topic: str):
        """Clear all events from a topic (for testing)"""
        with self._lock:
            if topic in self._topics:
                self._topics[topic] = []


# Global instance getter
def get_event_publisher() -> EventPublisher:
    """Get singleton instance of EventPublisher"""
    return EventPublisher()

