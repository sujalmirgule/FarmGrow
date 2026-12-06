"""Idempotent seed: Maharashtra reference data + clearly-labelled DEMO records.
Run: cd /app/backend && python seed.py   (add --reset-demo to rebuild demo rows)"""

import asyncio
import sys
from datetime import date, timedelta

from sqlalchemy import delete, select

from lib.db import SessionLocal
from lib.helpers import now_utc
from models.orm import (
    BuyerRequirement, CollectivePool, Crop, CropReference, District, FarmerProfile, HarvestDeclaration,
    HarvestListing, Market, MarketPrice, PoolContribution, StorageChamber, StorageFacility, TraderProfile, User,
)

DISTRICTS = [
    ("AHN", "Ahilyanagar (Ahmednagar)", "अहिल्यानगर"), ("AKL", "Akola", "अकोला"), ("AMR", "Amravati", "अमरावती"),
    ("CSN", "Chhatrapati Sambhajinagar", "छत्रपती संभाजीनगर"), ("BED", "Beed", "बीड"), ("BHN", "Bhandara", "भंडारा"),
    ("BUL", "Buldhana", "बुलढाणा"), ("CHN", "Chandrapur", "चंद्रपूर"), ("DHL", "Dhule", "धुळे"),
    ("GAD", "Gadchiroli", "गडचिरोली"), ("GON", "Gondia", "गोंदिया"), ("HIN", "Hingoli", "हिंगोली"),
    ("JLG", "Jalgaon", "जळगाव"), ("JLN", "Jalna", "जालना"), ("KOL", "Kolhapur", "कोल्हापूर"), ("LAT", "Latur", "लातूर"),
    ("MUC", "Mumbai City", "मुंबई शहर"), ("MUS", "Mumbai Suburban", "मुंबई उपनगर"), ("NAG", "Nagpur", "नागपूर"),
    ("NAN", "Nanded", "नांदेड"), ("NDB", "Nandurbar", "नंदुरबार"), ("NSK", "Nashik", "नाशिक"),
    ("DHR", "Dharashiv (Osmanabad)", "धाराशिव"), ("PAL", "Palghar", "पालघर"), ("PBN", "Parbhani", "परभणी"),
    ("PUN", "Pune", "पुणे"), ("RAI", "Raigad", "रायगड"), ("RTN", "Ratnagiri", "रत्नागिरी"), ("SNG", "Sangli", "सांगली"),
    ("STR", "Satara", "सातारा"), ("SDG", "Sindhudurg", "सिंधुदुर्ग"), ("SOL", "Solapur", "सोलापूर"),
    ("THN", "Thane", "ठाणे"), ("WAR", "Wardha", "वर्धा"), ("WSM", "Washim", "वाशिम"), ("YTL", "Yavatmal", "यवतमाळ"),
]
MARKETS = [
    ("Lasalgaon", "लासलगाव", "NSK"), ("Pimpalgaon Baswant", "पिंपळगाव बसवंत", "NSK"), ("Pune (Gultekdi)", "पुणे (गुलटेकडी)", "PUN"),
    ("Narayangaon", "नारायणगाव", "PUN"), ("Vashi (Navi Mumbai)", "वाशी (नवी मुंबई)", "THN"), ("Nagpur (Kalamna)", "नागपूर (कळमना)", "NAG"),
    ("Solapur", "सोलापूर", "SOL"), ("Kolhapur", "कोल्हापूर", "KOL"), ("Ahilyanagar", "अहिल्यानगर", "AHN"),
    ("Jalgaon", "जळगाव", "JLG"), ("Sangli", "सांगली", "SNG"), ("Latur", "लातूर", "LAT"),
]
CROPS = [
    ("onion", "Onion", "कांदा", "vegetable"), ("tomato", "Tomato", "टोमॅटो", "vegetable"), ("potato", "Potato", "बटाटा", "vegetable"),
    ("garlic", "Garlic", "लसूण", "vegetable"), ("green_chilli", "Green Chilli", "हिरवी मिरची", "vegetable"),
    ("cauliflower", "Cauliflower", "फुलकोबी", "vegetable"), ("cabbage", "Cabbage", "कोबी", "vegetable"),
    ("grapes", "Grapes", "द्राक्षे", "fruit"), ("pomegranate", "Pomegranate", "डाळिंब", "fruit"),
    ("orange", "Orange (Nagpur Santra)", "संत्री", "fruit"), ("banana", "Banana", "केळी", "fruit"), ("mango", "Mango", "आंबा", "fruit"),
    ("soybean", "Soybean", "सोयाबीन", "oilseed"), ("cotton", "Cotton", "कापूस", "fibre"), ("tur", "Tur (Pigeon Pea)", "तूर", "pulse"),
    ("chana", "Chana (Gram)", "हरभरा", "pulse"), ("wheat", "Wheat", "गहू", "cereal"), ("jowar", "Jowar", "ज्वारी", "cereal"),
    ("maize", "Maize", "मका", "cereal"), ("sugarcane", "Sugarcane", "ऊस", "cash"),
]
# Seeded as DRAFT only. An admin must check each row against the cited source before it is shown anywhere.
HB66 = ("USDA Agriculture Handbook 66 (2016)",
        "https://www.ars.usda.gov/arsuserfiles/oc/np/commercialstorage/commercialstorage.pdf",
        "Gross K.C., Wang C.Y., Saltveit M. (eds). The Commercial Storage of Fruits, Vegetables, and Florist and Nursery Stocks. "
        "USDA-ARS Agriculture Handbook 66, 2016 — commodity summary tables. VERIFY values against the source before approval.")
