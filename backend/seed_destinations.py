import argparse

from app.database import Base, engine, SessionLocal
from app.migrations import migrate_booking_fields_and_trip_rates
from app.market_reference import ADDITIONAL_MARKET_TRIPS, MARKET_REFERENCE_TRIPS
from app.models import Destination, WinterTrekOffer
from app.pricing import MARKET_DISCOUNT_PER_PERSON, MIN_PRICE_PER_PERSON
from app.winter_treks import WINTER_TREKS_2026_27

parser = argparse.ArgumentParser(description="Seed destination data and optional price updates.")
parser.add_argument(
    "--sync-prices",
    action="store_true",
    help="Apply price changes from the starter, market-reference and winter source files.",
)
sync_prices = parser.parse_args().sync_prices

# Curated starter list. Validate trail details, prices, access, permits and operators before publishing.
STARTERS = [
 ("Kedarkantha Trek","Uttarkashi","trekking","Moderate",5,20,3810,"December-April",8500),
 ("Dayara Bugyal Trek","Uttarkashi","trekking","Easy-Moderate",4,18,3639,"April-June; September-November",7500),
 ("Nag Tibba Trek","Tehri Garhwal","trekking","Easy",2,18,3020,"January, May, July, November",4500),
 ("Har Ki Dun Trek","Uttarkashi","trekking","Moderate",7,54,3566,"April-June; September-November",12500),
 ("Brahmatal Trek","Chamoli","trekking","Moderate",6,24,3734,"December-March",9500),
 ("Valley of Flowers","Chamoli","trekking","Moderate",6,38,3658,"July-September",9000),
 ("Roopkund Trek","Chamoli","trekking","Difficult",8,53,5029,"Restricted; verify current permits",4500),
 ("Chopta-Tungnath","Rudraprayag","trekking","Easy-Moderate",2,5,3680,"March-June; September-November",4500),
 ("Kuari Pass Trek","Chamoli","trekking","Moderate",6,33,3876,"April-June; September-December",10500),
 ("Pindari Glacier Trek","Bageshwar","trekking","Moderate",7,45,3660,"May-June; September-October",11000),
 ("Nainital Lake","Nainital","boating","Easy",1,0,2084,"Year-round; weather dependent",4500),
 ("Bhimtal Lake","Nainital","boating","Easy",1,0,1370,"Year-round; weather dependent",4500),
 ("Sattal","Nainital","non_trekking","Easy",1,0,1370,"Year-round",4500),
 ("Naukuchiatal","Nainital","boating","Easy",1,0,1220,"Year-round; weather dependent",4500),
 ("Mukteshwar","Nainital","non_trekking","Easy",2,0,2286,"March-June; September-November",4500),
 ("Ranikhet","Almora","non_trekking","Easy",2,0,1869,"Year-round",4500),
 ("Kausani","Bageshwar","non_trekking","Easy",2,0,1890,"Year-round",4500),
 ("Almora","Almora","non_trekking","Easy",2,0,1650,"Year-round",4500),
 ("Mussoorie","Dehradun","non_trekking","Easy",2,0,2005,"Year-round",4500),
 ("Dhanaulti","Tehri Garhwal","non_trekking","Easy",2,0,2286,"March-June; September-November",4500),
 ("Lansdowne","Pauri Garhwal","non_trekking","Easy",2,0,1700,"Year-round",4500),
 ("Rishikesh rafting zone","Dehradun","non_trekking","Moderate",1,0,372,"Season and operator restrictions apply",4500),
 ("Jim Corbett area","Nainital","non_trekking","Easy",2,0,400,"Check park opening and safari permits",5500),
 ("Auli","Chamoli","non_trekking","Easy",2,0,2800,"December-March for snow; summer views",4500),
 ("Munsiyari","Pithoragarh","non_trekking","Easy",3,0,2200,"March-June; September-November",5000),
 ("Patal Bhuvaneshwar","Pithoragarh","non_trekking","Easy",2,0,1350,"Year-round; check cave access",4500),
 # Dehradun district
 ("Bhadraj Temple Trek","Dehradun","trekking","Moderate",2,12,2200,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Benog Tibba Trek","Dehradun","trekking","Moderate",1,10,2250,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Deoban Forest Trail","Dehradun","trekking","Easy-Moderate",1,8,2900,"April-June; September-November",MIN_PRICE_PER_PERSON),
 ("Chakrata Budher Cave Trail","Dehradun","trekking","Moderate",1,6,2600,"April-June; September-November",MIN_PRICE_PER_PERSON),
 # Haridwar district
 ("Neel Dhara Birding Trail","Haridwar","birding","Easy",1,0,0,"November-March; sightings vary",MIN_PRICE_PER_PERSON),
 ("Mansa Devi Hill Walk","Haridwar","pilgrimage","Easy",1,3,300,"Year-round; check temple hours",MIN_PRICE_PER_PERSON),
 # Pauri Garhwal district
 ("Tara Kund Trek","Pauri Garhwal","trekking","Moderate",2,12,2200,"April-June; September-November",MIN_PRICE_PER_PERSON),
 ("Khirsu Forest Walk","Pauri Garhwal","trekking","Easy",1,5,1700,"Year-round; weather dependent",MIN_PRICE_PER_PERSON),
 ("Kandoliya Nature Trail","Pauri Garhwal","trekking","Easy",1,4,1800,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Jwalpa Devi Temple Trail","Pauri Garhwal","pilgrimage","Easy",1,3,500,"Year-round; check temple hours",MIN_PRICE_PER_PERSON),
 # Tehri Garhwal district
 ("Panwali Kantha Trek","Tehri Garhwal","trekking","Difficult",5,40,3500,"May-June; September-October",MIN_PRICE_PER_PERSON),
 ("Khatling Glacier Trek","Tehri Garhwal","trekking","Difficult",8,80,3717,"June-October; verify permits and conditions",MIN_PRICE_PER_PERSON),
 ("Sem Mukhem Temple Trail","Tehri Garhwal","pilgrimage","Easy-Moderate",1,8,2900,"April-June; September-November",MIN_PRICE_PER_PERSON),
 ("Budha Kedar Valley Walk","Tehri Garhwal","trekking","Moderate",2,12,1500,"April-June; September-November",MIN_PRICE_PER_PERSON),
 # Rudraprayag district
 ("Deoria Tal Trek","Rudraprayag","trekking","Easy",2,6,2438,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Madmaheshwar Trek","Rudraprayag","trekking","Moderate",5,32,3497,"May-June; September-October",MIN_PRICE_PER_PERSON),
 ("Kartik Swami Temple Trek","Rudraprayag","trekking","Easy",1,3,3050,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Vasuki Tal Trek","Rudraprayag","trekking","Difficult",7,24,4135,"June-September; verify permits and conditions",MIN_PRICE_PER_PERSON),
 # Uttarkashi district
 ("Dodital-Darwa Pass Trek","Uttarkashi","trekking","Moderate",6,54,4150,"May-June; September-November",MIN_PRICE_PER_PERSON),
 ("Kedartal Trek","Uttarkashi","trekking","Difficult",6,38,4750,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 ("Gaumukh-Tapovan Trek","Uttarkashi","trekking","Difficult",7,46,4463,"May-June; September-October; permits required",MIN_PRICE_PER_PERSON),
 ("Phulara Ridge Trek","Uttarkashi","trekking","Moderate",6,30,3600,"May-June; September-November",MIN_PRICE_PER_PERSON),
 ("Bali Pass Trek","Uttarkashi","trekking","Difficult",8,60,4950,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 # Chamoli district
 ("Ali Bedni Bugyal Trek","Chamoli","trekking","Moderate",6,45,3543,"May-June; September-November",MIN_PRICE_PER_PERSON),
 ("Gorson Bugyal Trail","Chamoli","trekking","Easy",1,6,3056,"December-March for snow; April-June for meadows",MIN_PRICE_PER_PERSON),
 ("Satopanth Lake Trek","Chamoli","trekking","Difficult",7,48,4600,"May-June; September-October; permits required",MIN_PRICE_PER_PERSON),
 ("Bagini Glacier Trek","Chamoli","trekking","Difficult",8,50,4510,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 ("Kuari Pass via Gorson","Chamoli","trekking","Moderate",5,33,3876,"April-June; September-December",MIN_PRICE_PER_PERSON),
 # Almora district
 ("Binsar Zero Point Forest Trek","Almora","trekking","Easy",1,4,2412,"March-June; October-November; entry fee may apply",MIN_PRICE_PER_PERSON),
 ("Jageshwar Temple Forest Walk","Almora","pilgrimage","Easy",1,5,1870,"Year-round; check temple hours",MIN_PRICE_PER_PERSON),
 ("Kasar Devi Ridge Walk","Almora","trekking","Easy",1,4,2116,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Katarmal Sun Temple Trail","Almora","trekking","Easy-Moderate",1,5,2116,"March-June; September-November",MIN_PRICE_PER_PERSON),
 # Bageshwar district
 ("Sunderdhunga Glacier Trek","Bageshwar","trekking","Difficult",8,54,4320,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 ("Kafni Glacier Trek","Bageshwar","trekking","Moderate",7,46,3860,"May-June; September-October",MIN_PRICE_PER_PERSON),
 ("Bagnath Temple Riverside Walk","Bageshwar","pilgrimage","Easy",1,2,1000,"Year-round; check temple hours",MIN_PRICE_PER_PERSON),
 # Champawat district
 ("Abbott Mount Ridge Walk","Champawat","trekking","Easy",1,5,2000,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Lohaghat-Pancheshwar Nature Trail","Champawat","trekking","Moderate",2,12,1800,"October-June; check river and trail access",MIN_PRICE_PER_PERSON),
 ("Mayawati Ashram Forest Walk","Champawat","non_trekking","Easy",1,3,1940,"Year-round; confirm visitor access",MIN_PRICE_PER_PERSON),
 # Nainital district
 ("Naina Peak Trek","Nainital","trekking","Moderate",1,6,2615,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Pangot-Kilbury Birding Trail","Nainital","birding","Easy",1,8,2000,"November-April; sightings vary",MIN_PRICE_PER_PERSON),
 ("Tiffin Top Ridge Walk","Nainital","trekking","Easy",1,4,2290,"March-June; September-November",MIN_PRICE_PER_PERSON),
 ("Mukteshwar Chauli Ki Jali Trail","Nainital","trekking","Easy",1,3,2286,"March-June; September-November",MIN_PRICE_PER_PERSON),
 # Pithoragarh district
 ("Khaliya Top Trek","Pithoragarh","trekking","Moderate",3,16,3500,"May-June; September-November",MIN_PRICE_PER_PERSON),
 ("Ralam Glacier Trek","Pithoragarh","trekking","Difficult",9,70,3900,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 ("Namik Glacier Trek","Pithoragarh","trekking","Difficult",8,56,3600,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 ("Adi Kailash-Om Parvat Yatra","Pithoragarh","pilgrimage","Moderate",6,120,5945,"May-June; September-October; permits required",MIN_PRICE_PER_PERSON),
 ("Panchachuli Base Camp Trek","Pithoragarh","trekking","Moderate",6,45,4260,"May-June; September-October; verify permits",MIN_PRICE_PER_PERSON),
 # Udham Singh Nagar district
 ("Drona Sagar Heritage Walk","Udham Singh Nagar","pilgrimage","Easy",1,2,230,"Year-round; confirm local access",MIN_PRICE_PER_PERSON),
 ("Nanakmatta Sahib Heritage Walk","Udham Singh Nagar","pilgrimage","Easy",1,2,230,"Year-round; observe site guidance",MIN_PRICE_PER_PERSON),
 ("Terai Forest Birding Day","Udham Singh Nagar","birding","Easy",1,0,250,"November-March; protected-area rules apply",MIN_PRICE_PER_PERSON),
]

DISTRICT_DIVISIONS = {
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
STARTER_DESCRIPTIONS: dict[str, str] = {}
STARTER_REFERENCE_URLS: dict[str, str] = {}

STARTER_IMAGES: dict[str, dict[str, str]] = {
    "Kedarkantha Trek": {
        "url": "/destinations/kedarkantha-trek.jpg",
        "credit": "Kanthi Kiran",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Kedarkantha_Peak.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/68/Kedarkantha_Peak.jpg/960px-Kedarkantha_Peak.jpg",
    },
    "Dayara Bugyal Trek": {
        "url": "/destinations/dayara-bugyal.jpg",
        "credit": "Satdeep Gill",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:En_route_to_Dayara_Bugyal_at_Gui_camp_01.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6c/En_route_to_Dayara_Bugyal_at_Gui_camp_01.jpg/960px-En_route_to_Dayara_Bugyal_at_Gui_camp_01.jpg",
    },
    "Nag Tibba Trek": {
        "url": "/destinations/nag-tibba.jpg",
        "credit": "Bhuwan Mahajan",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Nag_Tibba_02.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4f/Nag_Tibba_02.jpg/960px-Nag_Tibba_02.jpg",
    },
    "Har Ki Dun Trek": {
        "url": "/destinations/har-ki-dun.jpg",
        "credit": "Omkar",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Entering_Har_Ki_Dun.JPG",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b7/Entering_Har_Ki_Dun.JPG/960px-Entering_Har_Ki_Dun.JPG",
    },
    "Brahmatal Trek": {
        "url": "/destinations/brahmatal.jpg",
        "credit": "Yash Soorma",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Panorama_of_Garhwal_Peaks_as_seen_from_Brahmatal_trek.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5e/Panorama_of_Garhwal_Peaks_as_seen_from_Brahmatal_trek.jpg/960px-Panorama_of_Garhwal_Peaks_as_seen_from_Brahmatal_trek.jpg",
    },
    "Valley of Flowers": {
        "url": "/destinations/valley-of-flowers.jpg",
        "credit": "Rohit Sharma",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Valley_of_flowers_national_park,_Uttarakhand,_India.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7f/Valley_of_flowers_national_park%2C_Uttarakhand%2C_India.jpg/960px-Valley_of_flowers_national_park%2C_Uttarakhand%2C_India.jpg",
    },
    "Roopkund Trek": {
        "url": "/destinations/roopkund.jpg",
        "credit": "Schwiki",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Roopkund_Lake.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/24/Roopkund_Lake.jpg/960px-Roopkund_Lake.jpg",
    },
    "Chopta-Tungnath": {
        "url": "/destinations/chopta-tungnath.jpg",
        "credit": "SURAJ PANDEY 8742",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Mesmerizing_beauty_of_Chopta_Tungnath,_Uttrakhand.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/37/Mesmerizing_beauty_of_Chopta_Tungnath%2C_Uttrakhand.jpg/960px-Mesmerizing_beauty_of_Chopta_Tungnath%2C_Uttrakhand.jpg",
    },
    "Kuari Pass Trek": {
        "url": "/destinations/kuari-pass.jpg",
        "credit": "Sumodm",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Dunagiri_from_Kuari_Pass.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c2/Dunagiri_from_Kuari_Pass.jpg/960px-Dunagiri_from_Kuari_Pass.jpg",
    },
    "Pindari Glacier Trek": {
        "url": "/destinations/pindari-glacier.jpg",
        "credit": "Yann",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Pindari_glacier,_Uttarakhand,_India.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c9/Pindari_glacier%2C_Uttarakhand%2C_India.jpg/960px-Pindari_glacier%2C_Uttarakhand%2C_India.jpg",
    },
    "Nainital Lake": {
        "url": "/destinations/nainital-lake.jpg",
        "credit": "Slyronit",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Nainital_Lake_03.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/84/Nainital_Lake_03.jpg/960px-Nainital_Lake_03.jpg",
    },
    "Bhimtal Lake": {
        "url": "/destinations/bhimtal-lake.jpg",
        "credit": "Subhrajyoti07",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Panoramic_view_of_Bhimtal_lake_from_Aquarium_Island_Cafe_by_The_Lake_Hill.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f9/Panoramic_view_of_Bhimtal_lake_from_Aquarium_Island_Cafe_by_The_Lake_Hill.jpg/960px-Panoramic_view_of_Bhimtal_lake_from_Aquarium_Island_Cafe_by_The_Lake_Hill.jpg",
    },
    "Sattal": {
        "url": "/destinations/sattal.jpg",
        "credit": "raj",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Sattal_lake.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/32/Sattal_lake.jpg/960px-Sattal_lake.jpg",
    },
    "Naukuchiatal": {
        "url": "/destinations/naukuchiatal.jpg",
        "credit": "Shadabferoz",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Kayaking_in_Naukuchiatal_Lake.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/89/Kayaking_in_Naukuchiatal_Lake.jpg/960px-Kayaking_in_Naukuchiatal_Lake.jpg",
    },
    "Mukteshwar": {
        "url": "/destinations/mukteshwar.jpg",
        "credit": "Vipinvasudeva",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Mukteshwar_Temple_Uttarakhand.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/40/Mukteshwar_Temple_Uttarakhand.jpg/960px-Mukteshwar_Temple_Uttarakhand.jpg",
    },
    "Ranikhet": {
        "url": "/destinations/ranikhet.jpg",
        "credit": "Phadke09",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Ranikhet_Medows.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/ba/Ranikhet_Medows.jpg/960px-Ranikhet_Medows.jpg",
    },
    "Kausani": {
        "url": "/destinations/kausani.jpg",
        "credit": "Yogendra Joshi",
        "license": "CC BY 2.0",
        "license_url": "https://creativecommons.org/licenses/by/2.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Himalayan_panoramic_landscape_as_seen_from_Kausani,_Uttarakhand_in_north_India.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/16/Himalayan_panoramic_landscape_as_seen_from_Kausani%2C_Uttarakhand_in_north_India.jpg/960px-Himalayan_panoramic_landscape_as_seen_from_Kausani%2C_Uttarakhand_in_north_India.jpg",
    },
    "Almora": {
        "url": "/destinations/almora.jpg",
        "credit": "ArmouredCyborg",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Almora_Sunset_Skyline.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/22/Almora_Sunset_Skyline.jpg/960px-Almora_Sunset_Skyline.jpg",
    },
    "Mussoorie": {
        "url": "/destinations/mussoorie.jpg",
        "credit": "Navneet Sharma",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Company_garden_Mussoorie_waterfall.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/bc/Company_garden_Mussoorie_waterfall.jpg/960px-Company_garden_Mussoorie_waterfall.jpg",
    },
    "Dhanaulti": {
        "url": "/destinations/dhanaulti.jpg",
        "credit": "SHUVADIP",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Pine_forest_at_Dhanaulti_Uttarakhand.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a6/Pine_forest_at_Dhanaulti_Uttarakhand.jpg/960px-Pine_forest_at_Dhanaulti_Uttarakhand.jpg",
    },
    "Lansdowne": {
        "url": "/destinations/lansdowne.jpg",
        "credit": "Vibhaphotographer",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Lansdowne_beauty.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/22/Lansdowne_beauty.jpg/960px-Lansdowne_beauty.jpg",
    },
    "Rishikesh rafting zone": {
        "url": "/destinations/rishikesh-rafting-zone.jpg",
        "credit": "MANISH03",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Rafting_rishikesh_uttarakhand.jpg",
        "download_url": "https://upload.wikimedia.org/wikipedia/commons/e/ee/Rafting_rishikesh_uttarakhand.jpg",
    },
    "Jim Corbett area": {
        "url": "/destinations/jim-corbett-area.jpg",
        "credit": "Giles Laurent",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:023_Indian_peafowl_in_Jim_Corbett_National_Park_Photo_by_Giles_Laurent.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/fb/023_Indian_peafowl_in_Jim_Corbett_National_Park_Photo_by_Giles_Laurent.jpg/960px-023_Indian_peafowl_in_Jim_Corbett_National_Park_Photo_by_Giles_Laurent.jpg",
    },
    "Auli": {
        "url": "/destinations/auli.jpg",
        "credit": "Seema Sati",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Auli_Uttarakhand.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/40/Auli_Uttarakhand.jpg/960px-Auli_Uttarakhand.jpg",
    },
    "Munsiyari": {
        "url": "/destinations/munsiyari.jpg",
        "credit": "Ebenezer Rao",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Munsiyari.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/96/Munsiyari.jpg/960px-Munsiyari.jpg",
    },
    "Patal Bhuvaneshwar": {
        "url": "/destinations/patal-bhuvaneshwar.jpg",
        "credit": "ArmouredCyborg",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source_url": "https://commons.wikimedia.org/wiki/File:Patal_Bhuvaneshwar_entrance.jpg",
        "download_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/39/Patal_Bhuvaneshwar_entrance.jpg/960px-Patal_Bhuvaneshwar_entrance.jpg",
    },
}


def starter_image_values(name: str) -> dict[str, str]:
    image = STARTER_IMAGES.get(name)
    if image is None:
        return {}
    return {
        "image_url": image["url"],
        "image_credit": image["credit"],
        "image_license": image["license"],
        "image_source_url": image["source_url"],
        "image_license_url": image["license_url"],
    }


Base.metadata.create_all(bind=engine)
with SessionLocal() as initial_db:
    first_catalog_seed = initial_db.query(Destination).count() == 0
migrate_booking_fields_and_trip_rates()
db=SessionLocal()
try:
    database_empty = db.query(Destination).count() == 0
    existing_names = {name for (name,) in db.query(Destination.name).all()}
    for row in STARTERS:
        name,district,cat,diff,days,dist,alt,season,price=row
        if name in existing_names:
            destination = db.query(Destination).filter_by(name=name).first()
            if destination is not None:
                destination.division = DISTRICT_DIVISIONS.get(district, "Unknown")
                destination.subarea = name
                for field, value in starter_image_values(name).items():
                    setattr(destination, field, value)
            if destination is not None and destination.active and destination.verified:
                if name in STARTER_DESCRIPTIONS and destination.description.startswith(f"{name} in Uttarakhand."):
                    destination.description=STARTER_DESCRIPTIONS[name]
                if name in STARTER_REFERENCE_URLS and not destination.reference_url:
                    destination.reference_url=STARTER_REFERENCE_URLS[name]
                continue
            if destination is not None and not (destination.active and destination.verified):
                destination.district=district
                destination.division = DISTRICT_DIVISIONS.get(district, "Unknown")
                destination.subarea = name
                destination.category=cat
                destination.difficulty=diff
                destination.duration_days=days
                destination.distance_km=dist
                destination.altitude_m=alt
                destination.best_season=season
                destination.price_per_person=price
                destination.description=STARTER_DESCRIPTIONS.get(
                    name,
                    f"{name} in Uttarakhand. Confirm local access, conditions and operator details before booking.",
                )
                destination.reference_url=STARTER_REFERENCE_URLS.get(
                    name,
                    destination.reference_url,
                )
                destination.active=True
                destination.verified=True
            continue
        db.add(Destination(name=name,district=district,division=DISTRICT_DIVISIONS.get(district, "Unknown"),
            subarea=name,category=cat,difficulty=diff,duration_days=days,
            distance_km=dist,altitude_m=alt,best_season=season,price_per_person=price,
            description=STARTER_DESCRIPTIONS.get(
                name,
                f"{name} in Uttarakhand. Confirm local access, conditions and operator details before booking.",
            ),
            reference_url=STARTER_REFERENCE_URLS.get(name, ""),
            **starter_image_values(name),
            active=True,verified=True))
        existing_names.add(name)
    if database_empty:
        # Capacity for 400 catalogue records: safe draft placeholders, hidden from customers until verified.
        for i in range(1, 400-len(STARTERS)+1):
            db.add(Destination(name=f"Uttarakhand destination research #{i:03d}", district="To verify",
                category="non_trekking", description="Draft placeholder. Replace with a verified real destination before activation.",
                active=False,verified=False,price_per_person=0))
    db.commit()
    if sync_prices or first_catalog_seed:
        market_trip_names = {
            trip["name"] for trip in (*MARKET_REFERENCE_TRIPS, *ADDITIONAL_MARKET_TRIPS)
        }
        for row in STARTERS:
            name, *_, price = row
            if name in market_trip_names:
                continue
            destination = db.query(Destination).filter_by(name=name).first()
            if destination is not None:
                destination.price_per_person = price

        for trip in (*MARKET_REFERENCE_TRIPS, *ADDITIONAL_MARKET_TRIPS):
            destination = db.query(Destination).filter_by(name=trip["name"]).first()
            if destination is not None:
                market_price = trip["market_price_per_person"]
                destination.market_price_per_person = market_price
                destination.reference_url = trip["reference_url"]
                destination.price_per_person = max(
                    MIN_PRICE_PER_PERSON,
                    market_price - MARKET_DISCOUNT_PER_PERSON,
                )

        for trek in WINTER_TREKS_2026_27:
            offer = db.query(WinterTrekOffer).filter_by(slug=trek["slug"]).first()
            if offer is not None:
                offer.price_per_person = trek["price_per_person"]
                offer.reference_price_per_person = trek["reference_price_per_person"]
        db.commit()
        print("Updated live destination and winter-offer prices from the source files.")

    under_minimum = db.query(Destination).filter(
        Destination.active.is_(True),
        Destination.verified.is_(True),
        Destination.price_per_person < MIN_PRICE_PER_PERSON,
    ).all()
    for destination in under_minimum:
        destination.price_per_person = MIN_PRICE_PER_PERSON
    if under_minimum:
        db.commit()
finally:
    db.close()
