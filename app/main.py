from fastapi import FastAPI

from app.api.routes.answers import router as answers_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.search import router as search_router

app = FastAPI(
    title="Production RAG Platform",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(answers_router)
