import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from chatbot.graph import workflow_graph
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from config.settings import settings
from langchain_core.messages import HumanMessage

# Initialize the main FastAPI application
app = FastAPI(
    title="NetSol AI Agent Platform Engine",
    description="Backend SSE streaming engine for the NetSol Chatbot Interface.",
    version="1.0.0"
)

# Enable CORS for ReactJS connections (Development defaults)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to your specific frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryPayload(BaseModel):
    message: str
    thread_id: str = "default-fallback-channel"

@app.post("/api/chat/stream")
async def stream_chat(payload: QueryPayload) -> EventSourceResponse:
    """
    Asynchronously executes LangGraph and evaluates events, filtering individual
    raw system LLM tokens direct to client lines using Server-Sent Events (SSE).
    """
    async def token_stream_generator():
        inputs = {"messages": [HumanMessage(content=payload.message)]}
        config = {"configurable": {"thread_id": payload.thread_id}}

        try:
            # Open Async SQLite DB connection for conversation memory storage
            os.makedirs(os.path.dirname(settings.CHECKPOINT_DB_PATH), exist_ok=True)
            
            async with AsyncSqliteSaver.from_conn_string(settings.CHECKPOINT_DB_PATH) as memory:
                chatbot_app = workflow_graph.compile(checkpointer=memory)
                
                # Use astream_events engine to parse sub-node token steps in real-time
                async for event in chatbot_app.astream_events(inputs, config, version="v2"):
                    kind = event.get("event")

                    # Intercept text generation streams from our primary assistant
                    if kind == "on_chat_model_stream":
                        token_content = event["data"]["chunk"].content
                        if token_content:
                            if isinstance(token_content, list):
                                for block in token_content:
                                    if isinstance(block, dict) and block.get("type") == "text":
                                        yield {"event": "token", "data": block.get("text", "")}
                            elif isinstance(token_content, str):
                                yield {"event": "token", "data": token_content}
                    
                    # Intercept tool calls to update user interface loading status dynamically
                    elif kind == "on_tool_start":
                        yield {"event": "status", "data": "Accessing NetSol Document Index..."}
                    elif kind == "on_tool_end":
                        yield {"event": "status", "data": "Synthesizing answer structure..."}

        except Exception as err:
            yield {"event": "error", "data": str(err)}

    return EventSourceResponse(token_stream_generator())

if __name__ == "__main__":
    import uvicorn
    # Create required app directories if they aren't generated yet
    os.makedirs("./data", exist_ok=True)
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)