REFERENCES = {  # crop: (temp_min, temp_max, rh_min, rh_max, life_min_days, life_max_days, maturity_en, maturity_mr)
    "onion": (0, 2, 65, 70, 30, 180, "Tops fall over and necks soften; bulbs cured before storage.", "पाने पडतात व मान मऊ होते; साठवणीपूर्वी कांदा सुकवावा."),
    "potato": (4, 10, 90, 95, 60, 240, "Skin set (does not peel when rubbed) after vine kill.", "वेल सुकल्यानंतर साल घट्ट होते (घासल्यावर सोलत नाही)."),
    "tomato": (12.5, 15, 90, 95, 7, 21, "Mature-green to breaker stage for storage.", "साठवणीसाठी परिपक्व हिरवा ते रंग बदलण्याचा टप्पा."),
    "garlic": (-1, 0, 60, 70, 180, 210, "Tops dry and bulbs well formed; cured before storage.", "पाने सुकलेली व गड्डे पूर्ण तयार; साठवणीपूर्वी सुकवावे."),
    "grapes": (-1, 0, 90, 95, 30, 180, "Harvest at target sugar (TSS) for the variety; non-climacteric.", "जातीनुसार अपेक्षित साखर (TSS) झाल्यावर काढणी."),
    "pomegranate": (5, 7, 90, 95, 60, 90, "Fully coloured fruit, harvested ripe (non-climacteric).", "पूर्ण रंग आलेले, पिकलेले फळ काढावे."),
    "orange": (5, 8, 90, 95, 14, 28, "Harvest at variety-specific colour and sugar:acid ratio.", "जातीनुसार रंग व साखर-आम्ल प्रमाण योग्य झाल्यावर काढणी."),
    "banana": (13, 14, 90, 95, 7, 28, "Mature-green fingers, angularity reduced.", "परिपक्व हिरव्या फण्या, कडा कमी झालेल्या."),
    "mango": (13, 13, 85, 90, 14, 21, "Mature-green with shoulders developed.", "खांदे भरलेले परिपक्व हिरवे फळ."),
}

