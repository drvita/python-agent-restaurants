from typing import Annotated
from langchain_core.messages import AnyMessage
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages

class AgentState(MessagesState):
    """Defines the agent state, extending MessagesState.
    
    This class can be extended with extra context such as user_id and platform.
    """
    user_id: str
    platform: str
