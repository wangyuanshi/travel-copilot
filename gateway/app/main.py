from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Travel AI Gateway",
    description="旅游行程与报价 AI 网关：Java 只对接本层，不直连 Dify / 模型。",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def api_key_middleware(request, call_next):
    if settings.require_api_key and request.url.path.startswith("/v1"):
        key = request.headers.get("x-api-key")
        if key != settings.api_key:
            raise HTTPException(401, "invalid api key")
    return await call_next(request)


@app.get("/health")
def health(x_trace_id: str | None = Header(default=None)):
    return {"ok": True, "service": settings.app_name, "trace_id": x_trace_id}


app.include_router(router, prefix="/v1")
