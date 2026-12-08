"""Offline API tests using an in-memory fake instead of Firestore.
Run with:  python -m unittest discover tests
These check the API logic only; real Firestore is tested via the steps in the README."""
import itertools
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as task_app  # noqa: E402


class FakeDoc:
    def __init__(self, store, doc_id):
        self.store, self.id = store, doc_id

    @property
    def exists(self):
        return self.id in self.store

    def to_dict(self):
        return dict(self.store[self.id]) if self.exists else None


class FakeRef:
    def __init__(self, store, doc_id):
        self.store, self.id = store, doc_id

    def get(self):
        return FakeDoc(self.store, self.id)

    def update(self, fields):
        self.store[self.id].update(fields)

    def delete(self):
        del self.store[self.id]


class FakeCollection:
    counter = itertools.count(1)

    def __init__(self):
        self.store = {}

    def add(self, data):
        doc_id = "id%d" % next(self.counter)
        data = dict(data)
        data["created_at"] = datetime.now(timezone.utc)
        self.store[doc_id] = data
        return None, FakeRef(self.store, doc_id)

    def document(self, doc_id):
        return FakeRef(self.store, doc_id)

    def order_by(self, *args, **kwargs):
        return self

    def stream(self):
        return [FakeDoc(self.store, k) for k in reversed(list(self.store))]


class FakeDB:
    def __init__(self):
        self.col = FakeCollection()

    def collection(self, name):
        return self.col


class TaskApiTests(unittest.TestCase):
    def setUp(self):
        task_app._db = FakeDB()
        self.client = task_app.app.test_client()

    def test_full_crud_flow(self):
        r = self.client.post("/api/tasks", json={"title": "Learn GCP", "description": "Cloud Run"})
        self.assertEqual(r.status_code, 201)
        task = r.get_json()
        self.assertFalse(task["completed"])

        self.assertEqual(len(self.client.get("/api/tasks").get_json()), 1)

        r = self.client.put("/api/tasks/" + task["id"], json={"completed": True})
        self.assertTrue(r.get_json()["completed"])

        r = self.client.put("/api/tasks/" + task["id"], json={"title": "Learn GCP well"})
        self.assertEqual(r.get_json()["title"], "Learn GCP well")

        self.assertEqual(self.client.delete("/api/tasks/" + task["id"]).status_code, 200)
        self.assertEqual(self.client.get("/api/tasks").get_json(), [])

    def test_validation_and_not_found(self):
        self.assertEqual(self.client.post("/api/tasks", json={"title": "  "}).status_code, 400)
        self.assertEqual(self.client.post("/api/tasks", json={"title": "x" * 101}).status_code, 400)
        self.assertEqual(self.client.put("/api/tasks/nope", json={"completed": True}).status_code, 404)
        self.assertEqual(self.client.delete("/api/tasks/nope").status_code, 404)

    def test_health_and_home(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()