# Values below are used only where an Indian extension/ICAR source provides the stated range.
# Unsupported crop/variety combinations remain unavailable in the maturity estimator.
INDIAN_REFERENCES = [
    {"crop": "onion", "variety": "Bhima Super", "crop_duration_days_min": 100, "crop_duration_days_max": 105,
     "handling_notes": "Harvest in cooler hours, cure bulbs in shade for 3–7 days, then store in a dry ventilated structure.",
     "maturity_indicators_en": "Harvest after the cited maturity range; confirm crop readiness in the field before lifting.",
     "source_name": "ICAR crop advisory and ICAR-DOGR extension guidance", "source_url": "https://www.icar.gov.in/sites/default/files/Circulars/ICAR-En-Kharif-Agro-Advisories-for-Farmers-2025.pdf",
     "source_citation": "ICAR Kharif Agro-Advisories for Farmers (2025), onion maturity guidance; use as a planning range, not an exact harvest promise.", "reliability": "verified_indian_extension"},
    {"crop": "onion", "variety": "Bhima Shakti", "crop_duration_days_min": 130, "crop_duration_days_max": 150,
     "storage_life_days_min": 120, "storage_life_days_max": 180,
     "handling_notes": "Cure bulbs before storage and use a ventilated structure; monitor sprouting and moisture.",
     "maturity_indicators_en": "Harvest only after field maturity assessment; the date range is a planning estimate.",
     "source_name": "ICAR landmark varieties and farmer innovations", "source_url": "https://icar.gov.in/en/landmark-varieties",
     "source_citation": "ICAR landmark varieties and cited farmer-storage guidance for Bhima varieties; storage duration depends on curing and local conditions.", "reliability": "verified_indian_extension"},
    {"crop": "potato", "variety": "Kufri Chipsona-3", "storage_temp_c_min": 10, "storage_temp_c_max": 12,
     "storage_rh_min": 85, "storage_rh_max": 90, "storage_life_days_min": 150, "storage_life_days_max": 180,
     "handling_notes": "Allow harvest injuries to heal in shade before cold storage; monitor for rot and physical damage.",
     "maturity_indicators_en": "No verified Maharashtra-specific sowing-to-maturity range is supplied in this reference entry.",
     "source_name": "ICAR AICRP Potato storage research", "source_url": "https://www.icar.gov.in/sites/default/files/Circulars/Aicrpshort.pdf",
     "source_citation": "ICAR AICRP short report on processing potato storage; conditions apply to the cited processing variety and are not a universal expiry guarantee.", "reliability": "verified_indian_extension"},
]


async def seed_reference(s) -> None:
    if not (await s.execute(select(District.id).limit(1))).first():
        s.add_all([District(code=c, name_en=e, name_mr=m) for c, e, m in DISTRICTS])
        await s.flush()
    dmap = {d.code: d.id for d in (await s.execute(select(District))).scalars()}
    if not (await s.execute(select(Market.id).limit(1))).first():
        s.add_all([Market(name_en=e, name_mr=m, district_id=dmap[c]) for e, m, c in MARKETS])
    existing = {c.code for c in (await s.execute(select(Crop))).scalars()}
    s.add_all([Crop(code=c, name_en=e, name_mr=m, category=cat) for c, e, m, cat in CROPS if c not in existing])
    await s.flush()
    cmap = {c.code: c.id for c in (await s.execute(select(Crop))).scalars()}
    if not (await s.execute(select(CropReference.id).limit(1))).first():
        for code, (tmin, tmax, rmin, rmax, lmin, lmax, men, mmr) in REFERENCES.items():
            s.add(CropReference(crop_id=cmap[code], storage_temp_c_min=tmin, storage_temp_c_max=tmax, storage_rh_min=rmin,
                                storage_rh_max=rmax, storage_life_days_min=lmin, storage_life_days_max=lmax,
                                maturity_indicators_en=men, maturity_indicators_mr=mmr, source_name=HB66[0],
                                source_url=HB66[1], source_citation=HB66[2], status="draft", version=1))
    for item in INDIAN_REFERENCES:
        values = dict(item)
        crop_id = cmap[values.pop("crop")]
        variety = values.get("variety")
        exists = (await s.execute(select(CropReference.id).where(CropReference.crop_id == crop_id,
            CropReference.variety == variety, CropReference.source_name == values["source_name"]))).first()
        if not exists:
            s.add(CropReference(crop_id=crop_id, status="verified", version=1, verified_at=now_utc(), last_reviewed_at=date.today(), **values))
    await s.commit()


DEMO_USERS = [  # clerk ids prefixed demo_ can never sign in
    ("demo_farmer_1", "Ramesh Patil (Demo)", "farmer", "NSK", "9800000001"),
    ("demo_farmer_2", "Sunita Jadhav (Demo)", "farmer", "NSK", "9800000002"),
    ("demo_farmer_3", "Vijay Shinde (Demo)", "farmer", "PUN", "9800000003"),
    ("demo_farmer_4", "Anita Pawar (Demo)", "farmer", "SOL", "9800000004"),
    ("demo_trader_1", "Kisan Agro Traders (Demo)", "trader", "NSK", "9800000011"),
    ("demo_trader_2", "Sahyadri Fresh Exports (Demo)", "trader", "PUN", "9800000012"),
    ("demo_manager_1", "Nashik Cold Chain (Demo)", "storage_manager", "NSK", "9800000021"),
]
EXTRA_USERS = [
    ("demo_farmer_5", "Prakash More (Demo)", "farmer", "PUN", "9800000005"),
    ("demo_trader_3", "Vidarbha Agro Mart (Demo)", "trader", "NAG", "9800000013"),
    ("demo_manager_2", "Pune Fresh Storage (Demo)", "storage_manager", "PUN", "9800000022"),
    ("demo_admin_1", "FarmGrow Admin (Demo)", "admin", "PUN", "9800000099"),
]


