"""Course search and detail API."""
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.course import CourseDetail, CourseSummary
from app.services.neo4j_service import get_neo4j_service

router = APIRouter()


@router.get("/filters")
async def get_filters():
    """Return distinct sector, level, occupation, awarding_body for filter dropdowns."""
    try:
        neo = get_neo4j_service()
        return await neo.get_filter_options()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/courses", response_model=List[CourseSummary])
async def list_courses(
    sector: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    occupation: Optional[str] = Query(None),
    awarding_body: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
):
    """List courses with optional filters."""
    try:
        neo = get_neo4j_service()
        items = await neo.list_courses(
            sector=sector,
            level=level,
            occupation=occupation,
            awarding_body=awarding_body,
            query=q,
        )
        return [CourseSummary(**x) for x in items]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/courses/{code}", response_model=CourseDetail)
async def get_course(code: str):
    """Get a single course by code."""
    try:
        neo = get_neo4j_service()
        course = await neo.get_course_by_code(code)
        if not course:
            raise HTTPException(status_code=404, detail=f"Course not found: {code}")
        return CourseDetail(**course)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
