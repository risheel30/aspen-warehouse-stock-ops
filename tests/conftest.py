"""Shared pytest fixtures.

Each test runs against a freshly seeded store. Auth handles are named after the
seeded users so tests read cleanly.
"""

import pytest
from fastapi.testclient import TestClient

from warehouse.app import app
from warehouse import store


@pytest.fixture(autouse=True)
def fresh_store():
    store.reset_store()
    yield
    store.reset_store()


@pytest.fixture
def client():
    return TestClient(app)


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


# operators and manager in warehouse A
@pytest.fixture
def auth_risheel():
    return _auth("tok-risheel")


@pytest.fixture
def auth_vaibhav():
    return _auth("tok-vaibhav")


@pytest.fixture
def auth_priya():
    # manager of warehouse A
    return _auth("tok-priya")


# operator in warehouse B
@pytest.fixture
def auth_manthan():
    return _auth("tok-manthan")
