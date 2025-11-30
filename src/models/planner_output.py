"""Typed schema for the PlannerAgent JSON response."""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, ConfigDict


class AssignedResources(BaseModel):
    """Resources each region receives in the plan."""

    model_config = ConfigDict(extra="allow")

    medical_teams: int
    rescue_teams: int
    supply_drops: List[str]
    transport: str


class RegionPlan(BaseModel):
    """Single entry in the planner response."""

    model_config = ConfigDict(extra="allow")

    region: str
    priority_rank: int
    priority_score: float
    assigned_resources: AssignedResources
    deployment_hub: str
    estimated_coverage: float
    timeline: str


class PlannerAgentOutput(BaseModel):
    """Top-level response schema consumed by downstream agents."""

    model_config = ConfigDict(extra="allow")

    incident_id: str
    response_plan: List[RegionPlan]
    total_regions_in_plan: int
    uncovered_regions: List[str]
    resource_utilization: float
