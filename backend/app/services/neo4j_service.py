"""Neo4j driver, schema, and queries for courses and vector search."""
from __future__ import annotations

import json
from typing import Any, List, Optional

from neo4j import AsyncGraphDatabase
from app.config import Settings

# Module-level driver and session holder
_driver = None


def get_driver():
    global _driver
    if _driver is None:
        s = Settings()
        _driver = AsyncGraphDatabase.driver(
            s.neo4j_uri,
            auth=(s.neo4j_user, s.neo4j_password),
        )
    return _driver


async def close_driver():
    global _driver
    if _driver is not None:
        await _driver.close()
        _driver = None


async def ensure_constraints_and_indexes(driver):
    """Create unique constraint on Course.code and optional vector index."""
    async with driver.session() as session:
        await session.run(
            "CREATE CONSTRAINT course_code IF NOT EXISTS FOR (c:Course) REQUIRE c.code IS UNIQUE"
        )
        # Vector index (Neo4j 5.11+); skip if not supported
        try:
            await session.run("""
                CREATE VECTOR INDEX course_embedding IF NOT EXISTS
                FOR (c:Course) ON (c.embedding)
                OPTIONS {indexConfig: {
                    `vector.dimensions`: 1536,
                    `vector.similarity_function`: 'cosine'
                }}
            """)
        except Exception:
            pass


