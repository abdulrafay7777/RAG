import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import ToolNode, tools_condition

from chatbot.state import AgentState
from chatbot.tools import tools
from config.settings import settings

# 1. Initialize the conversational LLM
model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash", 
    temperature=0, 
    google_api_key=settings.GEMINI_API_KEY,
    streaming=True # UI Server-Sent Events (SSE) stream support
).bind_tools(tools)

# 2. Define the main Assistant Node
def assistant_node(state: AgentState) -> dict:
    """
    Executes the LLM with the current conversation history.
    Enforces a strict system prompt instructing the agent to query the vector DB.
    """
    system_prompt = (
        "You are an elite corporate assistant AI for NetSol Technologies.\n"
        "You MUST search the local company database via 'query_netsol_knowledge_base' "
        "before answering specific factual questions about executives, structural details, or items. "
        "Formulate your output using clean, professional markdown layout formatting."
    )
    # Prepend the system prompt dynamically per turn
    messages = [HumanMessage(content=system_prompt)] + state["messages"]
    response = model.invoke(messages)
    
    return {"messages": [response]}

# 3. Construct the Workflow Graph
workflow = StateGraph(AgentState)

# Add nodes to the graph
workflow.add_node("assistant", assistant_node)
workflow.add_node("tools", ToolNode(tools))

# Define the control flow edges
workflow.add_edge(START, "assistant")
workflow.add_conditional_edges("assistant", tools_condition)
workflow.add_edge("tools", "assistant")

# Export uncompiled workflow so the FastAPI endpoint can compile it
# with an async SQLite checkpointer, avoiding synchronous IO thread blocks.
workflow_graph = workflow