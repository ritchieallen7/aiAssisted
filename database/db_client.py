from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()


def get_db_client():
    mongo_uri = os.getenv("MONGODB_CONNECTION_STRING")
    client = MongoClient(mongo_uri)
    db = client["learning_labs"]
    return db
