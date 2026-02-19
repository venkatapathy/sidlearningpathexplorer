"""Pydantic models for Course and filters."""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class TrainingDeliveryHours(BaseModel):
    theory: Optional[str] = None
    practical: Optional[str] = None


class CourseSummary(BaseModel):
    code: str
    title: str
    sector: Optional[str] = None
    level: Optional[str] = None
    min_hours: Optional[int] = None
    max_hours: Optional[int] = None
    valid_till: Optional[str] = None


class CourseDetail(CourseSummary):
    description: Optional[str] = None
    version: Optional[str] = None
    originally_approved: Optional[str] = None
    awarding_body: Optional[str] = None
    certifying_bodies: Optional[str] = None
    proposed_occupation: Optional[str] = None
    progression_pathway: Optional[str] = None
    qualification_adopted: Optional[str] = None
    training_delivery_hours: Optional[Dict[str, Any]] = None


class CourseFilters(BaseModel):
    sector: Optional[str] = None
    level: Optional[str] = None
    occupation: Optional[str] = None
    awarding_body: Optional[str] = None
    q: Optional[str] = None
