from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Booking, Destination, WinterTrekOffer
from app.pricing import MIN_PRICE_PER_PERSON
from app.config import settings
from app.security import create_token
from app.schemas import DestinationCreate


@pytest.fixture
def client_and_sessions():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = test_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app), test_sessions
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def add_destination(
    sessions,
    price,
    image_url="",
    image_credit="",
    image_license="",
    image_source_url="",
    image_license_url="",
):
    with sessions() as db:
        destination = Destination(
            name="Test destination",
            district="Test district",
            active=True,
            verified=True,
            price_per_person=price,
            image_url=image_url,
            image_credit=image_credit,
            image_license=image_license,
            image_source_url=image_source_url,
            image_license_url=image_license_url,
        )
        db.add(destination)
        db.commit()
        return destination.id


def booking_payload(destination_id):
    return {
        "destination_id": destination_id,
        "customer_name": "Test Customer",
        "email": "customer@example.com",
        "phone": "1234567890",
        "travel_date": (date.today() + timedelta(days=1)).isoformat(),
        "adults": 1,
        "children": 0,
    }


def test_booking_rejects_rates_below_minimum(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON - 1)

    response = client.post("/api/bookings", json=booking_payload(destination_id))

    assert response.status_code == 400
    assert response.json()["detail"] == f"Price must be at least {MIN_PRICE_PER_PERSON} per person"


def test_booking_accepts_minimum_rate(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)

    response = client.post("/api/bookings", json=booking_payload(destination_id))

    assert response.status_code == 200
    assert response.json()["trip_amount"] == MIN_PRICE_PER_PERSON
    assert response.json()["pickup_total"] == 0
    assert response.json()["total_amount"] == MIN_PRICE_PER_PERSON


