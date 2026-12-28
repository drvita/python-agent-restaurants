"""Extensible customer-only ToolRegistry implementing ToolRegistryPort."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from src.domain.entities.cart import CartItem
from src.domain.entities.order import Order, OrderItem
from src.domain.ports.outbound.repositories import UnitOfWorkPort
from src.domain.value_objects.channel_type import ChannelType
from src.domain.value_objects.order_status import OrderStatus

_FORBIDDEN_ADMIN_KEYWORDS = (
    "delete_knowledge",
    "create_knowledge",
    "update_knowledge",
    "ingest_pdf",
    "delete_menu",
    "create_menu",
    "update_menu",
    "admin",
)


@dataclass(frozen=True, slots=True)
class RegisteredTool:
    name: str
    tool: Any
    source: str = "native"


class ToolRegistry:
    """In-memory registry for customer-only native, plugin, and MCP tools."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, name: str, tool_obj: Any, source: str = "native") -> None:
        lower = name.strip().lower()
        if any(keyword in lower for keyword in _FORBIDDEN_ADMIN_KEYWORDS):
            raise ValueError(
                f"Refusing to register administrative tool {name!r} in customer agent harness."
            )
        self._tools[name] = RegisteredTool(name=name, tool=tool_obj, source=source)

    def get_tools(self) -> list[Any]:
        return [entry.tool for entry in self._tools.values()]

    def list_metadata(self) -> list[dict[str, str]]:
        return [{"name": entry.name, "source": entry.source} for entry in self._tools.values()]


def _extract_context(config: RunnableConfig) -> tuple[str, ChannelType]:
    configurable = (config or {}).get("configurable", {})
    thread_id = str(configurable.get("thread_id", "")).strip()
    if not thread_id:
        raise ValueError("Missing thread_id in tool execution context.")
    raw_channel = str(configurable.get("channel", ChannelType.WEB.value)).strip().lower()
    try:
        channel = ChannelType(raw_channel)
    except ValueError:
        channel = ChannelType.WEB
    return thread_id, channel