async def reset_demo(s) -> None:
    """Remove EVERY demo-world record (users flagged is_demo and everything they own or touched), in FK-safe order.
    Real users' records are never touched: every statement is scoped to demo user ids / demo facilities."""
    from sqlalchemy import text
    demo_ids = [u.id for u in (await s.execute(select(User).where(User.is_demo.is_(True)))).scalars()]
    if not demo_ids:
        return
    p = {"d": demo_ids}
    FAC = "select id from storage_facilities where manager_id = any(:d)"
    BOOK = f"select id from storage_bookings where requester_id = any(:d) or facility_id in ({FAC})"
    LOT = f"select id from storage_lots where booking_id in ({BOOK})"
    REQ = "select id from buyer_requirements where trader_id = any(:d)"
    POOL = f"select id from collective_pools where requirement_id in ({REQ})"
    OFFER = "select id from offers where farmer_id = any(:d) or trader_id = any(:d)"
    for sql in [
        "delete from assistant_messages where user_id = any(:d)",
        "delete from notifications where user_id = any(:d)",
        "delete from audit_logs where actor_id = any(:d)",
        "delete from deals where farmer_id = any(:d) or trader_id = any(:d)",
        f"delete from offer_revisions where offer_id in ({OFFER})",
        f"delete from offers where id in ({OFFER})",
        f"delete from pool_contributions where farmer_id = any(:d) or pool_id in ({POOL})",
        f"delete from collective_pools where id in ({POOL})",
        f"delete from storage_alerts where facility_id in ({FAC}) or booking_id in ({BOOK}) or lot_id in ({LOT})",
        f"delete from storage_movements where lot_id in ({LOT})",
        f"delete from inspections where lot_id in ({LOT})",
        f"delete from storage_lots where id in ({LOT})",
        f"delete from storage_bookings where id in ({BOOK})",
        f"delete from storage_chambers where facility_id in ({FAC})",
        f"delete from storage_facilities where id in ({FAC})",
        "delete from buyer_requirements where trader_id = any(:d)",
        "delete from harvest_listings where farmer_id = any(:d)",
        "delete from harvest_declarations where farmer_id = any(:d)",
        "delete from market_prices where source = 'demo'",
        "delete from farmer_profiles where user_id = any(:d)",
        "delete from trader_profiles where user_id = any(:d)",
        "delete from users where id = any(:d)",
    ]:
        await s.execute(text(sql), p)
    await s.commit()


DEMO_DETAILS = {
    "farmer": {"pincode": "422303", "main_crops": ["Onion", "Grapes"]},
    "trader": {"business_type": "wholesaler", "city": "Nashik", "address": "Demo address, APMC yard", "commodities": ["Onion", "Tomato", "Potato"]},
    "storage_manager": {"facility_name": "Nashik Cold Chain (Demo)", "storage_type": "cold", "city": "Pimpalgaon",
                        "address": "Demo address, Mumbai-Agra highway", "supported_commodities": ["Onion", "Grapes", "Potato"], "capacity_tonnes": 1200},
}


async def fill_demo_details(s) -> None:
    for u in (await s.execute(select(User).where(User.is_demo.is_(True)))).scalars():
        if not u.details and u.role in DEMO_DETAILS:
            u.details = DEMO_DETAILS[u.role]
    await s.commit()


