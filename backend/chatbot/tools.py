from langchain_core.tools import tool
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from config.settings import settings

# Initialize the embedding model (must match the model used during ingestion)
_embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-2",
    google_api_key=settings.GEMINI_API_KEY
)

# Connect to the persistent Chroma vector database
_vectorstore = Chroma(
    persist_directory=settings.DB_PATH,
    embedding_function=_embeddings
)

# Retriever fetches the top 3 most relevant document chunks per query
_retriever = _vectorstore.as_retriever(search_kwargs={"k": 3})


@tool
def query_netsol_knowledge_base(query: str) -> str:
    """
    Useful when you need to answer questions about NetSol Technologies,
    such as corporate executive structure, CEO identities, products,
    office locations, services, financial information, or company history.
    """
    docs = _retriever.invoke(query)
    return "\n\n".join([doc.page_content for doc in docs])


# Exported tool registry for LangGraph agent binding
tools = [query_netsol_knowledge_base]
