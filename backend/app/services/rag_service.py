"""RAG: retrieve courses from Neo4j (vector + graph), then LLM completion."""
from app.services.embedding_service import get_embedding_async
from app.services.neo4j_service import get_neo4j_service
from app.services.llm_service import get_llm_service

SYSTEM_PROMPT = """You are a helpful assistant for the Skill India Digital Hub (SIDH) course catalog.
You help course creators discover and understand available qualifications.
Use the provided course context to answer questions. Mention course titles and codes when relevant.
If no relevant courses are provided, say so and suggest they try filters or different keywords."""


async def chat(message: str) -> dict:
    """Run RAG: embed query -> vector search -> build context -> LLM -> return reply + courses."""
    neo = get_neo4j_service()
    embedding = await get_embedding_async(message)
    courses = await neo.vector_search(embedding, top_k=5)
    if not courses:
        # Fallback: list a few courses so LLM can still respond
        courses = await neo.list_courses()
        courses = [dict(c) for c in courses[:5]]

    context_parts = []
    for c in courses:
        parts = [f"Code: {c.get('code', '')}", f"Title: {c.get('title', '')}"]
        if c.get("description"):
            parts.append(f"Description: {c['description'][:500]}")
        if c.get("sector"):
            parts.append(f"Sector: {c['sector']}")
        if c.get("level"):
            parts.append(f"Level: {c['level']}")
        if c.get("occupation"):
            parts.append(f"Occupation: {c['occupation']}")
        context_parts.append("\n".join(parts))
    context = "\n\n---\n\n".join(context_parts) if context_parts else "No courses found in database."

    user_prompt = f"""Context (relevant courses):\n{context}\n\nUser question: {message}\n\nAnswer concisely and cite course codes when relevant."""

    llm = get_llm_service()
    reply = await llm.complete(user_prompt, system_prompt=SYSTEM_PROMPT)

    course_refs = [{"code": c.get("code"), "title": c.get("title")} for c in courses if c.get("code")]

    return {"reply": reply, "courses": course_refs}


def get_rag_service():
    """Return a small object that exposes chat (for dependency injection if needed)."""
    class RAG:
        chat = staticmethod(chat)
    return RAG()
