from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from typing import Literal, Optional
import re
from .pricing import MIN_PRICE_PER_PERSON, VEHICLE_CAPACITIES, VEHICLE_RATES_PER_PERSON
from .vehicles import VEHICLE_MODELS

class BookingCreate(BaseModel):
    destination_id: int
    destination_ids: list[int] = Field(default_factory=list, max_length=10)
    winter_trek_offer_id: Optional[int] = None
    customer_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(min_length=8, max_length=30)
    whatsapp_number: str = Field(default="", max_length=30)
    whatsapp_updates: bool = False
    travel_date: str
    adults: int = Field(ge=1, le=30)
    children: int = Field(ge=0, le=30)
    stay_type: Literal["hotel", "homestay", "either", "none"] = "either"
    stay_requirements: str = Field(default="", max_length=500)
    hotel_preference: str = Field(default="", max_length=160)
    requirements: str = Field(default="", max_length=3000)
    vehicle_required: bool = False
    vehicle_arrangement: Literal["company", "self_arranged", "none"] = "none"
    pickup_location: Literal["Delhi/NCR", "Gurugram"] = "Delhi/NCR"
    vehicle_type: Literal["5_seater", "7_seater", "10_seater", "16_seater", "none"] = "none"
    vehicle_model: str = Field(default="", max_length=100)
    vehicle_rate_per_person: int = Field(default=0, ge=0, le=1500)
    return_trip: bool = False

    @field_validator("whatsapp_number")
    @classmethod
    def normalize_whatsapp_number(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_booking(self) -> "BookingCreate":
        if len(set(self.destination_ids)) != len(self.destination_ids):
            raise ValueError("A destination can only appear once in a package")
        if self.winter_trek_offer_id is not None and len(self.destination_ids) > 1:
            raise ValueError("Winter trek bookings can include only their selected trek")
        if self.whatsapp_updates:
            digits = re.sub(r"\D", "", self.whatsapp_number)
            if not 11 <= len(digits) <= 15 or digits.startswith("0"):
                raise ValueError("Enter an international WhatsApp number with its country code")
        if not self.vehicle_required:
            if self.vehicle_arrangement != "none" or self.vehicle_type != "none" or self.vehicle_model or self.vehicle_rate_per_person or self.return_trip:
                raise ValueError("Vehicle details must be omitted when no vehicle is required")
            return self
        if self.vehicle_arrangement == "none" or self.vehicle_type == "none":
            raise ValueError("Select how the vehicle is arranged and its type")
        if self.vehicle_model not in VEHICLE_MODELS[self.vehicle_type]:
            raise ValueError("Select a vehicle model that matches the vehicle size")
        if self.adults + self.children > VEHICLE_CAPACITIES[self.vehicle_type]:
            raise ValueError("Selected vehicle does not have enough passenger seats")
        expected_rate = VEHICLE_RATES_PER_PERSON[self.vehicle_type] if self.vehicle_arrangement == "company" else 0
        if self.vehicle_rate_per_person != expected_rate:
            raise ValueError("Vehicle rate does not match the selected arrangement and type")
        return self

class TicketCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str = ""
    message: str = Field(min_length=5, max_length=3000)

class ManualUpiPaymentSubmission(BaseModel):
    reference: str = Field(min_length=8, max_length=32)
    email: EmailStr
    transaction_reference: str = Field(min_length=6, max_length=100)
    payment_type: Literal["advance", "full"] = "advance"

    @field_validator("transaction_reference")
    @classmethod
    def normalize_transaction_reference(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Transaction reference is required")
        return normalized

class DestinationCreate(BaseModel):
    name: str
    district: str = "Uttarakhand"
    division: str = "Unknown"
    subarea: str = ""
    category: str = "non_trekking"
    description: str = ""
    difficulty: str = "Not applicable"
    duration_days: int = 1
    distance_km: float = 0
    altitude_m: int = 0
    best_season: str = "Verify locally"
    price_per_person: int = 0
    market_price_per_person: Optional[int] = None
    reference_url: str = Field(default="", max_length=500)
    image_url: str = ""
    image_credit: str = Field(default="", max_length=300)
    image_license: str = Field(default="", max_length=80)
    image_source_url: str = Field(default="", max_length=500)
    image_license_url: str = Field(default="", max_length=500)
    active: bool = False
    verified: bool = False

    @model_validator(mode="after")
    def validate_bookable_price(self) -> "DestinationCreate":
        if self.active and self.verified and self.price_per_person < MIN_PRICE_PER_PERSON:
            raise ValueError(f"Bookable destinations must cost at least {MIN_PRICE_PER_PERSON} per person")
        if self.market_price_per_person is not None and self.market_price_per_person < self.price_per_person:
            raise ValueError("Market reference price cannot be below the offered price")
        return self
