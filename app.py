"""Cloud-Based Task Management System - Flask backend using Google Cloud Firestore."""
import logging
import os

from flask import Flask, jsonify, render_template, request
from google.cloud import firestore
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

COLLECTION = "tasks"
MAX_TITLE = 100
MAX_DESCRIPTION = 500

_db = None


def get_db():
    """Create the Firestore client once. It picks up credentials automatically:
    - locally: from `gcloud auth application-default login`
    - on Cloud Run: from the service account attached to the service."""
    global _db
    if _db is None:
        _db = firestore.Client()
    return _db


def tasks_ref():
    return get_db().collection(COLLECTION)


def error(message, status):
    return jsonify({"error": message}), status


def serialize(doc):
    data = doc.to_dict() or {}
    created = data.get("created_at")
    return {
        "id": doc.id,
        "title": data.get("title", ""),
        "description": data.get("description", ""),
        "completed": bool(data.get("completed", False)),
        "created_at": created.isoformat() if created else None,
    }


def validate(payload, require_title):
    """Return (clean_fields, error_message)."""
    if not isinstance(payload, dict):
        return None, "Request body must be JSON."
    clean = {}

    if "title" in payload or require_title:
        title = payload.get("title")
        if not isinstance(title, str) or not title.strip():
            return None, "Title is required."
        if len(title.strip()) > MAX_TITLE:
            return None, f"Title must be at most {MAX_TITLE} characters."
        clean["title"] = title.strip()

    if "description" in payload:
        description = payload.get("description")
        if not isinstance(description, str):
            return None, "Description must be text."
        if len(description.strip()) > MAX_DESCRIPTION:
            return None, f"Description must be at most {MAX_DESCRIPTION} characters."
        clean["description"] = description.strip()

    if "completed" in payload:
        if not isinstance(payload["completed"], bool):
            return None, "Completed must be true or false."
        clean["completed"] = payload["completed"]

    return clean, None


# ---------- Pages ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ---------- REST API ----------
@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    docs = tasks_ref().order_by("created_at", direction=firestore.Query.DESCENDING).stream()
    return jsonify([serialize(d) for d in docs])


@app.route("/api/tasks", methods=["POST"])
def create_task():
    clean, problem = validate(request.get_json(silent=True), require_title=True)
    if problem:
        return error(problem, 400)
    clean.setdefault("description", "")
    clean["completed"] = False
    clean["created_at"] = firestore.SERVER_TIMESTAMP
    _, ref = tasks_ref().add(clean)
    return jsonify(serialize(ref.get())), 201


@app.route("/api/tasks/<task_id>", methods=["PUT"])
def update_task(task_id):
    clean, problem = validate(request.get_json(silent=True), require_title=False)
    if problem:
        return error(problem, 400)
    if not clean:
        return error("Nothing to update.", 400)
    ref = tasks_ref().document(task_id)
    if not ref.get().exists:
        return error("Task not found.", 404)
    ref.update(clean)
    return jsonify(serialize(ref.get()))


@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    ref = tasks_ref().document(task_id)
    if not ref.get().exists:
        return error("Task not found.", 404)
    ref.delete()
    return jsonify({"message": "Task deleted."})


@app.errorhandler(Exception)
def handle_exception(exc):
    if isinstance(exc, HTTPException):
        if request.path.startswith("/api/"):
            return error(exc.description, exc.code)
        return exc
    app.logger.exception("Unhandled error")
    return error("Internal server error. Check the server logs.", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=True)
