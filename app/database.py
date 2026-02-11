# app/database.py
import firebase_admin
from firebase_admin import credentials, firestore
from app.config import settings
import logging
import os

logger = logging.getLogger(__name__)

# Global Firestore client
db = None


def init_firebase():
    """Initialize Firebase app and Firestore client"""
    global db

    try:
        # Check if Firebase is already initialized
        if firebase_admin._apps:
            logger.info("Firebase already initialized")
            db = firestore.client()
            return db

        # Initialize Firebase
        cred_path = settings.FIREBASE_CREDENTIALS_PATH

        if not os.path.exists(cred_path):
            logger.warning(
                f"Firebase credentials file not found at {cred_path}. "
                "Using application default credentials or emulator."
            )
            # Try to use application default credentials or emulator
            firebase_admin.initialize_app()
        else:
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)

        db = firestore.client()
        logger.info("Firebase initialized successfully")
        return db

    except Exception as e:
        logger.error(f"Error initializing Firebase: {e}")
        raise


def get_db():
    """Get Firestore database client"""
    global db
    if db is None:
        init_firebase()
    return db


# Collection names
BOOKS_COLLECTION = "books"
VOICE_SETTINGS_COLLECTION = "voice_settings"
