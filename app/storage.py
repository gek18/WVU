"""Private issue images. Only the Flask server contacts Supabase Storage."""
import json
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from urllib.parse import quote

from flask import Response, abort, current_app, send_from_directory

BUCKET = "issue-photos"
TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}


class StorageError(Exception):
    pass


def _request(method, path, body=None, content_type="application/json"):
    cfg = current_app.config
    conn = HTTPSConnection(cfg["STORAGE_HOST"], timeout=12)
    try:
        conn.request(method, "/storage/v1/" + path, body=body, headers={
            "apikey": cfg["SUPABASE_SECRET_KEY"], "Content-Type": content_type,
        })
        response = conn.getresponse()
        data = response.read()
        if response.status == 404 and method == "GET" and path.startswith("object/"):
            abort(404)
        if not 200 <= response.status < 300:
            raise StorageError(f"Storage {method} returned HTTP {response.status}")
        return data
    except (HTTPException, OSError) as exc:
        raise StorageError("Supabase Storage unavailable") from exc
    finally:
        conn.close()


def ensure_bucket():
    buckets = json.loads(_request("GET", "bucket"))
    for bucket in buckets:
        if bucket["id"] == BUCKET:
            if bucket.get("public") is not False:
                raise StorageError("issue-photos must be private")
            return
    body = {"id": BUCKET, "name": BUCKET, "public": False,
            "file_size_limit": 5242880, "allowed_mime_types": sorted(set(TYPES.values()))}
    _request("POST", "bucket", json.dumps(body).encode())


def save(photo, filename):
    cfg = current_app.config
    if cfg.get("STORAGE_HOST"):
        _request("POST", f"object/{BUCKET}/{filename}", photo.read(), TYPES[filename.rsplit(".", 1)[1]])
    else:
        photo.save(Path(cfg["UPLOAD_FOLDER"]) / filename)


def serve(filename):
    cfg = current_app.config
    if cfg.get("STORAGE_HOST"):
        data = _request("GET", f"object/authenticated/{BUCKET}/{quote(filename, safe='')}")
        response = Response(data, mimetype=TYPES.get(filename.rsplit(".", 1)[-1], "application/octet-stream"))
    else:
        response = send_from_directory(cfg["UPLOAD_FOLDER"], filename)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def remove(filename):
    cfg = current_app.config
    if cfg.get("STORAGE_HOST"):
        _request("DELETE", f"object/{BUCKET}", json.dumps({"prefixes": [filename]}).encode())
    else:
        (Path(cfg["UPLOAD_FOLDER"]) / filename).unlink(missing_ok=True)
