"""Aggregates all v1 routers under a single APIRouter."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import auth, billing, experiences, generation, jobs, profile, system

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(experiences.router)
api_router.include_router(jobs.router)
api_router.include_router(generation.router)
api_router.include_router(billing.router)
