# app/db/mongodb.py
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class MongoDB:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    
    @classmethod
    async def connect_to_mongo(cls):
        """Connect to MongoDB"""
        try:
            cls.client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                maxPoolSize=100,
                minPoolSize=10
            )
            cls.db = cls.client[settings.MONGODB_DATABASE]
            logger.info("Connected to MongoDB successfully")
            
            # Test the connection
            await cls.client.admin.command('ping')
            logger.info("MongoDB ping successful")
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    @classmethod
    async def close_mongo_connection(cls):
        """Close MongoDB connection"""
        if cls.client:
            cls.client.close()
            logger.info("MongoDB connection closed")
    
    @classmethod
    def get_database(cls) -> AsyncIOMotorDatabase:
        """Get database instance"""
        if cls.db is None:
            raise RuntimeError("Database not initialized. Call connect_to_mongo first.")
        return cls.db
    
    @classmethod
    def get_collection(cls, collection_name: str):
        """Get a specific collection"""
        if cls.db is None:
            raise RuntimeError("Database not initialized. Call connect_to_mongo first.")
        return cls.db[collection_name]


# Create an instance to be used throughout the application
mongodb = MongoDB()