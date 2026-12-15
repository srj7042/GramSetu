from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging_tracing import RequestTracingMiddleware
from app.core.rate_limit import rate_limit_dependency
from app.modules.administration.router import router as admin_router
from app.modules.assistant.router import router as assistant_router
from app.modules.authentication.router import router as auth_router
from app.modules.crop_intelligence.router import router as crop_intel_router
from app.modules.crops.router import router as crops_router
from app.modules.farmers.router import router as farmers_router
from app.modules.farms.router import router as farms_router
from app.modules.knowledge.router import router as knowledge_router
from app.modules.language.router import router as language_router
from app.modules.schemes.router import router as schemes_router

settings = get_settings()

app = FastAPI(
    title="GramSetu API",
    description="Multilingual, voice-first agricultural and government-benefit assistance platform.",
    version="0.1.0",
    docs_url="/api/v1/docs",
    openapi_url="/api/v1/openapi.json",
)

app.add_middleware(RequestTracingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/", tags=["health"])
def root():
    return {
        "service": "GramSetu API",
        "docs": "/api/v1/docs",
        "ui": "http://127.0.0.1:3000",
    }


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "gramsetu-backend"}


API_PREFIX = "/api/v1"
app.include_router(auth_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(farmers_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(farms_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(crops_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(schemes_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(crop_intel_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(knowledge_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(language_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(assistant_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
app.include_router(admin_router, prefix=API_PREFIX, dependencies=[Depends(rate_limit_dependency)])