class Neo4jService:
    def __init__(self):
        self._driver = get_driver()

    async def list_courses(
        self,
        sector: Optional[str] = None,
        level: Optional[str] = None,
        occupation: Optional[str] = None,
        awarding_body: Optional[str] = None,
        query: Optional[str] = None,
    ) -> List[dict]:
        """List courses with optional filters."""
        conditions = []
        params: dict[str, Any] = {}
        if sector:
            conditions.append("sector.name = $sector")
            params["sector"] = sector
        if level:
            conditions.append("lvl.name = $level")
            params["level"] = level
        if occupation:
            conditions.append("occ.name = $occupation")
            params["occupation"] = occupation
        if awarding_body:
            conditions.append("award.name = $awarding_body")
            params["awarding_body"] = awarding_body
        if query:
            conditions.append(
                "(c.title CONTAINS $q OR c.description CONTAINS $q)"
            )
            params["q"] = query

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        cypher = f"""
        MATCH (c:Course)
        OPTIONAL MATCH (c)-[:BELONGS_TO_SECTOR]->(sector:Sector)
        OPTIONAL MATCH (c)-[:HAS_LEVEL]->(lvl:Level)
        OPTIONAL MATCH (c)-[:LEADS_TO_OCCUPATION]->(occ:Occupation)
        OPTIONAL MATCH (c)-[:AWARDED_BY]->(award:Organization)
        {where_clause}
        RETURN c.code AS code, c.title AS title,
               sector.name AS sector, lvl.name AS level,
               c.minNotationalHours AS min_hours, c.maxNotationalHours AS max_hours,
               c.validTill AS valid_till
        ORDER BY c.title
        LIMIT 200
        """
        async with self._driver.session() as session:
            result = await session.run(cypher, params)
            return [dict(record) for record in await result.data()]

    async def get_course_by_code(self, code: str) -> Optional[dict]:
        """Get one course with all related entities."""
        cypher = """
        MATCH (c:Course {code: $code})
        OPTIONAL MATCH (c)-[:BELONGS_TO_SECTOR]->(sector:Sector)
        OPTIONAL MATCH (c)-[:HAS_LEVEL]->(lvl:Level)
        OPTIONAL MATCH (c)-[:AWARDED_BY]->(award:Organization)
        OPTIONAL MATCH (c)-[:CERTIFIED_BY]->(cert:Organization)
        OPTIONAL MATCH (c)-[:LEADS_TO_OCCUPATION]->(occ:Occupation)
        OPTIONAL MATCH (c)-[:HAS_PROGRESSION_PATHWAY]->(pp:ProgressionPathway)
        OPTIONAL MATCH (c)-[:PART_OF_QUALIFICATION]->(qc:QualificationCategory)
        RETURN c.code AS code, c.title AS title, c.description AS description,
               c.minNotationalHours AS min_hours, c.maxNotationalHours AS max_hours,
               c.version AS version, c.originallyApproved AS originally_approved,
               c.validTill AS valid_till,
               c.trainingDeliveryHours AS training_delivery_hours,
               sector.name AS sector, lvl.name AS level,
               award.name AS awarding_body,
               cert.name AS certifying_bodies,
               occ.name AS proposed_occupation,
               pp.name AS progression_pathway,
               qc.name AS qualification_adopted
        """
        async with self._driver.session() as session:
            result = await session.run(cypher, {"code": code})
            record = await result.single()
            if not record:
                return None
            d = dict(record)
            if isinstance(d.get("training_delivery_hours"), str):
                try:
                    d["training_delivery_hours"] = json.loads(d["training_delivery_hours"])
                except Exception:
                    pass
            return d

    async def vector_search(self, embedding: List[float], top_k: int = 5) -> List[dict]:
        """Return top-k courses by embedding similarity. Falls back to no results if no index."""
        try:
            cypher = """
            CALL db.index.vector.queryNodes('course_embedding', $k, $embedding)
            YIELD node AS c, score
            WITH c, score
            OPTIONAL MATCH (c)-[:BELONGS_TO_SECTOR]->(sector:Sector)
            OPTIONAL MATCH (c)-[:HAS_LEVEL]->(lvl:Level)
            OPTIONAL MATCH (c)-[:LEADS_TO_OCCUPATION]->(occ:Occupation)
            RETURN c.code AS code, c.title AS title, c.description AS description,
                   sector.name AS sector, lvl.name AS level, occ.name AS occupation,
                   score
            ORDER BY score DESC
            LIMIT $k
            """
            async with self._driver.session() as session:
                result = await session.run(
                    cypher,
                    {"embedding": embedding, "k": top_k},
                )
                return [dict(r) for r in await result.data()]
        except Exception:
            return []

    async def get_filter_options(self) -> dict[str, list[str]]:
        """Return distinct sector, level, occupation, awarding_body for filter dropdowns."""
        cypher = """
        MATCH (c:Course)
        OPTIONAL MATCH (c)-[:BELONGS_TO_SECTOR]->(sector:Sector)
        OPTIONAL MATCH (c)-[:HAS_LEVEL]->(lvl:Level)
        OPTIONAL MATCH (c)-[:LEADS_TO_OCCUPATION]->(occ:Occupation)
        OPTIONAL MATCH (c)-[:AWARDED_BY]->(award:Organization)
        WITH collect(DISTINCT sector.name) AS sectors,
             collect(DISTINCT lvl.name) AS levels,
             collect(DISTINCT occ.name) AS occupations,
             collect(DISTINCT award.name) AS awarding_bodies
        RETURN [x IN sectors WHERE x IS NOT NULL] AS sectors,
               [x IN levels WHERE x IS NOT NULL] AS levels,
               [x IN occupations WHERE x IS NOT NULL] AS occupations,
               [x IN awarding_bodies WHERE x IS NOT NULL] AS awarding_bodies
        """
        async with self._driver.session() as session:
            result = await session.run(cypher)
            record = await result.single()
            if not record:
                return {"sectors": [], "levels": [], "occupations": [], "awarding_bodies": []}
            r = dict(record)
            return {
                "sectors": sorted(r.get("sectors") or []),
                "levels": sorted(r.get("levels") or []),
                "occupations": sorted(r.get("occupations") or []),
                "awarding_bodies": sorted(r.get("awarding_bodies") or []),
            }


_neo4j_service: Optional[Neo4jService] = None


def get_neo4j_service() -> Neo4jService:
    global _neo4j_service
    if _neo4j_service is None:
        _neo4j_service = Neo4jService()
    return _neo4j_service
