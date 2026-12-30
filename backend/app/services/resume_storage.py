"""Persistent private resume storage backed by MongoDB GridFS (Atlas & Render compatible)."""
import gridfs
from bson import ObjectId


def _is_mongomock(db) -> bool:
    return type(db).__module__.startswith("mongomock")


def save_resume_blob(db, filename: str, raw_bytes: bytes, content_type: str, owner_id) -> ObjectId:
    if _is_mongomock(db):
        res = db["_mock_gridfs"].insert_one(
            {"filename": filename, "data": raw_bytes, "content_type": content_type, "owner_id": owner_id}
        )
        return res.inserted_id
    fs = gridfs.GridFS(db)
    return fs.put(raw_bytes, filename=filename, content_type=content_type, owner_id=str(owner_id))


def read_resume_blob(db, file_id: ObjectId) -> bytes | None:
    if _is_mongomock(db):
        doc = db["_mock_gridfs"].find_one({"_id": file_id})
        return doc["data"] if doc else None
    fs = gridfs.GridFS(db)
    if not fs.exists(file_id):
        return None
    return fs.get(file_id).read()


def delete_resume_blob(db, file_id: ObjectId):
    if _is_mongomock(db):
        db["_mock_gridfs"].delete_one({"_id": file_id})
        return
    fs = gridfs.GridFS(db)
    if fs.exists(file_id):
        fs.delete(file_id)
