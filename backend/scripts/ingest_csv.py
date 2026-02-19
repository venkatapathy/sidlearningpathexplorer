"""Load sample_courses.csv into Neo4j and create embeddings. Run from repo root with backend on PYTHONPATH."""
import csv
import json
import os
import sys
from pathlib import Path

# Add backend to path so app is importable
backend = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend))
os.chdir(backend)

from dotenv import load_dotenv
load_dotenv(backend.parent / ".env")

from neo4j import GraphDatabase
from app.config import Settings
from app.services.embedding_service import get_embedding


def parse_hours(s: str):
    if not s or not str(s).strip():
        return None
    s = str(s).strip().replace(",", "")
    try:
        return int("".join(c for c in s if c.isdigit()) or 0)
    except Exception:
        return None


def main():
    csv_path = backend.parent / "data" / "sample_courses.csv"
    if not csv_path.exists():
        print(f"CSV not found: {csv_path}")
        sys.exit(1)

    s = Settings()
    driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))

    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT course_code IF NOT EXISTS FOR (c:Course) REQUIRE c.code IS UNIQUE"
        )
        try:
            session.run("""
                CREATE VECTOR INDEX course_embedding IF NOT EXISTS
                FOR (c:Course) ON (c.embedding)
                OPTIONS {indexConfig: {
                    `vector.dimensions`: 1536,
                    `vector.similarity_function`: 'cosine'
                }}
            """)
        except Exception:
            pass

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    for row in rows:
        code = (row.get("Code") or "").strip()
        if not code:
            continue
        title = (row.get("Title") or "").strip()
        description = (row.get("Description") or "").strip()
        sector_name = (row.get("Sector Name") or "").strip()
        level_name = (row.get("Level") or "").strip()
        max_h = parse_hours(row.get("Maximum Notational Hours"))
        min_h = parse_hours(row.get("Minimum Notational Hours"))
        version = (row.get("Version") or "").strip()
        originally_approved = (row.get("Originally Approved") or "").strip()
        valid_till = (row.get("Valid Till") or "").strip()
        awarding_body = (row.get("Awarding Body") or "").strip()
        certifying_bodies = (row.get("Certifying Bodies") or "").strip()
        occupation_name = (row.get("Proposed Occupation") or "").strip()
        progression_pathway = (row.get("Progression Pathway") or "").strip()
        qualification_adopted = (row.get("Qualification Adopted") or "").strip()
        training_delivery = (row.get("Training Delivery Hour") or "").strip()
        if training_delivery and training_delivery.startswith("{"):
            try:
                training_delivery = json.loads(training_delivery)
            except Exception:
                training_delivery = {"raw": training_delivery}
        else:
            training_delivery = None

        text_for_embedding = f"{title} {description}".strip()
        embedding = get_embedding(text_for_embedding)

        with driver.session() as session:
            if sector_name:
                session.run(
                    "MERGE (s:Sector {name: $name})",
                    {"name": sector_name},
                )
            if level_name:
                session.run(
                    "MERGE (l:Level {name: $name})",
                    {"name": level_name},
                )
            if awarding_body:
                session.run(
                    "MERGE (o:Organization {name: $name})",
                    {"name": awarding_body},
                )
            if certifying_bodies and certifying_bodies != awarding_body:
                session.run(
                    "MERGE (o:Organization {name: $name})",
                    {"name": certifying_bodies},
                )
            if occupation_name:
                session.run(
                    "MERGE (o:Occupation {name: $name})",
                    {"name": occupation_name},
                )
            if progression_pathway:
                session.run(
                    "MERGE (p:ProgressionPathway {name: $name})",
                    {"name": progression_pathway},
                )
            if qualification_adopted:
                session.run(
                    "MERGE (q:QualificationCategory {name: $name})",
                    {"name": qualification_adopted},
                )

            session.run(
                """
                MERGE (c:Course {code: $code})
                SET c.title = $title, c.description = $description,
                    c.minNotationalHours = $min_h, c.maxNotationalHours = $max_h,
                    c.version = $version, c.originallyApproved = $originally_approved,
                    c.validTill = $valid_till, c.trainingDeliveryHours = $training_delivery,
                    c.embedding = $embedding
                """,
                {
                    "code": code,
                    "title": title,
                    "description": description,
                    "min_h": min_h,
                    "max_h": max_h,
                    "version": version or None,
                    "originally_approved": originally_approved or None,
                    "valid_till": valid_till or None,
                    "training_delivery": json.dumps(training_delivery) if isinstance(training_delivery, dict) else training_delivery,
                    "embedding": embedding,
                },
            )

            if sector_name:
                session.run(
                    """
                    MATCH (c:Course {code: $code}), (s:Sector {name: $sector})
                    MERGE (c)-[:BELONGS_TO_SECTOR]->(s)
                    """,
                    {"code": code, "sector": sector_name},
                )
            if level_name:
                session.run(
                    "MATCH (c:Course {code: $code}), (l:Level {name: $level}) MERGE (c)-[:HAS_LEVEL]->(l)",
                    {"code": code, "level": level_name},
                )
            if awarding_body:
                session.run(
                    "MATCH (c:Course {code: $code}), (o:Organization {name: $name}) MERGE (c)-[:AWARDED_BY]->(o)",
                    {"code": code, "name": awarding_body},
                )
            if certifying_bodies:
                session.run(
                    "MATCH (c:Course {code: $code}), (o:Organization {name: $name}) MERGE (c)-[:CERTIFIED_BY]->(o)",
                    {"code": code, "name": certifying_bodies},
                )
            if occupation_name:
                session.run(
                    "MATCH (c:Course {code: $code}), (o:Occupation {name: $name}) MERGE (c)-[:LEADS_TO_OCCUPATION]->(o)",
                    {"code": code, "name": occupation_name},
                )
            if progression_pathway:
                session.run(
                    "MATCH (c:Course {code: $code}), (p:ProgressionPathway {name: $name}) MERGE (c)-[:HAS_PROGRESSION_PATHWAY]->(p)",
                    {"code": code, "name": progression_pathway},
                )
            if qualification_adopted:
                session.run(
                    "MATCH (c:Course {code: $code}), (q:QualificationCategory {name: $name}) MERGE (c)-[:PART_OF_QUALIFICATION]->(q)",
                    {"code": code, "name": qualification_adopted},
                )

        print(f"Ingested: {code} - {title}")

    driver.close()
    print("Done.")


if __name__ == "__main__":
    main()
