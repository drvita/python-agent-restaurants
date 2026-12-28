"""Concrete SQLAlchemy 2.0 repositories and Unit of Work."""

from datetime import UTC, datetime
from types import TracebackType

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session, sessionmaker

from src.adapters.outbound.persistence.models import (
    CartItemModel,
    KnowledgeDocumentModel,
    MenuItemModel,
    OrderItemModel,
    OrderModel,
)
from src.domain.entities.cart import Cart, CartItem
from src.domain.entities.knowledge import KnowledgeDocument
from src.domain.entities.menu_item import MenuItem
from src.domain.entities.order import Order, OrderItem
from src.domain.value_objects.channel_type import ChannelType
from src.domain.value_objects.knowledge_source_type import KnowledgeSourceType
from src.domain.value_objects.money import Money
from src.domain.value_objects.order_status import OrderStatus


def _to_menu_entity(row: MenuItemModel) -> MenuItem:
    return MenuItem(
        id=row.id,
        name=row.name,
        category=row.category,
        description=row.description,
        price=Money(row.price, row.currency),
        availability=row.availability,
    )


def _to_knowledge_entity(row: KnowledgeDocumentModel) -> KnowledgeDocument:
    return KnowledgeDocument(
        id=row.id,
        title=row.title,
        source_type=KnowledgeSourceType(row.source_type),
        content=row.content,
        original_filename=row.original_filename,
        storage_key=row.storage_key,
        is_active=row.is_active,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _to_order_entity(row: OrderModel) -> Order:
    return Order(
        id=row.id,
        thread_id=row.thread_id,
        channel=ChannelType(row.channel),
        customer_name=row.customer_name,
        status=OrderStatus(row.status),
        total=Money(row.total, row.currency),
        notes=row.notes,
        created_at=row.created_at,
        items=[
            OrderItem(
                id=item.id,
                menu_item_id=item.menu_item_id,
                name=item.name,
                unit_price=Money(item.unit_price, item.currency),
                quantity=item.quantity,
                subtotal=Money(item.subtotal, item.currency),
            )
            for item in row.items
        ],
    )


class SqlMenuRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self, only_available: bool = False) -> list[MenuItem]:
        stmt = select(MenuItemModel).order_by(MenuItemModel.category, MenuItemModel.name)
        if only_available:
            stmt = stmt.where(MenuItemModel.availability.is_(True))
        rows = self._session.scalars(stmt).all()
        return [_to_menu_entity(row) for row in rows]

    def get_by_id(self, item_id: int) -> MenuItem | None:
        row = self._session.get(MenuItemModel, item_id)
        return _to_menu_entity(row) if row else None

    def search(self, query: str, category: str | None = None) -> list[MenuItem]:
        stmt = select(MenuItemModel).where(MenuItemModel.availability.is_(True))
        if category and category.strip():
            pattern = f"%{category.strip()}%"
            stmt = stmt.where(MenuItemModel.category.ilike(pattern))
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    MenuItemModel.name.ilike(pattern),
                    MenuItemModel.description.ilike(pattern),
                    MenuItemModel.category.ilike(pattern),
                )
            )
        stmt = stmt.order_by(MenuItemModel.category, MenuItemModel.name)
        return [_to_menu_entity(row) for row in self._session.scalars(stmt).all()]

    def upsert_many(self, items: list[MenuItem]) -> int:
        changed = 0
        for item in items:
            existing = self._session.scalar(
                select(MenuItemModel).where(MenuItemModel.name == item.name)
            )
            if existing is None:
                self._session.add(
                    MenuItemModel(
                        name=item.name,
                        category=item.category,
                        description=item.description,
                        price=item.price.amount,
                        currency=item.price.currency,
                        availability=item.availability,
                    )
                )
                changed += 1
            else:
                if (
                    existing.category != item.category
                    or existing.description != item.description
                    or existing.price != item.price.amount
                    or existing.availability != item.availability
                ):
                    existing.category = item.category
                    existing.description = item.description
                    existing.price = item.price.amount
                    existing.currency = item.price.currency
                    existing.availability = item.availability
                    changed += 1
        self._session.flush()
        return changed


class SqlCartRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_cart(self, thread_id: str) -> Cart:
        stmt = (
            select(CartItemModel)
            .where(CartItemModel.thread_id == thread_id)
            .order_by(CartItemModel.id)
        )
        rows = self._session.scalars(stmt).all()
        items = [
            CartItem(
                id=row.id,
                menu_item_id=row.menu_item_id,
                name=row.name,
                unit_price=Money(row.unit_price, row.currency),
                quantity=row.quantity,
            )
            for row in rows
        ]
        return Cart(thread_id=thread_id, items=items)

    def add_item(self, thread_id: str, item: CartItem) -> Cart:
        existing = self._session.scalar(
            select(CartItemModel).where(
                CartItemModel.thread_id == thread_id,
                CartItemModel.menu_item_id == item.menu_item_id,
            )
        )
        if existing is None:
            self._session.add(
                CartItemModel(
                    thread_id=thread_id,
                    menu_item_id=item.menu_item_id,
                    name=item.name,
                    unit_price=item.unit_price.amount,
                    currency=item.unit_price.currency,
                    quantity=item.quantity,
                )
            )
        else:
            existing.quantity += item.quantity
            existing.unit_price = item.unit_price.amount
            existing.name = item.name
        self._session.flush()
        return self.get_cart(thread_id)

    def update_item_quantity(self, thread_id: str, menu_item_id: int, quantity: int) -> Cart:
        existing = self._session.scalar(
            select(CartItemModel).where(
                CartItemModel.thread_id == thread_id,
                CartItemModel.menu_item_id == menu_item_id,
            )
        )
        if existing is not None:
            if quantity <= 0:
                self._session.delete(existing)
            else:
                existing.quantity = quantity
            self._session.flush()
        return self.get_cart(thread_id)

    def remove_item(self, thread_id: str, menu_item_id: int) -> Cart:
        self._session.execute(
            delete(CartItemModel).where(
                CartItemModel.thread_id == thread_id,
                CartItemModel.menu_item_id == menu_item_id,
            )
        )
        self._session.flush()
        return self.get_cart(thread_id)

    def clear_cart(self, thread_id: str) -> None:
        self._session.execute(delete(CartItemModel).where(CartItemModel.thread_id == thread_id))
        self._session.flush()


class SqlOrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, order: Order) -> Order:
        model = OrderModel(
            thread_id=order.thread_id,
            channel=order.channel.value,
            customer_name=order.customer_name,
            status=order.status.value,
            total=order.total.amount,
            currency=order.total.currency,
            notes=order.notes,
        )
        for item in order.items:
            model.items.append(
                OrderItemModel(
                    menu_item_id=item.menu_item_id,
                    name=item.name,
                    unit_price=item.unit_price.amount,
                    currency=item.unit_price.currency,
                    quantity=item.quantity,
                    subtotal=item.subtotal.amount,
                )
            )
        self._session.add(model)
        self._session.flush()
        return _to_order_entity(model)

    def get_by_id(self, order_id: int) -> Order | None:
        row = self._session.get(OrderModel, order_id)
        return _to_order_entity(row) if row else None

    def list_by_thread(self, thread_id: str) -> list[Order]:
        stmt = (
            select(OrderModel)
            .where(OrderModel.thread_id == thread_id)
            .order_by(OrderModel.created_at.desc())
        )
        return [_to_order_entity(row) for row in self._session.scalars(stmt).all()]


class SqlKnowledgeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self, only_active: bool = False) -> list[KnowledgeDocument]:
        stmt = select(KnowledgeDocumentModel).order_by(KnowledgeDocumentModel.updated_at.desc())
        if only_active:
            stmt = stmt.where(KnowledgeDocumentModel.is_active.is_(True))
        return [_to_knowledge_entity(row) for row in self._session.scalars(stmt).all()]

    def get_by_id(self, doc_id: int) -> KnowledgeDocument | None:
        row = self._session.get(KnowledgeDocumentModel, doc_id)
        return _to_knowledge_entity(row) if row else None

    def search(self, query: str, only_active: bool = True) -> list[KnowledgeDocument]:
        stmt = select(KnowledgeDocumentModel)
        if only_active:
            stmt = stmt.where(KnowledgeDocumentModel.is_active.is_(True))
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    KnowledgeDocumentModel.title.ilike(pattern),
                    KnowledgeDocumentModel.content.ilike(pattern),
                )
            )
        stmt = stmt.order_by(KnowledgeDocumentModel.updated_at.desc())
        return [_to_knowledge_entity(row) for row in self._session.scalars(stmt).all()]

    def create(self, document: KnowledgeDocument) -> KnowledgeDocument:
        model = KnowledgeDocumentModel(
            title=document.title,
            source_type=document.source_type.value,
            content=document.content,
            original_filename=document.original_filename,
            storage_key=document.storage_key,
            is_active=document.is_active,
            version=document.version,
        )
        self._session.add(model)
        self._session.flush()
        return _to_knowledge_entity(model)

    def update(self, document: KnowledgeDocument) -> KnowledgeDocument:
        if document.id is None:
            raise ValueError("Cannot update KnowledgeDocument without id.")
        model = self._session.get(KnowledgeDocumentModel, document.id)
        if model is None:
            raise ValueError(f"KnowledgeDocument id={document.id} not found.")
        model.title = document.title
        model.content = document.content
        model.is_active = document.is_active
        model.version = document.version
        model.updated_at = datetime.now(UTC)
        self._session.flush()
        return _to_knowledge_entity(model)

    def delete(self, doc_id: int) -> bool:
        model = self._session.get(KnowledgeDocumentModel, doc_id)
        if model is None:
            return False
        self._session.delete(model)
        self._session.flush()
        return True


class SqlUnitOfWork:
    """SQLAlchemy Unit of Work managing a single session transaction."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    def __enter__(self) -> "SqlUnitOfWork":
        self._session = self._session_factory()
        self.menu = SqlMenuRepository(self._session)
        self.carts = SqlCartRepository(self._session)
        self.orders = SqlOrderRepository(self._session)
        self.knowledge = SqlKnowledgeRepository(self._session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._session is None:
            return
        try:
            if exc_type is not None:
                self._session.rollback()
        finally:
            self._session.close()
            self._session = None

    def commit(self) -> None:
        if self._session is not None:
            self._session.commit()

    def rollback(self) -> None:
        if self._session is not None:
            self._session.rollback()
