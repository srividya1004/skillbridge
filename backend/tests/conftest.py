import os
import sys
import mongomock
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app


@pytest.fixture()
def mock_db():
    client = mongomock.MongoClient()
    return client["skillbridge_test"]


@pytest.fixture()
def app(mock_db):
    application = create_app("testing", db_override=mock_db)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def unconfigured_app():
    old_uri = os.environ.pop("MONGODB_URI", None)
    try:
        application = create_app("testing")
        yield application
    finally:
        if old_uri is not None:
            os.environ["MONGODB_URI"] = old_uri
