from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from .database import Base, engine, get_db
from .migrations import migrate_booking_fields_and_trip_rates
from . import models, schemas
from .config import settings
from .security import create_token, require_admin
from .payments import create_order, verify_checkout, verify_webhook
from .pricing import MIN_PRICE_PER_PERSON
from .notifications import notify_booking_update
import secrets, string, json
from datetime import date

Base.metadata.create_all(bind=engine)
migrate_booking_fields_and_trip_rates()
app = FastAPI(title="Explore Uttarakhand API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/config")
def public_config():
    return {"razorpay_key_id": settings.razorpay_key_id, "advance_percent": settings.advance_percent,
            "support_phone": settings.support_phone, "support_whatsapp": settings.support_whatsapp, "support_email": settings.support_email,
            "email_notifications_enabled": bool(settings.smtp_host and settings.mail_from),
            "whatsapp_notifications_enabled": bool(settings.whatsapp_access_token and settings.whatsapp_phone_number_id)}

def record_booking_payment(booking: models.Booking, amount: int) -> None:
    outstanding = booking.total_amount - booking.paid_amount
    if amount <= 0 or amount > outstanding:
        raise HTTPException(400, "Payment amount does not match the outstanding balance")
    booking.paid_amount += amount
    booking.balance_amount = booking.total_amount - booking.paid_amount
    booking.payment_status = "paid" if booking.balance_amount == 0 else "partially_paid"
    booking.booking_status = "confirmed"

@app.get("/api/winter-treks")
def winter_trek_offers(db: Session = Depends(get_db)):
    offers = (
        db.query(models.WinterTrekOffer)
        .filter(models.WinterTrekOffer.active == True)
        .filter(models.WinterTrekOffer.season_end >= date.today())
        .order_by(models.WinterTrekOffer.id)
        .all()
    )
    return [
        {
            "id": offer.id,
            "slug": offer.slug,
            "destination_id": offer.destination_id,
            "name": offer.destination.name,
            "district": offer.destination.district,
            "season_label": offer.season_label,
            "duration_days": offer.duration_days,
            "nights": offer.nights,
            "altitude_ft": offer.altitude_ft,
            "distance_km": offer.distance_km,
            "difficulty": offer.difficulty,
            "best_months": offer.best_months,
            "pickup_from": offer.pickup_from,
            "group_size": offer.group_size,
            "best_for": offer.best_for,
            "price_per_person": offer.price_per_person,
            "reference_price_per_person": offer.reference_price_per_person,
            "detail_url": offer.detail_path,
            "season_start": offer.season_start.isoformat(),
            "season_end": offer.season_end.isoformat(),
        }
        for offer in offers
    ]