def test_booking_saves_accommodation_type_and_requirements(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        stay_type="homestay",
        stay_requirements="Family room, budget up to 3000 per night",
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["stay_type"] == "homestay"
    assert response.json()["stay_requirements"] == payload["stay_requirements"]
    lookup = client.get(
        f"/api/bookings/lookup/{response.json()['reference']}",
        params={"email": payload["email"]},
    )
    assert lookup.status_code == 200
    assert lookup.json()["stay_type"] == "homestay"
    assert lookup.json()["stay_requirements"] == payload["stay_requirements"]


def test_booking_validation_error_contains_structured_detail(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload["adults"] = 31

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    assert response.json()["detail"][0]["msg"]


def test_same_district_package_gets_twenty_percent_discount_after_three_stops(client_and_sessions):
    client, sessions = client_and_sessions
    with sessions() as db:
        destinations = [
            Destination(
                name=f"Package stop {index}",
                district="Dehradun",
                division="Garhwal",
                subarea=f"Package stop {index}",
                active=True,
                verified=True,
                price_per_person=MIN_PRICE_PER_PERSON,
            )
            for index in range(4)
        ]
        db.add_all(destinations)
        db.commit()
        destination_ids = [destination.id for destination in destinations]

    payload = booking_payload(destination_ids[0])
    payload["destination_ids"] = destination_ids
    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["trip_amount"] == MIN_PRICE_PER_PERSON * 4
    assert response.json()["discount_amount"] == MIN_PRICE_PER_PERSON * 4 // 5
    assert response.json()["discount_percent"] == 20
    assert response.json()["total_amount"] == MIN_PRICE_PER_PERSON * 4 * 4 // 5
    assert response.json()["destinations"] == [f"Package stop {index}" for index in range(4)]
    garhwal_catalogue = client.get("/api/destinations?division=Garhwal").json()
    assert all(item["division"] == "Garhwal" for item in garhwal_catalogue)
    assert any(item["subarea"] == "Package stop 0" for item in garhwal_catalogue)
    token = create_token(settings.admin_name)
    admin_rows = client.get(
        "/api/admin/bookings",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    row = next(item for item in admin_rows if item["reference"] == response.json()["reference"])
    assert row["discount_amount"] == response.json()["discount_amount"]
    assert row["destinations"] == response.json()["destinations"]


def test_three_stop_package_does_not_get_discount(client_and_sessions):
    client, sessions = client_and_sessions
    with sessions() as db:
        destinations = [
            Destination(
                name=f"Three-stop location {index}",
                district="Dehradun",
                active=True,
                verified=True,
                price_per_person=MIN_PRICE_PER_PERSON,
            )
            for index in range(3)
        ]
        db.add_all(destinations)
        db.commit()
        destination_ids = [destination.id for destination in destinations]
    payload = booking_payload(destination_ids[0])
    payload["destination_ids"] = destination_ids

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["discount_amount"] == 0
    assert response.json()["discount_percent"] == 0
    assert response.json()["total_amount"] == MIN_PRICE_PER_PERSON * 3


def test_multi_stop_package_must_stay_in_one_district(client_and_sessions):
    client, sessions = client_and_sessions
    first_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    with sessions() as db:
        second = Destination(
            name="Different district",
            district="Nainital",
            active=True,
            verified=True,
            price_per_person=MIN_PRICE_PER_PERSON,
        )
        db.add(second)
        db.commit()
        second_id = second.id
    payload = booking_payload(first_id)
    payload["destination_ids"] = [first_id, second_id]

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 400
    assert response.json()["detail"] == "Multi-stop packages must stay within one district"


def test_whatsapp_updates_require_a_number(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload["whatsapp_updates"] = True

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 422


def test_whatsapp_updates_accept_an_international_number(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(whatsapp_updates=True, whatsapp_number="+91 12345 67890")

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    token = create_token(settings.admin_name)
    rows = client.get(
        "/api/admin/bookings",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    row = next(item for item in rows if item["reference"] == response.json()["reference"])
    assert row["whatsapp_number"] == "+91 12345 67890"
    assert row["whatsapp_updates"] is True


def test_winter_offer_uses_seasonal_price_and_adds_five_percent_gst(client_and_sessions):
    client, sessions = client_and_sessions
    today = date.today()
    with sessions() as db:
        destination = Destination(
            name="Nag Tibba Trek",
            district="Tehri Garhwal",
            category="trekking",
            price_per_person=0,
            active=False,
            verified=False,
        )
        db.add(destination)
        db.flush()
        offer = WinterTrekOffer(
            slug="nag-tibba-winter-test",
            destination_id=destination.id,
            season_label="2026-27",
            duration_days=2,
            nights=1,
            altitude_ft=9910,
            distance_km=18,
            difficulty="Easy",
            best_months="January, November",
            pickup_from="Dehradun",
            group_size=10,
            best_for="A short weekend trek",
            price_per_person=2500,
            reference_price_per_person=3000,
            detail_path="/winter-treks/nag-tibba-winter-test",
            season_start=today,
            season_end=today + timedelta(days=10),
            active=True,
        )
        db.add(offer)
        db.commit()
        destination_id = destination.id
        offer_id = offer.id

    payload = booking_payload(destination_id)
    payload.update(winter_trek_offer_id=offer_id, travel_date=(today + timedelta(days=1)).isoformat(), adults=3)

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["trip_rate_per_person"] == 2500
    assert response.json()["trip_amount"] == 7500
    assert response.json()["gst_rate_percent"] == 5
    assert response.json()["gst_amount"] == 375
    assert response.json()["total_amount"] == 7875
    assert response.json()["winter_trek_name"] == "Nag Tibba Trek"
    catalog = client.get("/api/winter-treks")
    assert catalog.status_code == 200
    nag_tibba = next(item for item in catalog.json() if item["id"] == offer_id)
    assert nag_tibba["price_per_person"] == 2500
    assert nag_tibba["reference_price_per_person"] == 3000
    assert nag_tibba["district"] == "Tehri Garhwal"
    assert nag_tibba["detail_url"] == "/winter-treks/nag-tibba-winter-test"
    assert "source_url" not in nag_tibba
    assert nag_tibba["season_end"] == (today + timedelta(days=10)).isoformat()
    token = create_token(settings.admin_name)
    admin_rows = client.get(
        "/api/admin/bookings",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    admin_row = next(item for item in admin_rows if item["reference"] == response.json()["reference"])
    assert admin_row["winter_trek_name"] == "Nag Tibba Trek"
    assert admin_row["gst_amount"] == 375


def test_winter_offer_rejects_travel_dates_outside_its_season(client_and_sessions):
    client, sessions = client_and_sessions
    today = date.today()
    with sessions() as db:
        destination = Destination(
            name="Seasonal trek",
            district="Test district",
            category="trekking",
            price_per_person=0,
            active=False,
            verified=False,
        )
        db.add(destination)
        db.flush()
        offer = WinterTrekOffer(
            slug="seasonal-test",
            destination_id=destination.id,
            season_label="2026-27",
            duration_days=2,
            nights=1,
            altitude_ft=9000,
            distance_km=10,
            difficulty="Easy",
            best_months="January",
            pickup_from="Dehradun",
            group_size=10,
            best_for="Test route",
            price_per_person=2500,
            reference_price_per_person=3000,
            detail_path="/winter-treks/seasonal-test",
            season_start=today + timedelta(days=2),
            season_end=today + timedelta(days=5),
            active=True,
        )
        db.add(offer)
        db.commit()
        destination_id = destination.id
        offer_id = offer.id

    payload = booking_payload(destination_id)
    payload.update(winter_trek_offer_id=offer_id, travel_date=(today + timedelta(days=1)).isoformat())

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 400
    assert "Winter trek travel dates" in response.json()["detail"]


def test_seven_seater_rate_is_included_in_booking_total(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        vehicle_required=True,
        vehicle_arrangement="company",
        vehicle_type="7_seater",
        vehicle_model="Toyota Innova",
        vehicle_rate_per_person=1100,
        children=1,
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["trip_amount"] == 2 * MIN_PRICE_PER_PERSON
    assert response.json()["pickup_total"] == 2 * 1100
    assert response.json()["total_amount"] == 2 * (MIN_PRICE_PER_PERSON + 1100)


def test_return_trip_doubles_transport_only(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        vehicle_required=True,
        vehicle_arrangement="company",
        vehicle_type="5_seater",
        vehicle_model="Maruti Dzire",
        vehicle_rate_per_person=900,
        return_trip=True,
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["trip_amount"] == MIN_PRICE_PER_PERSON
    assert response.json()["pickup_total"] == 1800
    assert response.json()["total_amount"] == MIN_PRICE_PER_PERSON + 1800


@pytest.mark.parametrize(
    ("passengers", "vehicle_type"),
    [(4, "5_seater"), (6, "7_seater"), (9, "10_seater"), (15, "16_seater")],
)
def test_vehicle_capacity_tiers_accept_maximum_passengers(client_and_sessions, passengers, vehicle_type):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        adults=passengers,
        vehicle_required=True,
        vehicle_arrangement="company",
        vehicle_type=vehicle_type,
        vehicle_model={
            "5_seater": "Maruti Dzire",
            "7_seater": "Toyota Innova",
            "10_seater": "Force Traveller (10-seater)",
            "16_seater": "Force Traveller (16-seater)",
        }[vehicle_type],
        vehicle_rate_per_person={"5_seater": 900, "7_seater": 1100, "10_seater": 1500, "16_seater": 1500}[vehicle_type],
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200


def test_vehicle_capacity_tier_rejects_too_many_passengers(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        adults=5,
        vehicle_required=True,
        vehicle_arrangement="company",
        vehicle_type="5_seater",
        vehicle_model="Maruti Dzire",
        vehicle_rate_per_person=900,
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 422


def test_vehicle_model_must_match_selected_vehicle_size(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        vehicle_required=True,
        vehicle_arrangement="company",
        vehicle_type="5_seater",
        vehicle_model="Toyota Innova",
        vehicle_rate_per_person=900,
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 422


def test_self_arranged_vehicle_has_no_transport_charge(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        vehicle_required=True,
        vehicle_arrangement="self_arranged",
        vehicle_type="7_seater",
        vehicle_model="Maruti Ertiga",
        vehicle_rate_per_person=0,
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 200
    assert response.json()["vehicle_arrangement"] == "self_arranged"
    assert response.json()["pickup_total"] == 0


def test_vehicle_rate_must_match_selected_vehicle(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        vehicle_required=True,
        vehicle_arrangement="company",
        vehicle_type="5_seater",
        vehicle_model="Maruti Dzire",
        vehicle_rate_per_person=1150,
    )

    response = client.post("/api/bookings", json=payload)

    assert response.status_code == 422


def test_admin_bookings_include_client_pickup_and_fare_details(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    payload = booking_payload(destination_id)
    payload.update(
        vehicle_required=True,
        vehicle_arrangement="company",
        pickup_location="Gurugram",
        vehicle_type="7_seater",
        vehicle_model="Toyota Innova",
        vehicle_rate_per_person=1100,
    )
    created = client.post("/api/bookings", json=payload).json()
    token = create_token(settings.admin_name)

    response = client.get("/api/admin/bookings", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    row = next(item for item in response.json() if item["reference"] == created["reference"])
    assert row["customer_name"] == "Test Customer"
    assert row["email"] == "customer@example.com"
    assert row["pickup_location"] == "Gurugram"
    assert row["vehicle_type"] == "7_seater"
    assert row["vehicle_model"] == "Toyota Innova"
    assert row["vehicle_rate_per_person"] == 1100
    assert row["pickup_total"] == 1100
    assert row["gst_amount"] == 0
    assert row["winter_trek_name"] == ""
    assert row["total_amount"] == MIN_PRICE_PER_PERSON + 1100


def test_manual_upi_reference_requires_admin_verification(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    created = client.post("/api/bookings", json=booking_payload(destination_id)).json()
    submission = {
        "reference": created["reference"],
        "email": "customer@example.com",
        "transaction_reference": "  123456789012  ",
        "payment_type": "advance",
    }

    wrong_email = client.post(
        "/api/payments/manual-upi-submit",
        json={**submission, "email": "other@example.com"},
    )
    assert wrong_email.status_code == 404

    response = client.post("/api/payments/manual-upi-submit", json=submission)
    assert response.status_code == 200
    assert response.json()["payment_status"] == "verification_pending"
    assert response.json()["payment_amount"] == created["advance_amount"]
    assert response.json()["payment_reference"] == f"PAY-{created['reference']}-ADVANCE"

    token = create_token(settings.admin_name)
    headers = {"Authorization": f"Bearer {token}"}
    pending_row = next(
        item
        for item in client.get("/api/admin/bookings", headers=headers).json()
        if item["reference"] == created["reference"]
    )
    assert pending_row["upi_transaction_reference"] == "123456789012"
    assert pending_row["upi_payment_type"] == "advance"
    assert pending_row["upi_payment_amount"] == created["advance_amount"]
    assert pending_row["upi_payment_reference"] == f"PAY-{created['reference']}-ADVANCE"
    assert pending_row["paid_amount"] == 0
    assert pending_row["payment_status"] == "verification_pending"
    assert pending_row["booking_status"] == "awaiting_payment"

    verified = client.post(
        f"/api/admin/bookings/{created['reference']}/verify-upi",
        headers=headers,
    )
    assert verified.status_code == 200
    assert verified.json()["payment_status"] == "partially_paid"
    assert verified.json()["booking_status"] == "confirmed"
    assert verified.json()["paid_amount"] == created["advance_amount"]
    assert verified.json()["balance_amount"] == created["balance_amount"]


def test_manual_upi_full_payment_records_total_and_clears_balance(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    created = client.post("/api/bookings", json=booking_payload(destination_id)).json()
    submission = {
        "reference": created["reference"],
        "email": "customer@example.com",
        "transaction_reference": "FULLUTR123456",
        "payment_type": "full",
    }

    response = client.post("/api/payments/manual-upi-submit", json=submission)

    assert response.status_code == 200
    assert response.json()["payment_amount"] == created["total_amount"]
    assert response.json()["payment_reference"] == f"PAY-{created['reference']}-FULL"
    token = create_token(settings.admin_name)
    verified = client.post(
        f"/api/admin/bookings/{created['reference']}/verify-upi",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert verified.status_code == 200
    assert verified.json()["payment_status"] == "paid"
    assert verified.json()["paid_amount"] == created["total_amount"]
    assert verified.json()["balance_amount"] == 0


def test_verified_upi_payment_triggers_booking_update_notification(client_and_sessions, monkeypatch):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    created = client.post("/api/bookings", json=booking_payload(destination_id)).json()
    updates = []
    monkeypatch.setattr(
        "app.main.notify_booking_update",
        lambda booking, update: updates.append((booking.reference, update)),
    )
    client.post(
        "/api/payments/manual-upi-submit",
        json={
            "reference": created["reference"],
            "email": "customer@example.com",
            "transaction_reference": "NOTIFYUTR123",
            "payment_type": "advance",
        },
    )

    verified = client.post(
        f"/api/admin/bookings/{created['reference']}/verify-upi",
        headers={"Authorization": f"Bearer {create_token(settings.admin_name)}"},
    )

    assert verified.status_code == 200
    assert len(updates) == 1
    assert updates[0][0] == created["reference"]
    assert "Payment received" in updates[0][1]


def test_razorpay_verification_is_idempotent_for_the_same_payment(client_and_sessions, monkeypatch):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    created = client.post("/api/bookings", json=booking_payload(destination_id)).json()
    with sessions() as db:
        booking = db.query(Booking).filter_by(reference=created["reference"]).first()
        booking.razorpay_order_id = "order_test"
        db.commit()
    updates = []
    monkeypatch.setattr("app.main.verify_checkout", lambda *args: True)
    monkeypatch.setattr(
        "app.main.notify_booking_update",
        lambda booking, update: updates.append(booking.reference),
    )
    payment = {
        "reference": created["reference"],
        "razorpay_order_id": "order_test",
        "razorpay_payment_id": "payment_test",
        "razorpay_signature": "test_signature",
    }

    first = client.post("/api/payments/verify", json=payment)
    second = client.post("/api/payments/verify", json=payment)

    assert first.status_code == second.status_code == 200
    assert first.json()["balance_amount"] == created["balance_amount"]
    assert second.json()["balance_amount"] == created["balance_amount"]
    assert updates == [created["reference"]]


def test_admin_destinations_include_trip_catalogue_records(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(sessions, MIN_PRICE_PER_PERSON)
    token = create_token(settings.admin_name)

    response = client.get("/api/admin/destinations", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    row = next(item for item in response.json() if item["id"] == destination_id)
    assert row["name"] == "Test destination"
    assert row["district"] == "Test district"
    assert row["price_per_person"] == MIN_PRICE_PER_PERSON
    assert row["active"] is True
    assert row["verified"] is True


def test_public_destination_includes_photo_credit_and_source(client_and_sessions):
    client, sessions = client_and_sessions
    destination_id = add_destination(
        sessions,
        MIN_PRICE_PER_PERSON,
        image_url="https://images.example.com/location.jpg",
        image_credit="Photographer",
        image_license="CC BY-SA 4.0",
        image_source_url="https://commons.wikimedia.org/wiki/File:Location.jpg",
        image_license_url="https://creativecommons.org/licenses/by-sa/4.0/",
    )

    response = client.get("/api/destinations")

    assert response.status_code == 200
    row = next(item for item in response.json() if item["id"] == destination_id)
    assert row["image_url"] == "https://images.example.com/location.jpg"
    assert row["image_credit"] == "Photographer"
    assert row["image_license"] == "CC BY-SA 4.0"
    assert row["image_source_url"] == "https://commons.wikimedia.org/wiki/File:Location.jpg"
    assert row["image_license_url"] == "https://creativecommons.org/licenses/by-sa/4.0/"


def test_admin_login_accepts_admin_name_and_password(client_and_sessions, monkeypatch):
    client, _ = client_and_sessions
    monkeypatch.setattr(settings, "admin_name", "admin")
    monkeypatch.setattr(settings, "admin_password", "admin")

    response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})

    assert response.status_code == 200
    token = response.json()["access_token"]
    summary = client.get("/api/admin/summary", headers={"Authorization": f"Bearer {token}"})
    assert summary.status_code == 200


def test_active_verified_destinations_require_minimum_rate():
    with pytest.raises(ValidationError):
        DestinationCreate(
            name="Underpriced destination",
            price_per_person=MIN_PRICE_PER_PERSON - 1,
            active=True,
            verified=True,
        )

    draft = DestinationCreate(name="Draft destination", price_per_person=0)
    assert draft.price_per_person == 0
