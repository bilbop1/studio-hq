import json
import tempfile
import unittest
from pathlib import Path

from feed_server import ROOT, projects, resource
from smoke import running, check_http


class Feed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name) / "config.json"
        self.row = dict(name="Sample", folder=".", status="Draft")
        self.save()

    def save(self):
        self.config.write_text(json.dumps(dict(projects=[self.row])))

    def test_example(self):
        rows, files = projects(ROOT / "hq_projects.example.json")
        self.assertEqual([r["number"] for r in rows], [1, 2])
        self.assertFalse(files)

    def test_schema(self):
        for field, value in (("name", ""), ("status", 3), ("video", "config.json"),
                             ("folder", "config.json"), ("extra", "x")):
            self.row[field] = value
            self.save()
            with self.assertRaises(ValueError):
                projects(self.config)
            self.setUpRow()

    def setUpRow(self):
        self.row = dict(name="Sample", folder=".", status="Draft")

    def test_duplicate(self):
        self.config.write_text('{"projects":[],"projects":[]}')
        with self.assertRaises(ValueError):
            projects(self.config)

    def test_shared_reviews(self):
        path = "/api/hq/sync"
        with running(resource(self.config)) as get:
            self.assertEqual(get(path, data="{}")[0], 400)
            self.assertEqual(get(path, data=json.dumps(dict(name="Sample", reviewed=True)))[0], 200)
            self.assertEqual(json.loads(get(path)[1])["reviewed"], ["Sample"])
        with running(resource(self.config)) as get:
            self.assertEqual(json.loads(get(path)[1])["revision"], 1)
            self.assertEqual(json.loads(get(path, data=json.dumps(
                dict(name="Sample", reviewed=False)))[1])["reviewed"], [])

    def test_sync(self):
        self.row["video"] = "preview.ogv"
        self.config.with_name("preview.ogv").write_bytes(b"OggS" + bytes(100))
        self.save()
        with running(resource(self.config)) as get:
            check_http(self, get, "/projects")
            row = json.loads(get("/projects")[1])[0]
            self.assertNotIn("folder", row)
            check_http(self, get, row["video"])
            self.row["status"] = "Ready"
            self.save()
            self.assertEqual(json.loads(get("/projects")[1])[0]["status"], "Ready")
            self.config.write_text("{}")
            self.assertEqual(get("/projects")[0], 503)