@app.get("/api/destinations")
def destinations(category: str | None = None, division: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    query = db.query(models.Destination).filter(models.Destination.active == True, models.Destination.verified == True)
    if category: query = query.filter(models.Destination.category == category)
    if division: query = query.filter(models.Destination.division == division)
    if q: query = query.filter(models.Destination.name.ilike(f"%{q}%"))
    return query.order_by(models.Destination.name).all()

@app.get("/api/destinations/{destination_id}")
def destination_detail(destination_id: int, db: Session = Depends(get_db)):
    item = db.get(models.Destination, destination_id)
    if not item or not item.active or not item.verified: raise HTTPException(404, "Destination not found")
    return item

@app.post("/api/bookings")
def create_booking(payload: schemas.BookingCreate, db: Session = Depends(get_db)):
    destination_ids = payload.destination_ids or [payload.destination_id]
    if destination_ids[0] != payload.destination_id:
        raise HTTPException(400, "The primary destination must be the first package stop")
    selected_destinations = [
        db.get(models.Destination, destination_id) for destination_id in destination_ids
    ]
    if any(not destination for destination in selected_destinations):
        raise HTTPException(404, "Destination unavailable")
    destinations = [destination for destination in selected_destinations if destination is not None]
    dest = destinations[0]
    if payload.winter_trek_offer_id is None and any(
        not item.active or not item.verified for item in destinations
    ):
        raise HTTPException(404, "Destination unavailable")
    if any(item.district.casefold() != dest.district.casefold() for item in destinations):
        raise HTTPException(400, "Multi-stop packages must stay within one district")
    try:
        travel_day = date.fromisoformat(payload.travel_date)
    except ValueError:
        raise HTTPException(400, "Travel date must be a valid date")
    if travel_day < date.today():
        raise HTTPException(400, "Travel date must be in the future")

    winter_offer = None
    if payload.winter_trek_offer_id is not None:
        winter_offer = db.get(models.WinterTrekOffer, payload.winter_trek_offer_id)
        if not winter_offer or not winter_offer.active:
            raise HTTPException(404, "Winter trek offer unavailable")
        if winter_offer.destination_id != dest.id:
            raise HTTPException(400, "Winter trek offer does not match the selected destination")
        if not winter_offer.season_start <= travel_day <= winter_offer.season_end:
            raise HTTPException(
                400,
                f"Winter trek travel dates must be between {winter_offer.season_start} "
                f"and {winter_offer.season_end}",
            )
        price_per_person = winter_offer.price_per_person
    else:
        if not dest.active or not dest.verified:
            raise HTTPException(404, "Destination unavailable")
        if int(dest.price_per_person) < MIN_PRICE_PER_PERSON:
            raise HTTPException(400, f"Price must be at least {MIN_PRICE_PER_PERSON} per person")
        price_per_person = int(dest.price_per_person)

    members = payload.adults + payload.children
    if winter_offer:
        destinations = [dest]
        destination_ids = [dest.id]
        package_prices = [price_per_person]
    else:
        package_prices = []
        for item in destinations:
            if int(item.price_per_person) < MIN_PRICE_PER_PERSON:
                raise HTTPException(400, f"Price must be at least {MIN_PRICE_PER_PERSON} per person")
            package_prices.append(int(item.price_per_person))
    trip_amount = sum(package_prices) * members
    discount_amount = trip_amount * 20 // 100 if len(destinations) > 3 and not winter_offer else 0
    gst_amount = (trip_amount * 5 + 99) // 100 if winter_offer else 0
    if trip_amount <= 0: raise HTTPException(400, "This package is not currently bookable")
    pickup_total = payload.vehicle_rate_per_person * members
    if payload.return_trip:
        pickup_total *= 2
    total = trip_amount - discount_amount + gst_amount + pickup_total
    pct = max(20, min(30, settings.advance_percent))
    advance = (total * pct + 99) // 100
    ref = "EU" + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
    b = models.Booking(reference=ref, customer_name=payload.customer_name, email=payload.email, phone=payload.phone,
        whatsapp_number=payload.whatsapp_number.strip(), whatsapp_updates=payload.whatsapp_updates,
        destination_id=dest.id, winter_trek_offer_id=winter_offer.id if winter_offer else None,
        travel_date=payload.travel_date, adults=payload.adults, children=payload.children,
        stay_type=payload.stay_type, stay_requirements=payload.stay_requirements,
        hotel_preference=payload.hotel_preference, requirements=payload.requirements,
        vehicle_required=payload.vehicle_required, vehicle_arrangement=payload.vehicle_arrangement,
        pickup_location=payload.pickup_location, vehicle_type=payload.vehicle_type, vehicle_model=payload.vehicle_model,
        vehicle_rate_per_person=payload.vehicle_rate_per_person, trip_amount=trip_amount,
        gst_amount=gst_amount,
        return_trip=payload.return_trip, pickup_total=pickup_total, total_amount=total,
        discount_amount=discount_amount,
        advance_amount=advance, balance_amount=total-advance)
    db.add(b)
    db.flush()
    b.stops = [
        models.BookingStop(
            destination_id=item.id,
            position=index,
            destination_name=item.name,
            district=item.district,
            division=item.division,
            price_per_person=package_prices[index],
        )
        for index, item in enumerate(destinations)
    ]
    db.commit(); db.refresh(b)
    return {"reference": b.reference, "trip_amount": trip_amount, "discount_amount": discount_amount,
            "discount_percent": 20 if discount_amount else 0,
            "destinations": [item.name for item in destinations],
            "district": dest.district, "division": dest.division,
            "pickup_location": b.pickup_location,
            "vehicle_required": b.vehicle_required, "vehicle_arrangement": b.vehicle_arrangement,
            "vehicle_type": b.vehicle_type, "vehicle_model": b.vehicle_model,
            "vehicle_rate_per_person": b.vehicle_rate_per_person,
            "return_trip": b.return_trip, "pickup_total": pickup_total,
            "winter_trek_name": winter_offer.destination.name if winter_offer else "",
            "winter_season": winter_offer.season_label if winter_offer else "",
            "trip_rate_per_person": price_per_person, "gst_rate_percent": 5 if winter_offer else 0,
            "gst_amount": gst_amount, "total_amount": total,
            "stay_type": b.stay_type, "stay_requirements": b.stay_requirements,
            "advance_amount": advance, "balance_amount": total-advance, "paid_amount": b.paid_amount,
            "advance_percent": pct, "payment_status": b.payment_status}

@app.post("/api/payments/create-order")
def payment_order(data: dict, db: Session = Depends(get_db)):
    b = db.query(models.Booking).filter_by(reference=data.get("reference")).first()
    if not b: raise HTTPException(404, "Booking not found")
    if b.payment_status == "paid": raise HTTPException(409, "Booking already paid")
    try:
        order = create_order(b.advance_amount, b.reference)
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    b.razorpay_order_id = order["id"]; db.commit()
    return {"order_id": order["id"], "amount": order["amount"], "currency": order["currency"],
            "key_id": settings.razorpay_key_id, "booking_reference": b.reference,
            "customer": {"name": b.customer_name, "email": b.email, "contact": b.phone}}

@app.post("/api/payments/verify")
def payment_verify(data: dict, db: Session = Depends(get_db)):
    b = db.query(models.Booking).filter_by(reference=data.get("reference")).first()
    if not b: raise HTTPException(404, "Booking not found")
    if not b.razorpay_order_id or data.get("razorpay_order_id") != b.razorpay_order_id:
        raise HTTPException(400, "Order does not match booking")
    payment_id = str(data.get("razorpay_payment_id", ""))
    if not verify_checkout(b.razorpay_order_id, payment_id, str(data.get("razorpay_signature", ""))):
        raise HTTPException(400, "Payment signature verification failed")
    if b.razorpay_payment_id:
        if b.razorpay_payment_id == payment_id:
            return {"status": "confirmed", "reference": b.reference, "balance_amount": b.balance_amount}
        raise HTTPException(409, "A payment has already been recorded for this order")
    b.razorpay_payment_id = payment_id
    record_booking_payment(b, min(b.advance_amount, b.total_amount - b.paid_amount))
    db.commit()
    notify_booking_update(b, f"Payment received. Paid INR {b.paid_amount}; balance INR {b.balance_amount}.")
    return {"status": "confirmed", "reference": b.reference, "balance_amount": b.balance_amount}

@app.post("/api/payments/manual-upi-submit")
def manual_upi_submit(payload: schemas.ManualUpiPaymentSubmission, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter_by(reference=payload.reference).first()
    if not booking or booking.email.lower() != str(payload.email).lower():
        raise HTTPException(404, "Booking not found")
    if booking.payment_status == "paid":
        raise HTTPException(409, "Booking is already marked as paid")
    if booking.payment_status == "partially_paid":
        raise HTTPException(409, "An advance has already been verified; contact support to pay the remaining balance")
    if booking.payment_status == "verification_pending":
        if booking.upi_transaction_reference == payload.transaction_reference and booking.upi_payment_type == payload.payment_type:
            return {"reference": booking.reference, "payment_status": booking.payment_status,
                    "payment_reference": f"PAY-{booking.reference}-{payload.payment_type.upper()}",
                    "payment_amount": booking.upi_payment_amount}
        raise HTTPException(409, "A UPI payment is already awaiting verification")
    duplicate_reference = db.query(models.Booking).filter(
        models.Booking.upi_transaction_reference == payload.transaction_reference,
        models.Booking.id != booking.id,
    ).first()
    if duplicate_reference:
        raise HTTPException(409, "This UPI transaction reference was already submitted")
    outstanding = booking.total_amount - booking.paid_amount
    payment_amount = (
        outstanding if payload.payment_type == "full"
        else min(booking.advance_amount, outstanding)
    )
    if payment_amount <= 0:
        raise HTTPException(409, "There is no outstanding amount for this booking")
    booking.upi_transaction_reference = payload.transaction_reference
    booking.upi_payment_type = payload.payment_type
    booking.upi_payment_amount = payment_amount
    booking.payment_status = "verification_pending"
    db.commit()
    return {"reference": booking.reference, "payment_status": booking.payment_status,
            "payment_reference": f"PAY-{booking.reference}-{payload.payment_type.upper()}",
            "payment_amount": payment_amount}

@app.post("/api/payments/webhook")
async def payment_webhook(request: Request, x_razorpay_signature: str = Header(default=""), db: Session = Depends(get_db)):
    body = await request.body()
    if not verify_webhook(body, x_razorpay_signature): raise HTTPException(400, "Invalid webhook signature")
    event = json.loads(body)
    entity = event.get("payload", {}).get("payment", {}).get("entity", {})
    order_id = entity.get("order_id")
    b = db.query(models.Booking).filter_by(razorpay_order_id=order_id).first()
    if b and event.get("event") == "payment.captured":
        payment_id = entity.get("id", "")
        if payment_id and not b.razorpay_payment_id:
            b.razorpay_payment_id = payment_id
            record_booking_payment(b, int(entity.get("amount", 0)) // 100)
            db.commit()
            notify_booking_update(b, f"Payment received. Paid INR {b.paid_amount}; balance INR {b.balance_amount}.")
    elif b and event.get("event") == "payment.failed" and b.payment_status == "pending":
        b.payment_status = "failed"; db.commit()
        notify_booking_update(b, "The payment attempt failed. Please retry the payment or contact support.")
    return {"received": True}

@app.get("/api/bookings/lookup/{reference}")
def booking_lookup(reference: str, email: str, db: Session = Depends(get_db)):
    b = db.query(models.Booking).filter_by(reference=reference, email=email.lower()).first()
    if not b: raise HTTPException(404, "Booking not found")
    return {"reference": b.reference, "destination": b.destination.name,
            "destinations": [stop.destination_name for stop in b.stops] or [b.destination.name],
            "district": b.destination.district, "division": b.destination.division,
            "winter_trek_name": b.winter_trek_offer.destination.name if b.winter_trek_offer else "",
            "winter_season": b.winter_trek_offer.season_label if b.winter_trek_offer else "",
            "gst_amount": b.gst_amount, "travel_date": b.travel_date,
            "pickup_location": b.pickup_location, "vehicle_required": b.vehicle_required,
            "vehicle_arrangement": b.vehicle_arrangement, "vehicle_type": b.vehicle_type,
            "vehicle_model": b.vehicle_model,
            "vehicle_rate_per_person": b.vehicle_rate_per_person, "trip_amount": b.trip_amount,
            "return_trip": b.return_trip, "pickup_total": b.pickup_total,
            "booking_status": b.booking_status, "payment_status": b.payment_status, "total_amount": b.total_amount,
            "discount_amount": b.discount_amount,
            "stay_type": b.stay_type, "stay_requirements": b.stay_requirements,
            "advance_amount": b.advance_amount, "balance_amount": b.balance_amount}

@app.post("/api/support")
def create_ticket(payload: schemas.TicketCreate, db: Session = Depends(get_db)):
    t = models.SupportTicket(**payload.model_dump()); db.add(t); db.commit(); db.refresh(t)
    return {"ticket_id": t.id, "status": t.status}

@app.post("/api/auth/login")
def login(data: dict):
    import hmac
    username = str(data.get("username", data.get("email", ""))).strip()
    if username.lower() != settings.admin_name.lower() or not hmac.compare_digest(str(data.get("password","")), settings.admin_password):
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": create_token(settings.admin_name), "token_type": "bearer"}

@app.get("/api/admin/summary")
def admin_summary(db: Session = Depends(get_db), _: str = Depends(require_admin)):
    received_payments = db.query(models.Booking).filter(
        models.Booking.payment_status.in_(("paid", "partially_paid"))
    )
    return {"bookings": db.query(models.Booking).count(), "paid_bookings": received_payments.count(),
            "revenue": db.query(func.coalesce(func.sum(models.Booking.paid_amount),0)).filter(
                models.Booking.payment_status.in_(("paid", "partially_paid"))
            ).scalar(),
            "open_tickets": db.query(models.SupportTicket).filter_by(status="open").count()}

@app.get("/api/admin/bookings")
def admin_bookings(db: Session = Depends(get_db), _: str = Depends(require_admin)):
    rows = db.query(models.Booking).order_by(models.Booking.created_at.desc()).limit(500).all()
    return [{"reference":b.reference,"customer_name":b.customer_name,"email":b.email,"phone":b.phone,
             "destination":b.destination.name,
             "destinations":[stop.destination_name for stop in b.stops] or [b.destination.name],
             "district":b.destination.district,"division":b.destination.division,
             "winter_trek_name":b.winter_trek_offer.destination.name if b.winter_trek_offer else "",
             "winter_season":b.winter_trek_offer.season_label if b.winter_trek_offer else "",
             "travel_date":b.travel_date,"members":b.adults+b.children,
             "vehicle_required":b.vehicle_required,"vehicle_arrangement":b.vehicle_arrangement,
             "pickup_location":b.pickup_location,"vehicle_type":b.vehicle_type,"vehicle_model":b.vehicle_model,
             "vehicle_rate_per_person":b.vehicle_rate_per_person,"return_trip":b.return_trip,
             "trip_amount":b.trip_amount,"gst_amount":b.gst_amount,"pickup_total":b.pickup_total,
             "total_amount":b.total_amount,"discount_amount":b.discount_amount,
             "stay_type":b.stay_type,"stay_requirements":b.stay_requirements,
             "advance_amount":b.advance_amount,"paid_amount":b.paid_amount,
             "balance_amount":b.balance_amount,
             "payment_status":b.payment_status,"upi_transaction_reference":b.upi_transaction_reference,
             "upi_payment_type":b.upi_payment_type,"upi_payment_amount":b.upi_payment_amount,
             "upi_payment_reference":(
                 f"PAY-{b.reference}-{b.upi_payment_type.upper()}" if b.upi_payment_type else ""
             ),
             "whatsapp_number":b.whatsapp_number,"whatsapp_updates":b.whatsapp_updates,
             "booking_status":b.booking_status,"requirements":b.requirements} for b in rows]

@app.post("/api/admin/bookings/{reference}/verify-upi")
def verify_manual_upi_payment(reference: str, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    booking = db.query(models.Booking).filter_by(reference=reference).first()
    if not booking:
        raise HTTPException(404, "Booking not found")
    if booking.payment_status != "verification_pending" or not booking.upi_transaction_reference:
        raise HTTPException(409, "No UPI payment is awaiting verification")
    payment_amount = booking.upi_payment_amount or min(booking.advance_amount, booking.total_amount - booking.paid_amount)
    record_booking_payment(booking, payment_amount)
    db.commit()
    notify_booking_update(
        booking,
        f"Payment received. Paid INR {booking.paid_amount}; balance INR {booking.balance_amount}.",
    )
    return {"reference": booking.reference, "payment_status": booking.payment_status,
            "booking_status": booking.booking_status, "paid_amount": booking.paid_amount,
            "balance_amount": booking.balance_amount}

@app.patch("/api/admin/bookings/{reference}")
def update_booking(reference: str, data: dict, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    b = db.query(models.Booking).filter_by(reference=reference).first()
    if not b: raise HTTPException(404, "Booking not found")
    old_status = b.booking_status
    if data.get("booking_status") in {"confirmed","cancelled","completed"}: b.booking_status = data["booking_status"]
    db.commit()
    if b.booking_status != old_status:
        notify_booking_update(b, f"Your tour status changed to {b.booking_status}.")
    return {"ok": True}

@app.get("/api/admin/destinations")
def admin_destinations(db: Session = Depends(get_db), _: str = Depends(require_admin)):
    return db.query(models.Destination).order_by(models.Destination.id).all()

@app.post("/api/admin/destinations")
def admin_add_destination(payload: schemas.DestinationCreate, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    d=models.Destination(**payload.model_dump()); db.add(d); db.commit(); db.refresh(d); return d

@app.patch("/api/admin/destinations/{destination_id}")
def admin_update_destination(destination_id: int, payload: schemas.DestinationCreate, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    d=db.get(models.Destination,destination_id)
    if not d: raise HTTPException(404,"Destination not found")
    for k,v in payload.model_dump().items(): setattr(d,k,v)
    db.commit(); db.refresh(d); return d