async def seed_demo(s) -> None:
    if (await s.execute(select(User.id).where(User.is_demo.is_(True)).limit(1))).first():
        return
    from lib.helpers import now_utc
    dmap = {d.code: d.id for d in (await s.execute(select(District))).scalars()}
    cmap = {c.code: c.id for c in (await s.execute(select(Crop))).scalars()}
    mmap = {m.name_en: m.id for m in (await s.execute(select(Market))).scalars()}
    users = {}
    for cid, name, role, dist, phone in DEMO_USERS:
        u = User(clerk_user_id=cid, full_name=name, role=role, district_id=dmap[dist], phone=phone,
                 email=None, is_demo=True, env="preview", onboarded_at=now_utc())
        s.add(u)
        users[cid] = u
    await s.flush()
    for cid, u in users.items():
        if u.role == "farmer":
            s.add(FarmerProfile(user_id=u.id, village="Demo village", land_acres=5))
        elif u.role == "trader":
            s.add(TraderProfile(user_id=u.id, business_name=u.full_name, verification_status="verified", verified_at=now_utc()))
    t = date.today()
    f1, f2, f3, f4 = (users[f"demo_farmer_{i}"] for i in range(1, 5))
    tr1, tr2 = users["demo_trader_1"], users["demo_trader_2"]
    s.add_all([
        HarvestListing(farmer_id=f1.id, crop_id=cmap["onion"], variety="Red (Nashik)", grade="A", total_qty_kg=8000,
                       asking_price_per_qtl=2100, available_from=t + timedelta(days=2), available_to=t + timedelta(days=25),
                       district_id=dmap["NSK"], pickup_location="Niphad", is_demo=True),
        HarvestListing(farmer_id=f2.id, crop_id=cmap["onion"], variety="Red (Nashik)", grade="B", total_qty_kg=5000,
                       asking_price_per_qtl=1850, available_from=t, available_to=t + timedelta(days=20),
                       district_id=dmap["NSK"], pickup_location="Lasalgaon", is_demo=True),
        HarvestListing(farmer_id=f3.id, crop_id=cmap["tomato"], variety="Hybrid", grade="A", total_qty_kg=3000,
                       asking_price_per_qtl=1400, available_from=t + timedelta(days=1), available_to=t + timedelta(days=7),
                       district_id=dmap["PUN"], pickup_location="Narayangaon", is_demo=True),
        HarvestListing(farmer_id=f4.id, crop_id=cmap["pomegranate"], variety="Bhagwa", grade="A", total_qty_kg=4000,
                       asking_price_per_qtl=9000, available_from=t + timedelta(days=5), available_to=t + timedelta(days=30),
                       district_id=dmap["SOL"], pickup_location="Sangola", is_demo=True),
        HarvestDeclaration(farmer_id=f1.id, crop_id=cmap["grapes"], variety="Thompson Seedless", expected_qty_kg=12000,
                           expected_from=t + timedelta(days=40), expected_to=t + timedelta(days=55), expected_grade="A",
                           district_id=dmap["NSK"], is_demo=True),
        HarvestDeclaration(farmer_id=f2.id, crop_id=cmap["onion"], variety="Red (Nashik)", expected_qty_kg=10000,
                           expected_from=t + timedelta(days=21), expected_to=t + timedelta(days=35), expected_grade="A",
                           district_id=dmap["NSK"], is_demo=True),
    ])
    r1 = BuyerRequirement(trader_id=tr1.id, crop_id=cmap["onion"], variety="Red (Nashik)", grade="A", required_qty_kg=25000,
                          min_contribution_kg=1000, target_price_per_qtl=2000, delivery_district_id=dmap["NSK"],
                          delivery_from=t + timedelta(days=10), delivery_to=t + timedelta(days=30), allow_collective=True,
                          notes="Demo collective order: export-grade red onion, 45mm+.", is_demo=True)
    r2 = BuyerRequirement(trader_id=tr2.id, crop_id=cmap["tomato"], grade="A", required_qty_kg=2000, target_price_per_qtl=1350,
                          delivery_district_id=dmap["PUN"], delivery_from=t + timedelta(days=1), delivery_to=t + timedelta(days=10),
                          notes="Demo requirement for Pune retail chain.", is_demo=True)
    s.add_all([r1, r2])
    await s.flush()
    s.add(CollectivePool(requirement_id=r1.id, target_qty_kg=25000, min_contribution_kg=1000, commit_deadline=r1.delivery_from - timedelta(days=1)))
    f = StorageFacility(manager_id=users["demo_manager_1"].id, name="Nashik Cold Chain — Pimpalgaon (Demo)",
                        address="MIDC Road, Pimpalgaon Baswant, Nashik", district_id=dmap["NSK"], facility_type="cold",
                        contact_phone="9800000021", description="Demo facility for onions and grapes.",
                        rate_per_tonne_month=450, min_duration_days=30, status="approved", is_demo=True)
    s.add(f)
    await s.flush()
    s.add_all([StorageChamber(facility_id=f.id, name="Chamber A (Onion)", capacity_kg=200000, temp_c_min=0, temp_c_max=2),
               StorageChamber(facility_id=f.id, name="Chamber B (Grapes)", capacity_kg=80000, temp_c_min=-1, temp_c_max=1)])
    for crop, market, mn, mx, md in [("onion", "Lasalgaon", 1500, 2400, 2050), ("onion", "Pimpalgaon Baswant", 1450, 2350, 2000),
                                     ("tomato", "Pune (Gultekdi)", 800, 1600, 1250), ("pomegranate", "Solapur", 4000, 12000, 8500),
                                     ("orange", "Nagpur (Kalamna)", 2500, 4200, 3400)]:
        s.add(MarketPrice(crop_id=cmap[crop], market_id=mmap[market], variety="", price_date=t - timedelta(days=1),
                          min_price=mn, max_price=mx, modal_price=md, source="demo",
                          source_ref="DEMO DATA — illustrative figure, not a real market price"))
    await s.commit()


