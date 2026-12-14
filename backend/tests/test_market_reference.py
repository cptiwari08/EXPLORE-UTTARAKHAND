from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import migrations, models
from app.database import Base


def test_legacy_price_migration_is_not_deferred_for_an_empty_catalog(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(migrations, "engine", engine)

    migrations.migrate_booking_fields_and_trip_rates()

    with sessions() as db:
        db.add(
            models.Destination(
                name="New starter destination",
                district="Dehradun",
                category="trekking",
                price_per_person=6000,
                active=True,
                verified=True,
            )
        )
        db.commit()

    migrations.migrate_booking_fields_and_trip_rates()

    with sessions() as db:
        destination = db.query(models.Destination).filter_by(
            name="New starter destination"
        ).one()
        assert destination.price_per_person == 6000

    engine.dispose()


def test_market_price_migration_applies_fixed_discount_and_is_idempotent(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    sessions = sessionmaker(bind=engine)
    with sessions() as db:
        db.add(
            models.Destination(
                name="Kedarkantha Trek",
                district="Uttarkashi",
                category="trekking",
                price_per_person=8500,
                active=True,
                verified=True,
            )
        )
        db.add(
            models.Destination(
                name="Dayara Bugyal Trek",
                district="Uttarkashi",
                category="trekking",
                price_per_person=7500,
                active=True,
                verified=True,
            )
        )
        db.add(
            models.Destination(
                name="Nag Tibba Trek",
                district="Uttarakhand",
                category="trekking",
                price_per_person=0,
                active=False,
                verified=False,
            )
        )
        db.add(
            models.Destination(
                name="Char Dham Yatra from Haridwar",
                district="Garhwal",
                division="Unknown",
                subarea="Char Dham Yatra from Haridwar",
                category="pilgrimage",
                price_per_person=17500,
                active=True,
                verified=True,
            )
        )
        db.add(
            models.Destination(
                name="Asan Conservation Reserve Birdwatching",
                district="Dehradun",
                category="birding",
                price_per_person=4500,
                active=True,
                verified=True,
            )
        )
        db.commit()

    monkeypatch.setattr(migrations, "engine", engine)
    migrations.migrate_booking_fields_and_trip_rates()

    with sessions() as db:
        kedarkantha = db.query(models.Destination).filter_by(name="Kedarkantha Trek").one()
        dayara = db.query(models.Destination).filter_by(name="Dayara Bugyal Trek").one()
        char_dham = db.query(models.Destination).filter_by(
            name="Char Dham Yatra"
        ).one()
        hemkund = db.query(models.Destination).filter_by(
            name="Char Dham Yatra with Hemkund Sahib"
        ).one()
        winter_offers = db.query(models.WinterTrekOffer).all()
        nag_tibba = db.query(models.Destination).filter_by(name="Nag Tibba Trek").one()
        asan = db.query(models.Destination).filter_by(
            name="Asan Conservation Reserve Birdwatching"
        ).one()
        assert kedarkantha.market_price_per_person == 5000
        assert kedarkantha.price_per_person == 4500
        assert kedarkantha.reference_url.endswith("/kedarkantha-trek")
        assert dayara.market_price_per_person == 4500
        assert dayara.price_per_person == 4000
        assert char_dham.market_price_per_person == 18000
        assert char_dham.price_per_person == 17500
        assert char_dham.district == "Haridwar"
        assert char_dham.division == "Garhwal"
        assert char_dham.subarea == "Char Dham Yatra"
        assert db.query(models.Destination).filter_by(
            name="Char Dham Yatra from Haridwar"
        ).count() == 0
        assert hemkund.market_price_per_person == 30000
        assert hemkund.price_per_person == 29500
        assert hemkund.district == "Haridwar"
        assert hemkund.division == "Garhwal"
        assert len(winter_offers) == 5
        nag_offer = next(offer for offer in winter_offers if offer.slug == "nag-tibba")
        assert nag_offer.price_per_person == 2500
        assert nag_offer.reference_price_per_person == 3000
        assert nag_offer.detail_path == "/winter-treks/nag-tibba"
        assert nag_tibba.district == "Tehri Garhwal"
        assert {
            offer.destination.district for offer in winter_offers
        } == {"Chamoli", "Tehri Garhwal", "Uttarkashi"}
        assert {offer.pickup_from for offer in winter_offers} == {
            "Dehradun",
            "Lohajung",
            "Joshimath",
        }
        assert nag_offer.destination_id == nag_tibba.id
        assert nag_tibba.active is False
        assert asan.active is False
        assert asan.verified is False
        kedarkantha.price_per_person = 4600
        db.commit()

    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE winter_trek_offers SET source_url = :source_url "
                "WHERE slug = 'nag-tibba'"
            ),
            {"source_url": "https://uttarakhandtriptrek.com/winter-treks"},
        )
        connection.execute(
            text(
                "DELETE FROM app_migrations "
                "WHERE version = 'winter-trek-internal-detail-paths'"
            )
        )

    migrations.migrate_booking_fields_and_trip_rates()

    with sessions() as db:
        kedarkantha = db.query(models.Destination).filter_by(name="Kedarkantha Trek").one()
        nag_offer = db.query(models.WinterTrekOffer).filter_by(slug="nag-tibba").one()
        assert kedarkantha.price_per_person == 4600
        assert nag_offer.detail_path == "/winter-treks/nag-tibba"
        assert db.query(models.Destination).filter_by(category="pilgrimage").count() == 3
        assert db.query(
            models.Destination
        ).filter_by(
            name="Asan Conservation Reserve Birdwatching",
            active=True,
            verified=True,
        ).count() == 0
        assert db.query(models.WinterTrekOffer).count() == 5

    engine.dispose()
