from fastapi import APIRouter

from app.api.routes.company_leads import router as company_leads_router
from app.api.routes.health import router as health_router
from app.api.routes.library import router as library_router
from app.api.routes.link_analyses import router as link_analyses_router
from app.api.routes.opportunities import router as opportunities_router
from app.api.routes.profile import router as profile_router
from app.api.routes.resumes import router as resumes_router
from app.api.routes.runs import router as runs_router
from app.api.routes.saved_searches import router as saved_searches_router

api_router = APIRouter(prefix="/api")
api_router.include_router(company_leads_router)
api_router.include_router(health_router)
api_router.include_router(library_router)
api_router.include_router(opportunities_router)
api_router.include_router(profile_router)
api_router.include_router(resumes_router)
api_router.include_router(runs_router)
api_router.include_router(saved_searches_router)
api_router.include_router(link_analyses_router)
