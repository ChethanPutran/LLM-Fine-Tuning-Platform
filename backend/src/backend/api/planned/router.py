"""All planned routes in one router. main.py includes it after every implemented router, so a real route always wins."""

from fastapi import APIRouter

from backend.api.planned import admin, data_train, home_build, ship, studio

router = APIRouter()
for module in (home_build, data_train, studio, ship, admin):
    router.include_router(module.router)
