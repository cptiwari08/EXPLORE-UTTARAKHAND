import logging
import re
import smtplib
from email.message import EmailMessage

import httpx

from .config import settings
from .models import Booking

logger = logging.getLogger(__name__)


def notify_booking_update(booking: Booking, update: str) -> None:
    destinations = ", ".join(stop.destination_name for stop in booking.stops)
    if not destinations:
        destinations = booking.destination.name
    details = (
        f"Hello {booking.customer_name},\n\n"
        f"Update for booking {booking.reference}: {update}\n"
        f"Your itinerary: {destinations}\n"
        f"Travel date: {booking.travel_date}\n"
        f"Booking status: {booking.booking_status}\n"
        f"Payment status: {booking.payment_status}\n"
        f"Accommodation: {booking.stay_type}; requirements: {booking.stay_requirements or 'none specified'}\n"
        f"Package discount: INR {booking.discount_amount}\n"
        f"Total: INR {booking.total_amount}; paid: INR {booking.paid_amount}; "
        f"balance: INR {booking.balance_amount}.\n\n"
        "Reply to this email or contact our support team if you need help."
    )
    _send_email(booking, update, details)
    if booking.whatsapp_updates:
        _send_whatsapp(booking, update, destinations)


def _send_email(booking: Booking, update: str, details: str) -> None:
    if not settings.smtp_host or not settings.mail_from:
        logger.info("Booking email notification is not configured for %s", booking.reference)
        return
    message = EmailMessage()
    message["Subject"] = f"Booking {booking.reference}: {update}"
    message["From"] = settings.mail_from
    message["To"] = booking.email
    message.set_content(details)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not send booking email notification for %s", booking.reference)


def _send_whatsapp(booking: Booking, update: str, destinations: str) -> None:
    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        logger.info("WhatsApp booking notification is not configured for %s", booking.reference)
        return
    recipient = re.sub(r"\D", "", booking.whatsapp_number)
    if not 8 <= len(recipient) <= 15:
        logger.warning("Invalid WhatsApp number for booking %s; notification was not sent", booking.reference)
        return
    url = (
        f"https://graph.facebook.com/{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}/messages"
    )
    payload = {
        "messaging_product": "whatsapp",
        "to": recipient,
        "type": "template",
        "template": {
            "name": settings.whatsapp_template_name,
            "language": {"code": settings.whatsapp_template_language},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": booking.customer_name},
                        {"type": "text", "text": booking.reference},
                        {"type": "text", "text": update},
                        {"type": "text", "text": destinations},
                        {"type": "text", "text": booking.travel_date},
                    ],
                }
            ],
        },
    }
    try:
        response = httpx.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {settings.whatsapp_access_token}"},
            timeout=15,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        logger.exception("Could not send WhatsApp booking notification for %s", booking.reference)
