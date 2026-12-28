"""Unit tests for SPEC-001: Hexagonal persistence, seed, storage, parser, and health."""

from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.adapters.outbound.documents.pypdf_parser import PyPDFParserAdapter
from src.adapters.outbound.persistence.database import normalize_database_url
from src.adapters.outbound.persistence.models import Base
from src.adapters.outbound.persistence.seed import seed_menu_from_csv
from src.adapters.outbound.storage.local_storage import LocalStorageAdapter
from src.config.container import build_container
from src.config.main import create_app
from src.config.settings import Settings
from src.domain.entities.cart import CartItem
from src.domain.entities.knowledge import KnowledgeDocument
from src.domain.entities.order import Order, OrderItem
from src.domain.value_objects.channel_type import ChannelType
from src.domain.value_objects.knowledge_source_type import KnowledgeSourceType
from src.domain.value_objects.money import Money
from src.domain.value_objects.order_status import OrderStatus


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        database_type="sqlite",
        database_url=f"sqlite:///{(tmp_path / 'test.sqlite').as_posix()}",
        storage_dir=tmp_path / "uploads",
        menu_csv_path=Path("storage") / "menu.csv",
    )


def test_normalize_database_urls() -> None:
    assert normalize_database_url("sqlite").startswith("sqlite:///")
    assert normalize_database_url(
        "postgres", "postgresql://user:pass@localhost:5432/db"
    ).startswith("postgresql+psycopg://")
    assert normalize_database_url("mysql", "mysql://user:pass@localhost:3306/db").startswith(
        "mysql+pymysql://"
    )
    with pytest.raises(ValueError, match="Unsupported DATABASE_TYPE"):
        normalize_database_url("oracle")


def test_seed_menu_is_idempotent(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    container = build_container(settings)
    Base.metadata.create_all(container.engine)
    try:
        first_run = seed_menu_from_csv(container.create_uow(), settings.menu_csv_path)
        second_run = seed_menu_from_csv(container.create_uow(), settings.menu_csv_path)
        assert first_run > 0
        assert second_run == 0

        with container.create_uow() as uow:
            all_items = uow.menu.list_all()
            assert len(all_items) == first_run
            rolls = uow.menu.search("Tempura")
            assert len(rolls) >= 1
    finally:
        container.dispose()


def test_cart_and_order_lifecycle(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    container = build_container(settings)
    Base.metadata.create_all(container.engine)
    try:
        seed_menu_from_csv(container.create_uow(), settings.menu_csv_path)
        with container.create_uow() as uow:
            item = uow.menu.list_all()[0]
            cart = uow.carts.add_item(
                "thread-1",
                CartItem(
                    menu_item_id=item.id,
                    name=item.name,
                    unit_price=item.price,
                    quantity=2,
                ),
            )
            assert cart.item_count == 2
            assert cart.total.amount == (item.price.amount * Decimal("2"))

            cart = uow.carts.update_item_quantity("thread-1", item.id, 3)
            assert cart.item_count == 3

            order = uow.orders.save(
                Order(
                    thread_id="thread-1",
                    channel=ChannelType.WEB,
                    customer_name="Ana",
                    status=OrderStatus.CONFIRMED,
                    total=cart.total,
                    items=[
                        OrderItem(
                            menu_item_id=ci.menu_item_id,
                            name=ci.name,
                            unit_price=ci.unit_price,
                            quantity=ci.quantity,
                            subtotal=ci.subtotal,
                        )
                        for ci in cart.items
                    ],
                )
            )
            assert order.id is not None
            uow.carts.clear_cart("thread-1")
            uow.commit()

        with container.create_uow() as uow:
            assert uow.carts.get_cart("thread-1").is_empty
            saved_orders = uow.orders.list_by_thread("thread-1")
            assert len(saved_orders) == 1
            assert saved_orders[0].customer_name == "Ana"
    finally:
        container.dispose()


def test_knowledge_crud(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    container = build_container(settings)
    Base.metadata.create_all(container.engine)
    try:
        with container.create_uow() as uow:
            created = uow.knowledge.create(
                KnowledgeDocument(
                    title="Horarios Sakura Bistro",
                    source_type=KnowledgeSourceType.NOTE,
                    content="Abrimos de martes a domingo de 13:00 a 22:00.",
                )
            )
            uow.commit()
            assert created.id is not None

        with container.create_uow() as uow:
            found = uow.knowledge.search("martes a domingo")
            assert len(found) == 1
            doc = found[0]
            doc.content = "Abrimos todos los días de 12:30 a 22:30."
            doc.version += 1
            uow.knowledge.update(doc)
            uow.commit()

        with container.create_uow() as uow:
            assert uow.knowledge.delete(created.id) is True
            uow.commit()
            assert uow.knowledge.list_all() == []
    finally:
        container.dispose()


def test_local_storage_blocks_path_traversal(tmp_path: Path) -> None:
    adapter = LocalStorageAdapter(tmp_path / "uploads")
    key = adapter.save("../../etc/passwd.txt", b"safe-content")
    assert "/" not in key
    assert "\\" not in key
    assert ".." not in key
    assert adapter.read(key) == b"safe-content"
    assert adapter.exists(key) is True
    assert adapter.delete(key) is True
    assert adapter.exists(key) is False

    with pytest.raises(ValueError):
        adapter.read("../secret.txt")
    with pytest.raises(ValueError):
        adapter.delete("nested/file.txt")


def test_pypdf_parser_plain_text_and_empty() -> None:
    parser = PyPDFParserAdapter()
    assert parser.extract_text(b"Horario: 13:00 a 22:00", "horario.txt") == "Horario: 13:00 a 22:00"
    with pytest.raises(ValueError, match="empty"):
        parser.extract_text(b"", "empty.pdf")


def test_health_endpoint(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    app = create_app(settings)
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["database"]["status"] == "ok"
        assert body["database"]["type"] == "sqlite"


def test_money_value_object() -> None:
    m1 = Money(Decimal("120.5"), "mxn")
    m2 = Money(Decimal("29.50"), "MXN")
    assert (m1 + m2).amount == Decimal("150.00")
    assert m1.multiply(2).format() == "$241.00 MXN"
    with pytest.raises(ValueError):
        Money(Decimal("-1.00"))