def register_customer_tools(
    registry: ToolRegistry,
    uow_factory: Callable[[], UnitOfWorkPort],
) -> None:
    """Register native customer-facing tools (strictly read-only for menu/knowledge)."""

    @tool("search_knowledge")
    def search_knowledge(query: str) -> str:
        """Busca información general de Sakura Bistro (horarios, dirección, políticas, PDFs)."""
        with uow_factory() as uow:
            docs = uow.knowledge.search(query=query, only_active=True)
            if not docs:
                docs = uow.knowledge.list_all(only_active=True)
        if not docs:
            return "No hay notas adicionales cargadas por el restaurante en este momento."
        lines = []
        for doc in docs[:5]:
            snippet = doc.content.strip()[:600]
            lines.append(f"[{doc.title}] ({doc.source_type.value}): {snippet}")
        return "\n\n".join(lines)

    @tool("search_menu")
    def search_menu(query: str = "", category: str = "") -> str:
        """Consulta platillos disponibles del menú de Sakura Bistro por texto o categoría."""
        with uow_factory() as uow:
            items = uow.menu.search(query=query, category=category or None)
        if not items:
            return "No encontré platillos que coincidan con tu búsqueda."
        lines = [
            f"ID {item.id}: {item.name} ({item.category}) - {item.price.format()}"
            + (f" — {item.description}" if item.description else "")
            for item in items[:20]
        ]
        return "\n".join(lines)

    @tool("get_menu_item")
    def get_menu_item(item_id: int) -> str:
        """Obtiene el detalle completo de un platillo por su ID."""
        with uow_factory() as uow:
            item = uow.menu.get_by_id(item_id)
        if item is None:
            return f"No encontré el platillo con ID {item_id}."
        status = "Disponible" if item.availability else "No disponible"
        return (
            f"ID {item.id}: {item.name} | Categoría: {item.category} | "
            f"Precio: {item.price.format()} | {status}\n{item.description}"
        )

    @tool("get_cart")
    def get_cart(config: RunnableConfig) -> str:
        """Muestra el contenido actual del carrito del cliente."""
        thread_id, _ = _extract_context(config)
        with uow_factory() as uow:
            cart = uow.carts.get_cart(thread_id)
        if cart.is_empty:
            return "Tu carrito está vacío."
        lines = [
            f"- {item.quantity}x {item.name} (ID {item.menu_item_id}) = {item.subtotal.format()}"
            for item in cart.items
        ]
        lines.append(f"Total: {cart.total.format()}")
        return "\n".join(lines)

    @tool("add_to_cart")
    def add_to_cart(item_id: int, quantity: int = 1, config: RunnableConfig = None) -> str:  # type: ignore[assignment]
        """Agrega un platillo disponible al carrito del cliente."""
        if quantity <= 0:
            return "La cantidad debe ser mayor a cero."
        thread_id, _ = _extract_context(config or {})
        with uow_factory() as uow:
            menu_item = uow.menu.get_by_id(item_id)
            if menu_item is None or not menu_item.availability:
                return f"El platillo con ID {item_id} no está disponible."
            cart = uow.carts.add_item(
                thread_id,
                CartItem(
                    menu_item_id=menu_item.id,
                    name=menu_item.name,
                    unit_price=menu_item.price,
                    quantity=quantity,
                ),
            )
            uow.commit()
        return (
            f"Agregado {quantity}x {menu_item.name} a tu carrito. "
            f"Ítems totales: {cart.item_count} | Total: {cart.total.format()}"
        )

    @tool("remove_from_cart")
    def remove_from_cart(item_id: int, config: RunnableConfig = None) -> str:  # type: ignore[assignment]
        """Elimina un platillo del carrito del cliente."""
        thread_id, _ = _extract_context(config or {})
        with uow_factory() as uow:
            cart = uow.carts.remove_item(thread_id, item_id)
            uow.commit()
        if cart.is_empty:
            return "Platillo eliminado. Tu carrito ahora está vacío."
        return f"Platillo eliminado. Total actual: {cart.total.format()}"

    @tool("clear_cart")
    def clear_cart(config: RunnableConfig = None) -> str:  # type: ignore[assignment]
        """Vacía por completo el carrito del cliente."""
        thread_id, _ = _extract_context(config or {})
        with uow_factory() as uow:
            uow.carts.clear_cart(thread_id)
            uow.commit()
        return "Tu carrito ha sido vaciado."

    @tool("place_order")
    def place_order(
        customer_name: str,
        notes: str = "",
        config: RunnableConfig = None,  # type: ignore[assignment]
    ) -> str:
        """Confirma el pedido con los ítems actuales del carrito y lo vacía."""
        clean_name = customer_name.strip()
        if not clean_name:
            return "Necesito tu nombre para confirmar el pedido."
        thread_id, channel = _extract_context(config or {})
        with uow_factory() as uow:
            cart = uow.carts.get_cart(thread_id)
            if cart.is_empty:
                return "Tu carrito está vacío. Agrega al menos un platillo antes de confirmar."
            order = uow.orders.save(
                Order(
                    thread_id=thread_id,
                    channel=channel,
                    customer_name=clean_name,
                    status=OrderStatus.CONFIRMED,
                    total=cart.total,
                    notes=notes.strip(),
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
            uow.carts.clear_cart(thread_id)
            uow.commit()
        return (
            f"Pedido #{order.id} confirmado para {order.customer_name}. "
            f"Total: {order.total.format()}. ¡Gracias por elegir Sakura Bistro!"
        )

    for customer_tool in (
        search_knowledge,
        search_menu,
        get_menu_item,
        get_cart,
        add_to_cart,
        remove_from_cart,
        clear_cart,
        place_order,
    ):
        registry.register(customer_tool.name, customer_tool, source="native")
