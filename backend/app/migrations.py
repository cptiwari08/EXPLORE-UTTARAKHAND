from sqlalchemy import inspect, text

from .database import engine
from .market_reference import ADDITIONAL_MARKET_TRIPS, MARKET_REFERENCE_TRIPS
from .pricing import (
    LEGACY_MIN_PRICE_PER_PERSON,
    LEGACY_TRIP_DISCOUNT_PER_PERSON,
    MARKET_DISCOUNT_PER_PERSON,
)
from .winter_treks import WINTER_TREKS_2026_27


def migrate_booking_fields_and_trip_rates() -> None:
    additions = {
        "vehicle_required": "BOOLEAN NOT NULL DEFAULT FALSE",
        "vehicle_arrangement": "VARCHAR(20) NOT NULL DEFAULT 'none'",
        "pickup_location": "VARCHAR(40) NOT NULL DEFAULT 'Not specified'",
        "vehicle_type": "VARCHAR(20) NOT NULL DEFAULT 'none'",
        "vehicle_model": "VARCHAR(100) NOT NULL DEFAULT ''",
        "vehicle_rate_per_person": "INTEGER NOT NULL DEFAULT 0",
        "return_trip": "BOOLEAN NOT NULL DEFAULT FALSE",
        "trip_amount": "INTEGER NOT NULL DEFAULT 0",
        "winter_trek_offer_id": "INTEGER",
        "gst_amount": "INTEGER NOT NULL DEFAULT 0",
        "pickup_total": "INTEGER NOT NULL DEFAULT 0",
        "upi_transaction_reference": "VARCHAR(100) NOT NULL DEFAULT ''",
        "upi_payment_type": "VARCHAR(20) NOT NULL DEFAULT ''",
        "upi_payment_amount": "INTEGER NOT NULL DEFAULT 0",
        "paid_amount": "INTEGER NOT NULL DEFAULT 0",
        "whatsapp_number": "VARCHAR(30) NOT NULL DEFAULT ''",
        "whatsapp_updates": "BOOLEAN NOT NULL DEFAULT FALSE",
        "discount_amount": "INTEGER NOT NULL DEFAULT 0",
        "stay_type": "VARCHAR(20) NOT NULL DEFAULT 'either'",
        "stay_requirements": "VARCHAR(500) NOT NULL DEFAULT ''",
    }

    with engine.begin() as connection:
        existing = {column["name"] for column in inspect(connection).get_columns("bookings")}
        trip_amount_is_new = "trip_amount" not in existing
        paid_amount_is_new = "paid_amount" not in existing
        for column, definition in additions.items():
            if column not in existing:
                connection.execute(text(f"ALTER TABLE bookings ADD COLUMN {column} {definition}"))
        if trip_amount_is_new:
            connection.execute(text("UPDATE bookings SET trip_amount = total_amount"))
        if paid_amount_is_new:
            connection.execute(
                text(
                    "UPDATE bookings SET "
                    "paid_amount = CASE WHEN payment_status = 'paid' THEN advance_amount ELSE 0 END, "
                    "balance_amount = CASE WHEN payment_status = 'paid' AND total_amount > advance_amount "
                    "THEN total_amount - advance_amount ELSE balance_amount END, "
                    "payment_status = CASE WHEN payment_status = 'paid' AND total_amount > advance_amount "
                    "THEN 'partially_paid' ELSE payment_status END"
                )
            )
        connection.execute(
            text(
                "UPDATE bookings SET upi_payment_type = 'advance', "
                "upi_payment_amount = advance_amount "
                "WHERE payment_status = 'verification_pending' "
                "AND upi_transaction_reference <> '' AND upi_payment_type = ''"
            )
        )
        connection.execute(text("UPDATE bookings SET vehicle_type = 'none' WHERE vehicle_type = 'Not requested'"))
        connection.execute(text("CREATE TABLE IF NOT EXISTS app_migrations (version VARCHAR(100) PRIMARY KEY)"))
        price_migration = "trip-prices-minus-200-per-person"
        already_discounted = connection.execute(
            text("SELECT 1 FROM app_migrations WHERE version = :version"),
            {"version": price_migration},
        ).first()
        has_bookable_destinations = connection.execute(
            text("SELECT 1 FROM destinations WHERE active = TRUE AND verified = TRUE LIMIT 1")
        ).first()
        if not already_discounted:
            if has_bookable_destinations:
                connection.execute(
                    text(
                        "UPDATE destinations SET price_per_person = "
                        "CASE WHEN price_per_person - :discount < :minimum "
                        "THEN :minimum ELSE price_per_person - :discount END "
                        "WHERE active = TRUE AND verified = TRUE"
                    ),
                    {
                        "discount": LEGACY_TRIP_DISCOUNT_PER_PERSON,
                        "minimum": LEGACY_MIN_PRICE_PER_PERSON,
                    },
                )
            connection.execute(
                text("INSERT INTO app_migrations (version) VALUES (:version)"),
                {"version": price_migration},
            )

        destination_additions = {
            "division": "VARCHAR(40) NOT NULL DEFAULT 'Unknown'",
            "subarea": "VARCHAR(120) NOT NULL DEFAULT ''",
            "market_price_per_person": "INTEGER",
            "reference_url": "VARCHAR(500) NOT NULL DEFAULT ''",
            "image_credit": "VARCHAR(300) NOT NULL DEFAULT ''",
            "image_license": "VARCHAR(80) NOT NULL DEFAULT ''",
            "image_source_url": "VARCHAR(500) NOT NULL DEFAULT ''",
            "image_license_url": "VARCHAR(500) NOT NULL DEFAULT ''",
        }
        existing_destinations = {
            column["name"] for column in inspect(connection).get_columns("destinations")
        }
        for column, definition in destination_additions.items():
            if column not in existing_destinations:
                connection.execute(
                    text(f"ALTER TABLE destinations ADD COLUMN {column} {definition}")
                )

        district_divisions = {
            "Almora": "Kumaon",
            "Bageshwar": "Kumaon",
            "Champawat": "Kumaon",
            "Nainital": "Kumaon",
            "Pithoragarh": "Kumaon",
            "Udham Singh Nagar": "Kumaon",
            "Dehradun": "Garhwal",
            "Haridwar": "Garhwal",
            "Pauri Garhwal": "Garhwal",
            "Rudraprayag": "Garhwal",
            "Tehri Garhwal": "Garhwal",
            "Uttarkashi": "Garhwal",
            "Chamoli": "Garhwal",
        }
        for district, division in district_divisions.items():
            connection.execute(
                text("UPDATE destinations SET division = :division WHERE district = :district AND division = 'Unknown'"),
                {"district": district, "division": division},
            )
        connection.execute(
            text(
                "UPDATE destinations SET name = 'Char Dham Yatra', district = 'Haridwar', "
                "division = 'Garhwal', subarea = 'Char Dham Yatra' "
                "WHERE name = 'Char Dham Yatra from Haridwar'"
            )
        )
        connection.execute(
            text(
                "UPDATE destinations SET district = 'Haridwar', division = 'Garhwal', "
                "subarea = 'Char Dham Yatra with Hemkund Sahib' "
                "WHERE name = 'Char Dham Yatra with Hemkund Sahib'"
            )
        )
        connection.execute(
            text("UPDATE destinations SET subarea = name WHERE subarea = ''")
        )
        connection.execute(
            text(
                "UPDATE destinations SET active = FALSE, verified = FALSE "
                "WHERE name = 'Asan Conservation Reserve Birdwatching'"
            )
        )

        market_migration = "utt-trip-market-prices-minus-500"
        already_market_priced = connection.execute(
            text("SELECT 1 FROM app_migrations WHERE version = :version"),
            {"version": market_migration},
        ).first()
        if not already_market_priced:
            for trip in MARKET_REFERENCE_TRIPS:
                connection.execute(
                    text(
                        "UPDATE destinations SET market_price_per_person = :market_price, "
                        "reference_url = :reference_url, price_per_person = :sale_price, "
                        "description = :description WHERE name = :name"
                    ),
                    {
                        "name": trip["name"],
                        "market_price": trip["market_price_per_person"],
                        "reference_url": trip["reference_url"],
                        "sale_price": trip["market_price_per_person"]
                        - MARKET_DISCOUNT_PER_PERSON,
                        "description": trip["description"],
                    },
                )

            for trip in ADDITIONAL_MARKET_TRIPS:
                values = {
                    **trip,
                    "division": district_divisions.get(trip["district"], "Unknown"),
                    "subarea": trip["name"],
                    "price_per_person": trip["market_price_per_person"]
                    - MARKET_DISCOUNT_PER_PERSON,
                    "active": True,
                    "verified": True,
                    "image_url": "",
                }
                existing_id = connection.execute(
                    text("SELECT id FROM destinations WHERE name = :name LIMIT 1"),
                    {"name": trip["name"]},
                ).scalar()
                if existing_id is None:
                    connection.execute(
                        text(
                            "INSERT INTO destinations "
                            "(name, district, division, subarea, category, description, difficulty, duration_days, "
                            "distance_km, altitude_m, best_season, price_per_person, "
                            "market_price_per_person, reference_url, image_url, active, verified) "
                            "VALUES (:name, :district, :division, :subarea, :category, :description, :difficulty, "
                            ":duration_days, :distance_km, :altitude_m, :best_season, "
                            ":price_per_person, :market_price_per_person, :reference_url, "
                            ":image_url, :active, :verified)"
                        ),
                        values,
                    )
                else:
                    connection.execute(
                        text(
                            "UPDATE destinations SET district = :district, division = :division, "
                            "subarea = :subarea, category = :category, "
                            "description = :description, difficulty = :difficulty, "
                            "duration_days = :duration_days, distance_km = :distance_km, "
                            "altitude_m = :altitude_m, best_season = :best_season, "
                            "price_per_person = :price_per_person, "
                            "market_price_per_person = :market_price_per_person, "
                            "reference_url = :reference_url, active = :active, verified = :verified "
                            "WHERE id = :id"
                        ),
                        {**values, "id": existing_id},
                    )

            connection.execute(
                text("INSERT INTO app_migrations (version) VALUES (:version)"),
                {"version": market_migration},
            )

        winter_migration = "winter-treks-2026-27-bookable-offers"
        already_seeded_winter_treks = connection.execute(
            text("SELECT 1 FROM app_migrations WHERE version = :version"),
            {"version": winter_migration},
        ).first()
        if not already_seeded_winter_treks:
            for trek in WINTER_TREKS_2026_27:
                destination_id = connection.execute(
                    text("SELECT id FROM destinations WHERE name = :name LIMIT 1"),
                    {"name": trek["destination_name"]},
                ).scalar()
                if destination_id is None:
                    altitude_m = round(trek["altitude_ft"] * 0.3048)
                    connection.execute(
                        text(
                            "INSERT INTO destinations "
                            "(name, district, category, description, difficulty, duration_days, "
                            "distance_km, altitude_m, best_season, price_per_person, "
                            "market_price_per_person, reference_url, image_url, active, verified) "
                            "VALUES (:name, :district, 'trekking', :description, :difficulty, "
                            ":duration_days, :distance_km, :altitude_m, :best_season, 0, "
                            "NULL, '', '', FALSE, FALSE)"
                        ),
                        {
                            "name": trek["destination_name"],
                            "district": trek["district"],
                            "description": (
                                "Winter-season listing. Confirm departure dates, route conditions "
                                "and inclusions before travel."
                            ),
                            "difficulty": trek["difficulty"],
                            "duration_days": trek["duration_days"],
                            "distance_km": trek["distance_km"],
                            "altitude_m": altitude_m,
                            "best_season": trek["best_months"],
                        },
                    )
                    destination_id = connection.execute(
                        text("SELECT id FROM destinations WHERE name = :name LIMIT 1"),
                        {"name": trek["destination_name"]},
                    ).scalar()

                values = {
                    **{
                        key: value
                        for key, value in trek.items()
                        if key not in {"destination_name", "district"}
                    },
                    "destination_id": destination_id,
                    "active": True,
                }
                existing_offer_id = connection.execute(
                    text("SELECT id FROM winter_trek_offers WHERE slug = :slug LIMIT 1"),
                    {"slug": trek["slug"]},
                ).scalar()
                if existing_offer_id is None:
                    connection.execute(
                        text(
                            "INSERT INTO winter_trek_offers "
                            "(slug, destination_id, season_label, duration_days, nights, "
                            "altitude_ft, distance_km, difficulty, best_months, pickup_from, "
                            "group_size, best_for, price_per_person, reference_price_per_person, "
                            "source_url, season_start, season_end, active) "
                            "VALUES (:slug, :destination_id, :season_label, :duration_days, "
                            ":nights, :altitude_ft, :distance_km, :difficulty, :best_months, "
                            ":pickup_from, :group_size, :best_for, :price_per_person, "
                            ":reference_price_per_person, :detail_path, :season_start, "
                            ":season_end, :active)"
                        ),
                        values,
                    )
                else:
                    connection.execute(
                        text(
                            "UPDATE winter_trek_offers SET destination_id = :destination_id, "
                            "season_label = :season_label, duration_days = :duration_days, "
                            "nights = :nights, altitude_ft = :altitude_ft, "
                            "distance_km = :distance_km, difficulty = :difficulty, "
                            "best_months = :best_months, pickup_from = :pickup_from, "
                            "group_size = :group_size, best_for = :best_for, "
                            "price_per_person = :price_per_person, "
                            "reference_price_per_person = :reference_price_per_person, "
                            "source_url = :detail_path, season_start = :season_start, "
                            "season_end = :season_end, active = :active WHERE id = :id"
                        ),
                        {**values, "id": existing_offer_id},
                    )

            connection.execute(
                text("INSERT INTO app_migrations (version) VALUES (:version)"),
                {"version": winter_migration},
            )

        internal_link_migration = "winter-trek-internal-detail-paths"
        already_using_internal_links = connection.execute(
            text("SELECT 1 FROM app_migrations WHERE version = :version"),
            {"version": internal_link_migration},
        ).first()
        if not already_using_internal_links:
            connection.execute(
                text(
                    "UPDATE winter_trek_offers SET source_url = "
                    "'/winter-treks/' || slug"
                )
            )
            connection.execute(
                text("INSERT INTO app_migrations (version) VALUES (:version)"),
                {"version": internal_link_migration},
            )

        winter_district_migration = "winter-trek-destination-districts"
        already_set_winter_districts = connection.execute(
            text("SELECT 1 FROM app_migrations WHERE version = :version"),
            {"version": winter_district_migration},
        ).first()
        if not already_set_winter_districts:
            for trek in WINTER_TREKS_2026_27:
                connection.execute(
                    text(
                        "UPDATE destinations SET district = :district "
                        "WHERE name = :destination_name AND district = 'Uttarakhand'"
                    ),
                    {
                        "district": trek["district"],
                        "destination_name": trek["destination_name"],
                    },
                )
            connection.execute(
                text("INSERT INTO app_migrations (version) VALUES (:version)"),
                {"version": winter_district_migration},
            )
