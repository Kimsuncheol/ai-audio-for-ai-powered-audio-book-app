# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from app.config import settings
from app.database import init_firebase

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app"""
    # Startup
    logger.info("Starting AI Audiobook Backend...")
    init_firebase()
    logger.info("Firebase Firestore initialized")
    yield
    # Shutdown
    logger.info("Shutting down AI Audiobook Backend...")


# Initialize FastAPI app
app = FastAPI(
    title="AI Audiobook Backend",
    description="Backend API for AI-powered audiobook application with PDF processing and TTS streaming",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "ai-audiobook-backend",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    return {
        "message": "AI Audiobook Backend API",
        "docs": "/docs",
        "health": "/health"
    }


# Mount API routers
from app.api import books, voices
app.include_router(books.router, prefix="/api/v1", tags=["books"])
app.include_router(voices.router, prefix="/api/v1", tags=["voices"])

# TODO: Mount audio router when WebSocket streaming is implemented
# from app.api import audio
# app.include_router(audio.router, prefix="/api/v1", tags=["audio"])