from pymongo import MongoClient

from .config import DB_NAME, MONGO_URI
from .parsing import make_id
from .pdfs import download_record_pdf


db = MongoClient(MONGO_URI)[DB_NAME]
COLLECTIONS = {
    "aacr": db["aacr_journals"],
    "lancet": db["lancet"],
    "nature": db["nature"],
    "esmo": db["esmo"],
    "springer": db["springer_nature_api"],
    "asco": db["asco"],
}


def save(source_key, record):
    record.setdefault(
        "_id",
        make_id(
            record.get("source"),
            record.get("url"),
            record.get("doi"),
            record.get("title"),
        ),
    )
    collection = COLLECTIONS.get(source_key)
    if collection is None:
        collection = db[source_key]
    download_record_pdf(record, source_key)
    collection.update_one(
        {"_id": record["_id"]},
        {"$set": record},
        upsert=True,
    )
