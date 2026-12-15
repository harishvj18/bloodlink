"""Seed demo data for BloodLink. Safe to re-run; tops up phase-2 demo data if missing."""

from app.services.seed_service import (
    DEMO_PASSWORD_ADMIN,
    DEMO_PASSWORD_DONOR,
    DEMO_PASSWORD_HOSPITAL,
    DONORS,
    seed_demo_data,
)


def seed() -> None:
    seed_demo_data(print_output=True)


if __name__ == "__main__":
    seed()
