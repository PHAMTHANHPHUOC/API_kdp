import os
from pymongo import MongoClient


def get_mongo_database():
    MONGO_URI = os.environ.get("MONGO_URI")
    client = MongoClient(MONGO_URI)
    db = client.get_database()
    return db