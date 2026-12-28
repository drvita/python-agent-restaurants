"""LangGraph-backed AgentHarnessRunner decoupled from concrete providers."""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from src.domain.ports.outbound.llm import LLMProviderPort
from src.domain.ports.outbound.memory import ConversationMemoryPort
from src.domain.ports.outbound.tools import ToolRegistryPort
from src.domain.value_objects.channel_type import ChannelType

SYSTEM_PROMPT = (
    "Eres el asistente virtual de Sakura Bistro, un restaurante de comida japonesa. "
    "Atiendes exclusivamente a comensales de forma amable, breve y clara en español. "
    "Usa las herramientas disponibles para responder dudas generales (search_knowledge), "
    "consultar el menú (search_menu, get_menu_item), gestionar el carrito "
    "(get_cart, add_to_cart, remove_from_cart, clear_cart) y confirmar pedidos (place_order). "
    "Nunca inventes precios ni disponibilidad que no provengan de las herramientas."
)


class AgentState(TypedDict):
    """Conversation graph state."""

    messages: Annotated[list[BaseMessage], add_messages]


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("text"):
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content)


class AgentHarnessRunner:
    """Compiles and invokes the chatbot <-> tools LangGraph workflow."""

    def __init__(
        self,
        llm_provider: LLMProviderPort,
        tool_registry: ToolRegistryPort,
        memory: ConversationMemoryPort,
        system_prompt: str = SYSTEM_PROMPT,
    ) -> None:
        self._llm_provider = llm_provider
        self._tool_registry = tool_registry
        self._memory = memory
        self._system_prompt = system_prompt
        self._graph: Any = None

    def _build_graph(self) -> Any:
        tools = self._tool_registry.get_tools()
        chat_model = self._llm_provider.get_chat_model()
        bound_model = chat_model.bind_tools(tools) if tools else chat_model

        def chatbot_node(state: AgentState) -> dict[str, list[BaseMessage]]:
            messages = [SystemMessage(content=self._system_prompt), *state["messages"]]
            response = bound_model.invoke(messages)
            return {"messages": [response]}

        def route_after_chatbot(state: AgentState) -> str:
            last = state["messages"][-1]
            if isinstance(last, AIMessage) and last.tool_calls:
                return "tools"
            return END

        builder = StateGraph(AgentState)
        builder.add_node("chatbot", chatbot_node)
        if tools:
            builder.add_node("tools", ToolNode(tools))
            builder.add_conditional_edges("chatbot", route_after_chatbot, ["tools", END])
            builder.add_edge("tools", "chatbot")
        else:
            builder.add_edge("chatbot", END)
        builder.add_edge(START, "chatbot")
        return builder.compile(checkpointer=self._memory.get_checkpointer())

    def invoke(
        self,
        thread_id: str,
        user_text: str,
        channel: ChannelType = ChannelType.WEB,
    ) -> str:
        if self._graph is None:
            self._graph = self._build_graph()

        config = {
            "configurable": {
                "thread_id": thread_id,
                "channel": channel.value,
            }
        }
        result = self._graph.invoke(
            {"messages": [HumanMessage(content=user_text)]},
            config=config,
        )
        messages = result.get("messages", [])
        if not messages:
            return ""
        return _extract_text(messages[-1].content).strip()
