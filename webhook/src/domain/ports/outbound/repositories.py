"""Outbound repository and Unit of Work ports."""

from types import TracebackType
from typing import Protocol

from src.domain.entities.cart import Cart, CartItem
from src.domain.entities.knowledge import KnowledgeDocument
from src.domain.entities.menu_item import MenuItem
from src.domain.entities.order import Order


class MenuRepository(Protocol):
    """Read/seed operations for menu items."""

    def list_all(self, only_available: bool = False) -> list[MenuItem]: ...

    def get_by_id(self, item_id: int) -> MenuItem | None: ...

    def search(self, query: str, category: str | None = None) -> list[MenuItem]: ...

    def upsert_many(self, items: list[MenuItem]) -> int: ...


class CartRepository(Protocol):
    """Shopping cart persistence keyed by thread_id."""

    def get_cart(self, thread_id: str) -> Cart: ...

    def add_item(self, thread_id: str, item: CartItem) -> Cart: ...

    def update_item_quantity(self, thread_id: str, menu_item_id: int, quantity: int) -> Cart: ...

    def remove_item(self, thread_id: str, menu_item_id: int) -> Cart: ...

    def clear_cart(self, thread_id: str) -> None: ...


class OrderRepository(Protocol):
    """Persistence for confirmed customer orders."""

    def save(self, order: Order) -> Order: ...

    def get_by_id(self, order_id: int) -> Order | None: ...

    def list_by_thread(self, thread_id: str) -> list[Order]: ...


class KnowledgeRepository(Protocol):
    """Persistence for uploaded PDF documents and text notes."""

    def list_all(self, only_active: bool = False) -> list[KnowledgeDocument]: ...

    def get_by_id(self, doc_id: int) -> KnowledgeDocument | None: ...

    def search(self, query: str, only_active: bool = True) -> list[KnowledgeDocument]: ...

    def create(self, document: KnowledgeDocument) -> KnowledgeDocument: ...

    def update(self, document: KnowledgeDocument) -> KnowledgeDocument: ...

    def delete(self, doc_id: int) -> bool: ...


class UnitOfWorkPort(Protocol):
    """Transactional boundary exposing domain repositories."""

    menu: MenuRepository
    carts: CartRepository
    orders: OrderRepository
    knowledge: KnowledgeRepository

    def __enter__(self) -> "UnitOfWorkPort": ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
