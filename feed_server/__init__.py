"""Read the local manifest on every request. Only publish selected fields."""

import json
from threading import Lock
from pathlib import Path

from local_http import document, read_config

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 32 * 1024 * 1024


def projects(config):
    data = read_config(config)
    if not isinstance(data, dict) or set(data) != {"projects"}:
        raise ValueError("Expected projects object")
    rows = data["projects"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 40:
        raise ValueError("Expected 1 to 40 offices")
    public, files = [], {}
    names = set()
    for number, row in enumerate(rows, 1):
        required = {"folder", "name", "status"}
        if not isinstance(row, dict) or not required <= row.keys() <= required | {"video"}:
            raise ValueError("Check project fields")
        if any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise ValueError("Use nonempty text")
        if len(row["name"]) > 32 or len(row["status"]) > 120:
            raise ValueError("Shorten name or board text")
        if row["name"] in names:
            raise ValueError("Use distinct names")
        names.add(row["name"])
        folder = (config.parent / row["folder"]).resolve(strict=True)
        if not folder.is_dir():
            raise ValueError("Expected project directory")
        item = dict(number=number, name=row["name"], status=row["status"], video="")
        if "video" in row:
            clip = (folder / row["video"]).resolve(strict=True)
            if not clip.is_relative_to(folder) or clip.suffix.lower() != ".ogv" or not clip.is_file():
                raise ValueError("Choose an OGV inside the project")
            info = clip.stat()
            if not 0 < info.st_size <= MAX_BYTES:
                raise ValueError("Choose a preview up to 32 MiB")
            route = f"/clips/{number}/{info.st_mtime_ns}-{info.st_size}.ogv"
            files[route] = clip
            item["video"] = route
        public.append(item)
    return public, files


def resource(config):
    lock = Lock()
    saved = config.with_name("reviews.json")
    state = read_config(saved) if saved.exists() else {"revision": 0, "reviewed": []}

    def get(path, update=...):
        rows, files = projects(config)
        if path == "/api/hq/sync":
            with lock:
                names = {row["name"] for row in rows}
                reviewed = names.intersection(state["reviewed"])
                if update is not ...:
                    if (not isinstance(update, dict) or set(update) != {"name", "reviewed"}
                            or type(update["reviewed"]) is not bool or update["name"] not in names):
                        raise ValueError("Expected project and review flag")
                    if update["reviewed"]:
                        reviewed.add(update["name"])
                    else:
                        reviewed.discard(update["name"])
                    candidate = dict(revision=state["revision"] + 1, reviewed=sorted(reviewed))
                    temp = saved.with_suffix(".tmp")
                    temp.write_text(json.dumps(candidate), encoding="utf8")
                    temp.replace(saved)
                    state.update(candidate)
                return document(dict(revision=state["revision"], reviewed=sorted(reviewed)))
        if path == "/projects":
            return document(rows)
        return "video/ogg", files[path].open("rb")
    return get
