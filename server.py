#!/usr/bin/env python3
"""post-tracker: local cooldown tracker. Python 3 stdlib only.

Run: python3 server.py [--port N]
Data: ~/.local/share/post-tracker/data.json (override env POST_TRACKER_DATA)
"""
import argparse
import errno
import json
import os
import re
import sys
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = os.path.join(HERE, "data.json")
DATA_PATH = os.environ.get("POST_TRACKER_DATA", DEFAULT_DATA)


# ---------- storage ----------

def load():
    """Read data file. Return default structure if missing."""
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {"version": 1, "items": []}
    if not isinstance(data, dict) or "items" not in data:
        return {"version": 1, "items": []}
    return data


def save(data):
    """Atomic write: tmp file + os.replace."""
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    tmp = DATA_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, DATA_PATH)


def normalize_url(url):
    """Ensure url has a scheme so the browser treats it as absolute.

    Without this a value like "x.com" is resolved relative to the app origin
    (localhost), so the link points at the wrong place.
    """
    url = url.strip()
    if not url:
        return url
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "https://" + url
    return url


def find(data, item_id):
    for it in data["items"]:
        if it["id"] == item_id:
            return it
    return None


# ---------- derived state ----------

def with_state(item, now):
    ready_at = None
    if item["last_post"] is not None:
        ready_at = item["last_post"] + item["cooldown"]
    ready = ready_at is None or now >= ready_at
    remaining = 0 if ready_at is None else max(0, int(ready_at - now))
    out = dict(item)
    out["url"] = normalize_url(item["url"])  # fix legacy items stored without scheme
    out["ready"] = ready
    out["ready_at"] = ready_at
    out["remaining"] = remaining
    return out


# ---------- request handling ----------

class Handler(BaseHTTPRequestHandler):
    server_version = "post-tracker/1"
    verbose = False             # set by main(); per-request logs only when True

    def log_message(self, fmt, *args):
        if Handler.verbose:
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # -- helpers --

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, msg):
        self._send_json({"error": msg}, status)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            obj = json.loads(raw)
        except (ValueError, json.JSONDecodeError):
            return None
        return obj if isinstance(obj, dict) else None

    def _serve_index(self):
        path = os.path.join(HERE, "index.html")
        try:
            with open(path, "rb") as f:
                body = f.read()
        except FileNotFoundError:
            self._error(404, "index.html not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # -- routes --

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self._serve_index()
        elif self.path == "/api/items":
            now = time.time()
            data = load()
            # keep creation order so cards stay in a fixed position
            items = [with_state(it, now) for it in data["items"]]
            self._send_json({"items": items})
        else:
            self._error(404, "not found")

    def do_POST(self):
        m = re.fullmatch(r"/api/items/([^/]+)/(posted|unpost)", self.path)
        if self.path == "/api/items":
            self._create()
        elif m:
            if m.group(2) == "posted":
                self._posted(m.group(1))
            else:
                self._unpost(m.group(1))
        else:
            self._error(404, "not found")

    def do_PUT(self):
        m = re.fullmatch(r"/api/items/([^/]+)", self.path)
        if m:
            self._edit(m.group(1))
        else:
            self._error(404, "not found")

    def do_DELETE(self):
        m = re.fullmatch(r"/api/items/([^/]+)", self.path)
        if m:
            self._delete(m.group(1))
        else:
            self._error(404, "not found")

    # -- handlers --

    def _create(self):
        body = self._read_body()
        if body is None:
            return self._error(400, "invalid JSON")
        url = normalize_url(body.get("url") or "")
        if not url:
            return self._error(400, "url required")
        cooldown = body.get("cooldown")
        if not isinstance(cooldown, (int, float)) or cooldown <= 0:
            return self._error(400, "cooldown must be > 0 seconds")
        item = {
            "id": uuid.uuid4().hex,
            "name": (body.get("name") or "").strip(),
            "url": url,
            "cooldown": int(cooldown),
            "last_post": None,
            "history": [],
        }
        data = load()
        data["items"].append(item)
        save(data)
        self._send_json(with_state(item, time.time()), 201)

    def _edit(self, item_id):
        body = self._read_body()
        if body is None:
            return self._error(400, "invalid JSON")
        data = load()
        item = find(data, item_id)
        if item is None:
            return self._error(404, "item not found")
        if "name" in body:
            item["name"] = (body.get("name") or "").strip()
        if "url" in body:
            url = normalize_url(body.get("url") or "")
            if not url:
                return self._error(400, "url cannot be empty")
            item["url"] = url
        if "cooldown" in body:
            cd = body.get("cooldown")
            if not isinstance(cd, (int, float)) or cd <= 0:
                return self._error(400, "cooldown must be > 0 seconds")
            item["cooldown"] = int(cd)
        # never touch last_post here
        save(data)
        self._send_json(with_state(item, time.time()))

    def _delete(self, item_id):
        data = load()
        item = find(data, item_id)
        if item is None:
            return self._error(404, "item not found")
        data["items"] = [it for it in data["items"] if it["id"] != item_id]
        save(data)
        self._send_json({"ok": True})

    def _posted(self, item_id):
        data = load()
        item = find(data, item_id)
        if item is None:
            return self._error(404, "item not found")
        now = time.time()
        item["last_post"] = now
        item["history"].append(now)
        save(data)
        self._send_json(with_state(item, now))

    def _unpost(self, item_id):
        """Reset to ready: clear last_post, drop the trailing history entry."""
        data = load()
        item = find(data, item_id)
        if item is None:
            return self._error(404, "item not found")
        if item["history"]:
            item["history"].pop()
        item["last_post"] = None
        save(data)
        self._send_json(with_state(item, time.time()))


def main():
    parser = argparse.ArgumentParser(description="post-tracker server")
    default_port = int(os.environ.get("PORT", 8765))
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open the browser on start")
    parser.add_argument("--verbose", action="store_true",
                        help="log every HTTP request to stderr (for debugging)")
    args = parser.parse_args()
    Handler.verbose = args.verbose

    url = "http://localhost:%d" % args.port
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as e:
        if e.errno == errno.EADDRINUSE:
            # already running: don't start a second instance, just open the tab
            print("Post-Tracker ya está corriendo en %s" % url)
            if not args.no_browser:
                try:
                    webbrowser.open(url)
                except Exception:
                    pass
            return
        raise
    print("post-tracker on %s  (data: %s)" % (url, DATA_PATH))
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
        httpd.shutdown()


if __name__ == "__main__":
    main()
