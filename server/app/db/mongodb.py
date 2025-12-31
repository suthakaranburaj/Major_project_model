from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings
from typing import Optional, List, Dict, Any
import logging
from bson import ObjectId
from datetime import datetime, timedelta
import pytz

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
                minPoolSize=10,
                serverSelectionTimeoutMS=5000
            )
            cls.db = cls.client[settings.MONGODB_DATABASE]
            
            # Test the connection
            await cls.client.admin.command('ping')
            logger.info("Connected to MongoDB successfully")
            
            # Create indexes
            await cls.create_indexes()
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    @classmethod
    async def create_indexes(cls):
        """Create necessary indexes"""
        if cls.db:
            # User collection indexes
            await cls.db[settings.MONGODB_USERS_COLLECTION].create_index("email", unique=True)
            await cls.db[settings.MONGODB_USERS_COLLECTION].create_index("google_id", sparse=True)
            await cls.db[settings.MONGODB_USERS_COLLECTION].create_index("created_at")
            
            # Session collection indexes
            await cls.db[settings.MONGODB_SESSIONS_COLLECTION].create_index("user_id")
            await cls.db[settings.MONGODB_SESSIONS_COLLECTION].create_index("expires_at", expireAfterSeconds=0)

            # Messages collection indexes (create if messages collection is configured)
            messages_collection = getattr(settings, 'MONGODB_MESSAGES_COLLECTION', 'messages')
            await cls.db[messages_collection].create_index([("session_id", 1), ("created_at", 1)])
            await cls.db[messages_collection].create_index("created_at")
            
            logger.info("MongoDB indexes created")
    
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
    
    # User operations
    @classmethod
    async def create_user(cls, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new user"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        result = await collection.insert_one(user_data)
        user_data["_id"] = result.inserted_id
        return user_data
    
    @classmethod
    async def find_user_by_email(cls, email: str) -> Optional[Dict[str, Any]]:
        """Find user by email"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        return await collection.find_one({"email": email})
    
    @classmethod
    async def find_user_by_id(cls, user_id: str) -> Optional[Dict[str, Any]]:
        """Find user by ID"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        return await collection.find_one({"_id": ObjectId(user_id)})
    
    @classmethod
    async def find_user_by_google_id(cls, google_id: str) -> Optional[Dict[str, Any]]:
        """Find user by Google ID"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        return await collection.find_one({"google_id": google_id})
    
    @classmethod
    async def update_user(cls, user_id: str, update_data: Dict[str, Any]) -> bool:
        """Update user data"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        update_data["updated_at"] = datetime.now(pytz.UTC)
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )
        return result.modified_count > 0
    
    @classmethod
    async def add_refresh_token(cls, user_id: str, refresh_token: str) -> bool:
        """Add refresh token to user"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$push": {"refresh_tokens": refresh_token}}
        )
        return result.modified_count > 0
    
    @classmethod
    async def remove_refresh_token(cls, user_id: str, refresh_token: str) -> bool:
        """Remove refresh token from user"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$pull": {"refresh_tokens": refresh_token}}
        )
        return result.modified_count > 0
    
    @classmethod
    async def remove_all_refresh_tokens(cls, user_id: str) -> bool:
        """Remove all refresh tokens from user"""
        collection = cls.get_collection(settings.MONGODB_USERS_COLLECTION)
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"refresh_tokens": []}}
        )
        return result.modified_count > 0
    
    # Session operations
    @classmethod
    async def create_session(cls, session_data: Dict[str, Any]) -> str:
        """Create a new session"""
        collection = cls.get_collection(settings.MONGODB_SESSIONS_COLLECTION)
        result = await collection.insert_one(session_data)
        return str(result.inserted_id)
    
    @classmethod
    async def find_session(cls, session_id: str) -> Optional[Dict[str, Any]]:
        """Find session by ID"""
        collection = cls.get_collection(settings.MONGODB_SESSIONS_COLLECTION)
        return await collection.find_one({"_id": ObjectId(session_id)})
    
    @classmethod
    async def delete_session(cls, session_id: str) -> bool:
        """Delete a session"""
        collection = cls.get_collection(settings.MONGODB_SESSIONS_COLLECTION)
        result = await collection.delete_one({"_id": ObjectId(session_id)})
        return result.deleted_count > 0

    # Message operations
    @classmethod
    async def create_message(cls, message_data: Dict[str, Any]) -> str:
        """Create a new message document"""
        messages_collection = getattr(settings, 'MONGODB_MESSAGES_COLLECTION', 'messages')
        collection = cls.get_collection(messages_collection)
        result = await collection.insert_one(message_data)
        return str(result.inserted_id)

    @classmethod
    async def find_messages_by_session(cls, session_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        """Find messages for a session ordered by created_at"""
        messages_collection = getattr(settings, 'MONGODB_MESSAGES_COLLECTION', 'messages')
        collection = cls.get_collection(messages_collection)
        cursor = collection.find({"session_id": ObjectId(session_id)}).sort("created_at", 1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    @classmethod
    async def update_message(cls, message_id: str, update_data: Dict[str, Any]) -> bool:
        """Update a message document"""
        messages_collection = getattr(settings, 'MONGODB_MESSAGES_COLLECTION', 'messages')
        collection = cls.get_collection(messages_collection)
        update_data["updated_at"] = datetime.now(pytz.UTC)
        result = await collection.update_one({"_id": ObjectId(message_id)}, {"$set": update_data})
        return result.modified_count > 0

    @classmethod
    async def find_sessions_by_user(cls, user_id: str, limit: int = 50, skip: int = 0) -> List[Dict[str, Any]]:
        """List sessions for a user"""
        collection = cls.get_collection(settings.MONGODB_SESSIONS_COLLECTION)
        cursor = collection.find({"user_id": ObjectId(user_id)}).sort("last_active", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)
    
        # Federated Learning Collections
    
    @classmethod
    async def create_federated_model(cls, model_data: Dict[str, Any]) -> str:
        """Create a new federated model"""
        collection = cls.get_collection("federated_models")
        result = await collection.insert_one(model_data)
        return str(result.inserted_id)
    
    @classmethod
    async def find_federated_model(cls, model_id: str) -> Optional[Dict[str, Any]]:
        """Find federated model by ID"""
        collection = cls.get_collection("federated_models")
        return await collection.find_one({"_id": ObjectId(model_id)})
    
    @classmethod
    async def find_user_models(cls, user_id: str) -> List[Dict[str, Any]]:
        """Find all models for a user"""
        collection = cls.get_collection("federated_models")
        cursor = collection.find({"user_id": user_id})
        return await cursor.to_list(length=100)
    
    @classmethod
    async def update_federated_model(cls, model_id: str, update_data: Dict[str, Any]) -> bool:
        """Update federated model"""
        collection = cls.get_collection("federated_models")
        update_data["updated_at"] = datetime.now(pytz.UTC)
        result = await collection.update_one(
            {"_id": ObjectId(model_id)},
            {"$set": update_data}
        )
        return result.modified_count > 0
    
    @classmethod
    async def create_federated_update(cls, update_data: Dict[str, Any]) -> str:
        """Create a federated learning update"""
        collection = cls.get_collection("federated_updates")
        result = await collection.insert_one(update_data)
        return str(result.inserted_id)
    
    @classmethod
    async def find_pending_updates(cls, limit: int = 10) -> List[Dict[str, Any]]:
        """Find pending federated updates"""
        collection = cls.get_collection("federated_updates")
        cursor = collection.find({"status": "pending"}).limit(limit)
        return await cursor.to_list(length=limit)

# Create an instance to be used throughout the application
mongodb = MongoDB()