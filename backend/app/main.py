from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.core.logger import logger
from app.models import Chore, ChoreLog, User

from app.routers.users import router as users_router
from app.routers.chores import router as chores_router
from app.routers.rewards import router as rewards_router
from app.routers.events import router as events_router
from app.routers.dinner import router as dinner_router
from app.routers.shopping import router as shopping_router
from app.routers.calendars import router as calendars_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up the Hearth API...")
    yield
    logger.info("Shutting down the Hearth API...")


app = FastAPI(
    title="Hearth API",
    description="Backend API for the Hearth family management system",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production for security
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"Incoming request: {request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"Completed response: {response.status_code} for {request.method} {request.url.path}")
    return response


app.include_router(users_router)
app.include_router(chores_router)
app.include_router(rewards_router)
app.include_router(events_router)
app.include_router(dinner_router)
app.include_router(shopping_router)
app.include_router(calendars_router)


@app.get("/")
def read_root():
    logger.info("Root endpoint accessed")
    return {"message": "Welcome to the Hearth API!", "status": "active"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/db-test")
def db_test(db=Depends(get_db)):
    try:
        result = db.execute(text("SELECT 1")).scalar()
        logger.info("Database connection check successful")
        return {
            "status": "Success!",
            "database_connected": True,
            "query_result": result,
        }
    except Exception as e:
        logger.error(f"Database connection check failed: {str(e)}")
        return {"status": "error", "database_connected": False, "error": str(e)}
