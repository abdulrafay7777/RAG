"""
Defines the shared state schema for the LangGraph agent workflow.
The AgentState TypedDict is passed between all graph nodes on each execution step.
"""
from typing import Annotated, Sequence, TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # add_messages is a reducer that appends incoming messages to existing history
    # rather than overwriting the entire list on each graph step.
    messages: Annotated[Sequence[BaseMessage], add_messages]