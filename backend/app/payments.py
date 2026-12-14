import hmac, hashlib
import razorpay
from .config import settings

def client():
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        return None
    return razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))

def create_order(amount_rupees: int, receipt: str):
    c = client()
    if c is None:
        raise RuntimeError("Razorpay is not configured. Add test/live API keys.")
    return c.order.create({"amount": amount_rupees * 100, "currency": "INR", "receipt": receipt})

def verify_checkout(order_id: str, payment_id: str, signature: str):
    msg = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(settings.razorpay_key_secret.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def verify_webhook(body: bytes, signature: str):
    if not settings.razorpay_webhook_secret:
        return False
    expected = hmac.new(settings.razorpay_webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