async def seed_demo_extra(s) -> None:
    """Idempotent additions for the mentor demo (more users, 2nd facility, sample offer and booking)."""
    from lib.helpers import now_utc
    from models.orm import Offer, OfferRevision, StorageBooking
    if (await s.execute(select(User.id).where(User.clerk_user_id == "demo_admin_1"))).first():
        return
    dmap = {d.code: d.id for d in (await s.execute(select(District))).scalars()}
    cmap = {c.code: c.id for c in (await s.execute(select(Crop))).scalars()}
    u = {}
    for cid, name, role, dist, phone in EXTRA_USERS:
        x = User(clerk_user_id=cid, full_name=name, role=role, district_id=dmap[dist], phone=phone, is_demo=True, env="preview", onboarded_at=now_utc())
        s.add(x); u[cid] = x
    await s.flush()
    s.add(FarmerProfile(user_id=u["demo_farmer_5"].id, village="Demo village", land_acres=4))
    s.add(TraderProfile(user_id=u["demo_trader_3"].id, business_name=u["demo_trader_3"].full_name, verification_status="verified", verified_at=now_utc()))
    t = date.today()
    s.add(HarvestListing(farmer_id=u["demo_farmer_5"].id, crop_id=cmap["potato"], variety="Kufri Jyoti", grade="A", total_qty_kg=6000,
                         asking_price_per_qtl=1500, available_from=t + timedelta(days=3), available_to=t + timedelta(days=30), district_id=dmap["PUN"], pickup_location="Manchar", is_demo=True))
    s.add(BuyerRequirement(trader_id=u["demo_trader_3"].id, crop_id=cmap["potato"], grade="A", required_qty_kg=5000, target_price_per_qtl=1450,
                           delivery_district_id=dmap["PUN"], delivery_from=t + timedelta(days=5), delivery_to=t + timedelta(days=25), notes="Demo requirement for Nagpur wholesale.", is_demo=True))
    f2 = StorageFacility(manager_id=u["demo_manager_2"].id, name="Pune Fresh Storage — Chakan (Demo)", address="Chakan MIDC, Pune", district_id=dmap["PUN"],
                         facility_type="cold", contact_phone="9800000022", description="Demo facility for potatoes and tomatoes.", rate_per_tonne_month=520, min_duration_days=15, status="approved", is_demo=True)
    s.add(f2); await s.flush()
    s.add(StorageChamber(facility_id=f2.id, name="Chamber 1 (Potato)", capacity_kg=150000, temp_c_min=4, temp_c_max=8))
    # Sample negotiation: demo trader 1 -> demo farmer 1 onion listing, countered by farmer (trader to respond)
    f1 = (await s.execute(select(User).where(User.clerk_user_id == "demo_farmer_1"))).scalar_one()
    tr1 = (await s.execute(select(User).where(User.clerk_user_id == "demo_trader_1"))).scalar_one()
    lst = (await s.execute(select(HarvestListing).where(HarvestListing.farmer_id == f1.id))).scalars().first()
    o = Offer(listing_id=lst.id, farmer_id=f1.id, trader_id=tr1.id, crop_id=lst.crop_id, status="countered", current_revision=2, last_actor_id=f1.id, expires_at=now_utc() + timedelta(days=7), is_demo=True)
    s.add(o); await s.flush()
    s.add_all([OfferRevision(offer_id=o.id, revision_no=1, proposed_by=tr1.id, qty_kg=3000, price_per_qtl=1900, message="Demo: can pick up from Niphad next week."),
               OfferRevision(offer_id=o.id, revision_no=2, proposed_by=f1.id, qty_kg=3000, price_per_qtl=2050, message="Demo: grade A, 50mm+ bulbs.")])
    # Second offer awaiting the farmer
    f3 = (await s.execute(select(User).where(User.clerk_user_id == "demo_farmer_2"))).scalar_one()
    l3 = (await s.execute(select(HarvestListing).where(HarvestListing.farmer_id == f3.id))).scalars().first()
    o2 = Offer(listing_id=l3.id, farmer_id=f3.id, trader_id=tr1.id, crop_id=l3.crop_id, status="pending", current_revision=1, last_actor_id=tr1.id, expires_at=now_utc() + timedelta(days=7), is_demo=True)
    s.add(o2); await s.flush()
    s.add(OfferRevision(offer_id=o2.id, revision_no=1, proposed_by=tr1.id, qty_kg=2000, price_per_qtl=1800, message="Demo offer."))
    o3 = Offer(listing_id=lst.id, farmer_id=f1.id, trader_id=u["demo_trader_3"].id, crop_id=lst.crop_id, status="pending", current_revision=1, last_actor_id=u["demo_trader_3"].id, expires_at=now_utc() + timedelta(days=7), is_demo=True)
    s.add(o3); await s.flush()
    s.add(OfferRevision(offer_id=o3.id, revision_no=1, proposed_by=u["demo_trader_3"].id, qty_kg=1500, price_per_qtl=1950, message="Demo offer for Nagpur market."))
    # Booking request waiting for demo manager 1
    fac1 = (await s.execute(select(StorageFacility).where(StorageFacility.name.like("Nashik Cold Chain%")))).scalars().first()
    ch1 = (await s.execute(select(StorageChamber).where(StorageChamber.facility_id == fac1.id))).scalars().first()
    s.add(StorageBooking(facility_id=fac1.id, chamber_id=ch1.id, requester_id=f3.id, crop_id=cmap["onion"], qty_kg=10000, start_date=t + timedelta(days=2),
                         end_date=t + timedelta(days=92), rate_per_tonne_month=fac1.rate_per_tonne_month, estimated_cost=13500, status="requested",
                         requester_note="Demo booking request.", is_demo=True))
    from models.orm import Notification
    mgr1 = (await s.execute(select(User).where(User.clerk_user_id == "demo_manager_1"))).scalar_one()
    s.add_all([
        Notification(user_id=f1.id, type="offer_received", params={"name": u["demo_trader_3"].full_name, "qty": 1500, "price": 1950}, link_path=f"/app/offers/{o3.id}"),
        Notification(user_id=f1.id, type="harvest_reminder", params={"crop": "Onion", "date": str(t + timedelta(days=5)), "days": 5}, link_path="/app/harvests"),
        Notification(user_id=tr1.id, type="offer_countered", params={"name": f1.full_name, "qty": 3000, "price": 2050}, link_path=f"/app/offers/{o.id}"),
        Notification(user_id=f3.id, type="offer_received", params={"name": tr1.full_name, "qty": 2000, "price": 1800}, link_path=f"/app/offers/{o2.id}"),
        Notification(user_id=mgr1.id, type="booking_requested", params={"name": f3.full_name, "qty": 10000, "facility": fac1.name}, link_path="/app/storage/bookings"),
    ])
    await s.commit()


async def main() -> None:
    async with SessionLocal() as s:
        await seed_reference(s)
        if "--reset-demo" in sys.argv:
            await reset_demo(s)
        await seed_demo(s)
        await seed_demo_extra(s)
        await fill_demo_details(s)
    import seed_storage_demo
    await seed_storage_demo.main()
    print("seed complete")


if __name__ == "__main__":
    asyncio.run(main())
