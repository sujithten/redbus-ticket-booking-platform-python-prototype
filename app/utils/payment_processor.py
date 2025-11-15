"""
Simple Payment Processor
Handles payment processing for bookings
"""

from typing import Dict, Optional
from uuid import UUID, uuid4
from datetime import datetime

from app.models.enums import PaymentStatus


class PaymentProcessor:
    """
    Simple Payment Processor
    In a real system, this would integrate with payment gateways
    """
    
    def __init__(self):
        self._payments: Dict[UUID, Dict] = {}  # payment_id -> payment details
    
    def process_payment(self, booking_id: UUID, amount: float, 
                      payment_method: str = "card", 
                      payment_details: Dict = None) -> Dict:
        """
        Process a payment
        
        Args:
            booking_id: Booking ID
            amount: Payment amount (not used in this design, but kept for interface)
            payment_method: Payment method (card, wallet, etc.)
            payment_details: Additional payment details
        
        Returns:
            Dict with payment_id, status, and transaction_id
        """
        payment_id = uuid4()
        
        # Simulate payment processing
        # In real system, this would call payment gateway API
        # For demo, we'll always succeed
        payment_status = PaymentStatus.SUCCESS
        
        payment_record = {
            "payment_id": payment_id,
            "booking_id": booking_id,
            "amount": amount,
            "payment_method": payment_method,
            "status": payment_status.value,
            "transaction_id": f"TXN{payment_id.hex[:12].upper()}",
            "processed_at": datetime.now().isoformat(),
            "payment_details": payment_details or {}
        }
        
        self._payments[payment_id] = payment_record
        
        return {
            "payment_id": str(payment_id),
            "status": payment_status.value,
            "transaction_id": payment_record["transaction_id"]
        }
    
    def get_payment(self, payment_id: UUID) -> Optional[Dict]:
        """Get payment details by payment ID"""
        return self._payments.get(payment_id)
    
    def refund_payment(self, payment_id: UUID) -> Dict:
        """
        Process a refund
        
        Args:
            payment_id: Payment ID to refund
        
        Returns:
            Dict with refund status
        """
        payment = self._payments.get(payment_id)
        if not payment:
            return {
                "status": "failed",
                "error": "Payment not found"
            }
        
        # Simulate refund processing
        refund_id = uuid4()
        
        return {
            "refund_id": str(refund_id),
            "payment_id": str(payment_id),
            "status": "success",
            "refunded_at": datetime.now().isoformat()
        }


# Global instance
_payment_processor = PaymentProcessor()


def get_payment_processor() -> PaymentProcessor:
    """Get global payment processor instance"""
    return _payment_processor

