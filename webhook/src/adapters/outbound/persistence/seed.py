"""Idempotent menu CSV seed utility (must be invoked explicitly, never on import)."""

import csv
from decimal import Decimal
from pathlib import Path

from src.domain.entities.menu_item import MenuItem
from src.domain.ports.outbound.repositories import UnitOfWorkPort
from src.domain.value_objects.money import Money


def load_menu_csv(csv_path: Path) -> list[MenuItem]:
    """Read menu items from a UTF-8 CSV file."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Menu CSV not found at {csv_path}")

    items: list[MenuItem] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            raw_id = int(row["id"])
            raw_availability = str(row.get("availability", "true")).strip().lower()
            available = raw_availability in {"true", "1", "yes", "si", "sí"}
            items.append(
                MenuItem(
                    id=raw_id,
                    name=row["name"].strip(),
                    category=row["category"].strip(),
                    description=(row.get("description") or "").strip(),
                    price=Money(Decimal(row["price"].strip()), "MXN"),
                    availability=available,
                )
            )
    return items


def seed_menu_from_csv(uow: UnitOfWorkPort, csv_path: Path) -> int:
    """Idempotently upsert menu items from CSV into the repository."""
    items = load_menu_csv(csv_path)
    with uow:
        changed = uow.menu.upsert_many(items)
        uow.commit()
    return changed


if __name__ == "__main__":
    from src.config.container import build_container

    container = build_container()
    count = seed_menu_from_csv(container.create_uow(), container.settings.menu_csv_path)
    print(f"Seed completed cleanly. Inserted/updated rows: {count}")
