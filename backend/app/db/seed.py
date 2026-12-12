from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.ai.embeddings import embed_text
from app.core.security import hash_password
from app.db.models import (
    Incident,
    KnowledgeChunk,
    Route,
    RouteStop,
    Shuttle,
    Stop,
    User,
)


KNOWLEDGE_DOCS = [
    (
        "Campus Shuttle Operating Hours & Peak Headways",
        "policy",
        "CampusFlow shuttles operate Monday through Friday from 07:00 to 23:00 and weekends from 08:30 to 21:00. "
        "Route R1 (Academic Core Loop) runs every 8 minutes during peak hours (08:00-11:00 and 15:00-18:00) and every 12 minutes off-peak. "
        "Route R2 (Hostel-Library Express) runs every 10 minutes connecting North Hostels, Central Library, and Engineering Block. "
        "Route R3 (Research Park & Metro Connector) runs every 15 minutes linking Main Gate Metro Station, Innovation Hub, and Sports Complex.",
    ),
    (
        "Wheelchair & Accessibility Mobility Policy",
        "accessibility",
        "All CampusFlow Route R1 and Route R2 shuttles are low-floor wheelchair-accessible vehicles equipped with hydraulic ramps and two securement bays. "
        "Students requiring priority wheelchair pickup can select 'Wheelchair Accessible' when booking a ride; dispatch automatically prioritizes vehicles EV-101 and EV-102 with an average pickup wait under 7 minutes.",
    ),
    (
        "Night-Safe Escort & Late-Hour Transit Protocol",
        "safety",
        "After 21:00, riders traveling between Central Library, Engineering Block, and North Hostels can request a point-to-point Night-Safe Shuttle via the Ride Request workflow. "
        "Drivers verify student ID before boarding and wait until riders enter hostel gates. Emergency dispatch hotline is available at Campus Security Desk.",
    ),
    (
        "Weather & Construction Disruption Guidelines",
        "disruptions",
        "During heavy rain or campus roadwork, shuttles may incur 5 to 12 minute delays. "
        "When an active incident is reported on Route R3 near Main Gate Metro Station, riders heading to Engineering Block should transfer at Central Library onto Route R1 or Route R2.",
    ),
    (
        "Campus Fare, Student Pass & Guest Rules",
        "policy",
        "All registered students, faculty, and staff ride CampusFlow shuttles free of charge using their digital campus ID. "
        "Each rider may hold one active on-demand ride request at a time and may cancel a pending or assigned request without penalty.",
    ),
]


def seed_database(db: Session) -> None:
    """Idempotently seed demo users, stops, routes, shuttles, incidents, and vector knowledge base."""
    if db.query(User).first() is not None:
        return

    admin = User(
        email="admin@campus.edu",
        full_name="Dr. Meera Nair (Transit Admin)",
        password_hash=hash_password("Admin@123"),
        role="admin",
    )
    driver = User(
        email="driver@campus.edu",
        full_name="Rohan Verma (Lead Driver)",
        password_hash=hash_password("Driver@123"),
        role="driver",
    )
    student = User(
        email="student@campus.edu",
        full_name="Aarav Sharma (Student)",
        password_hash=hash_password("Student@123"),
        role="student",
    )
    db.add_all([admin, driver, student])
    db.flush()

    stops_data = [
        ("MG", "Main Gate & Metro Station", "South Entrance", 12.9716, 77.5946, True),
        ("LIB", "Central Library", "Academic Core", 12.9742, 77.5961, True),
        ("ENG", "Engineering Block", "Academic Core", 12.9760, 77.5980, True),
        ("NH", "North Hostels", "Residential", 12.9791, 77.5955, True),
        ("IH", "Innovation & Research Hub", "East Campus", 12.9752, 77.6020, True),
        ("SC", "Sports Complex", "West Campus", 12.9728, 77.5905, True),
    ]
    stops: dict[str, Stop] = {}
    for code, name, zone, lat, lng, acc in stops_data:
        stop = Stop(
            code=code,
            name=name,
            zone=zone,
            latitude=lat,
            longitude=lng,
            wheelchair_accessible=acc,
        )
        db.add(stop)
        stops[code] = stop
    db.flush()

    r1 = Route(
        code="R1",
        name="Academic Core Loop",
        description="High-frequency electric shuttle circling Main Gate, Central Library, Engineering Block, and Sports Complex.",
        headway_minutes=8,
        wheelchair_accessible=True,
    )
    r2 = Route(
        code="R2",
        name="Hostel-Library Express",
        description="Direct commuter link between North Hostels, Central Library, and Engineering Block.",
        headway_minutes=10,
        wheelchair_accessible=True,
    )
    r3 = Route(
        code="R3",
        name="Research Park & Metro Connector",
        description="Connects Main Gate Metro Station, Innovation & Research Hub, Engineering Block, and North Hostels.",
        headway_minutes=15,
        wheelchair_accessible=False,
    )
    db.add_all([r1, r2, r3])
    db.flush()

    route_stop_map = [
        (r1, [("MG", 1, 0), ("LIB", 2, 4), ("ENG", 3, 8), ("SC", 4, 13)]),
        (r2, [("NH", 1, 0), ("LIB", 2, 5), ("ENG", 3, 9)]),
        (r3, [("MG", 1, 0), ("IH", 2, 6), ("ENG", 3, 11), ("NH", 4, 17)]),
    ]
    for route, entries in route_stop_map:
        for stop_code, order, mins in entries:
            db.add(
                RouteStop(
                    route_id=route.id,
                    stop_id=stops[stop_code].id,
                    stop_order=order,
                    minutes_from_start=mins,
                )
            )

    shuttles = [
        Shuttle(
            vehicle_code="EV-101",
            route_id=r1.id,
            driver_id=driver.id,
            capacity=28,
            current_occupancy=12,
            wheelchair_accessible=True,
            status="active",
        ),
        Shuttle(
            vehicle_code="EV-102",
            route_id=r2.id,
            driver_id=driver.id,
            capacity=24,
            current_occupancy=9,
            wheelchair_accessible=True,
            status="active",
        ),
        Shuttle(
            vehicle_code="EV-203",
            route_id=r3.id,
            driver_id=driver.id,
            capacity=32,
            current_occupancy=18,
            wheelchair_accessible=False,
            status="active",
        ),
    ]
    db.add_all(shuttles)

    db.add(
        Incident(
            route_id=r3.id,
            reported_by_id=driver.id,
            severity="medium",
            title="East Gate Signal Maintenance",
            description="Traffic cones near Innovation Hub causing a 6-minute delay on Route R3.",
            delay_minutes=6,
            is_active=True,
        )
    )

    for title, category, content in KNOWLEDGE_DOCS:
        vec = embed_text(f"{title}. {content}")
        db.add(
            KnowledgeChunk(
                source_title=title,
                category=category,
                content=content,
                embedding_json=json.dumps(vec),
            )
        )

    db.commit()
