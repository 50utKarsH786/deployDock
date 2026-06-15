"""DeployDock v2 — FastAPI entry point."""
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path(__file__).parent / '.env')

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware

from app.db import get_db, get_client
from app.routes.auth import router as auth_router
from app.routes.projects import router as projects_router
from app.routes.domains import router as domains_router
from app.routes.billing import router as billing_router, notifications_router, admin_router
from app.routes.payments import router as payments_router, webhook_router as razorpay_webhook_router, invoices_router
from app.seed import seed

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("deploydock")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = get_db()
    try:
        await seed()
        logger.info("seed complete")
    except Exception as e:
        logger.exception("seed failed: %s", e)
    yield
    client = get_client()
    if client:
        client.close()


app = FastAPI(title="DeployDock API v2", lifespan=lifespan)

api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def health():
    return {"service": "deploydock", "version": "2.0.0", "status": "ok"}


api_router.include_router(auth_router)
api_router.include_router(projects_router)
api_router.include_router(domains_router)
api_router.include_router(billing_router)
api_router.include_router(notifications_router)
api_router.include_router(admin_router)
api_router.include_router(payments_router)
api_router.include_router(razorpay_webhook_router)
api_router.include_router(invoices_router)

app.include_router(api_router)

# CORS — supports cookies across the preview proxy
frontend_url = os.environ.get("FRONTEND_URL", "*")
origins = [frontend_url] if frontend_url != "*" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
