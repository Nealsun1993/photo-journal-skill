"""Run with python3 scripts/test_journal.py. All data is temporary and synthetic."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw


CLI = Path(__file__).with_name("journal.py").resolve()


def fixture(path, color, make, orientation=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (144, 96), color)
    ImageDraw.Draw(image).rectangle((18, 10, 48, 40), fill="white")
    exif = Image.Exif()
    exif[271], exif[274], exif[270] = make, orientation, "EXIF_PRIVATE_MARKER"
    image.save(path, exif=exif)


class JournalTest(unittest.TestCase):
    def cli(self, *args, error=None):
        proc = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                              cwd=self.root, capture_output=True, text=True, timeout=30)
        self.assertNotIn("Traceback", proc.stderr)
        if error is None:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertIn(error, proc.stderr)
        return proc

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "输入 集"
        self.project = self.root / "手帐"
        self.config = self.project / "project.json"
        self.output = self.root / "preview.html"
        self.first = self.source / "A" / "private2.jpg"
        fixture(self.first, "red", "SONY", 6)
        fixture(self.first.with_name("private10.jpg"), "blue", "Panasonic")
        fixture(self.source / "B" / "private3.jpg", "orange", "NIKON CORPORATION")
        (self.source / "B" / "copy.jpg").write_bytes(self.first.read_bytes())
        (self.source / "broken.jpg").write_bytes(b"invalid image")
        self.imported = self.cli("init", self.source, self.project)
        self.data = json.loads(self.config.read_text("utf-8"))

    def write(self):
        self.config.write_text(json.dumps(self.data), encoding="utf-8")

    def test_init(self):
        self.assertIn("broken.jpg", self.imported.stderr)
        self.assertIn("copy.jpg", self.imported.stdout)
        self.assertEqual(list(self.data["photos"]), ["P001", "P002", "P003"])
        self.assertEqual([p["brand"] for p in self.data["photos"].values()],
                         ["SONY", "LUMIX", "Nikon"])
        self.assertEqual(self.data["groups"][0]["ids"], ["P001", "P002"])
        self.assertTrue((self.project / "sheet-01.jpg").is_file())
        for key in self.data["photos"]:
            with Image.open(self.project / "media" / (key + ".jpg")) as copy:
                self.assertFalse(copy.getexif())
                if key == "P001":
                    self.assertEqual(copy.size, (96, 144))
        with Image.open(self.first) as original:
            self.assertEqual(original.getexif()[270], "EXIF_PRIVATE_MARKER")
        before = self.config.read_bytes()
        self.cli("init", self.source, self.project, error="已存在")
        self.assertEqual(before, self.config.read_bytes())

    def test_add(self):
        extra = self.root / "候选"
        fixture(extra / "green.jpg", "green", "unknown")
        self.cli("add", extra, self.project)
        self.cli("add", extra, self.project)
        current = json.loads(self.config.read_text("utf-8"))
        self.assertEqual(len(current["photos"]), 4)
        self.assertEqual(current["photos"]["P004"]["brand"], "")
        for field in ("groups", "window"):
            self.assertEqual(current[field], self.data[field])
        self.cli("check", self.project)

    def test_invalid_selection(self):
        group = self.data["groups"][0]
        for field, value, error in [("cover", "P003", "封面"),
                                    ("ids", ["P001", "P001"], "重复"),
                                    ("ids", ["P001", "P003"], "重复")]:
            with self.subTest(field=field, value=value):
                old, group[field] = group[field], value
                self.write()
                self.cli("check", self.project, error=error)
                group[field] = old
        self.data["window"] = "P999"
        self.write()
        self.cli("check", self.project, error="window")

    def test_changed_copy(self):
        (self.project / "media" / "P001.jpg").write_bytes(self.first.read_bytes())
        self.cli("check", self.project, error="副本被改动")

    def test_publication(self):
        bio = "</script><x-test>&"
        private = "HIDDEN_CONTACT"
        self.data["profile"].update(name="TEST", bio=bio, contact=private, allow_contact=False)
        self.data["notes"]["pending"].append("PRIVATE_NOTE")
        self.data["groups"][0].update(ids=["P002"], cover="P002")
        self.data["window"] = "P003"
        self.write()
        self.cli("build", self.project, self.output)
        self.cli("verify", self.project, self.output)
        page = self.output.read_text("utf-8")

        def encoded(key):
            content = (self.project / "media" / (key + ".jpg")).read_bytes()
            return base64.b64encode(content).decode("ascii")

        for marker in [private, "PRIVATE_NOTE", "private2.jpg", "private10.jpg",
                       "EXIF_PRIVATE_MARKER", bio, "<x-test>", encoded("P001")]:
            self.assertFalse(marker in page, marker[:36])
        start = page.index('{"profile":')
        public, _ = json.JSONDecoder().raw_decode(page, start)
        self.assertEqual(public["profile"], {"name": "TEST", "bio": bio})
        self.assertEqual(public["window"], 1)
        self.assertEqual([g["cover"] for g in public["groups"]], [0, 1])
        self.assertEqual([p["src"].split(",", 1)[1] for p in public["photos"]],
                         [encoded("P002"), encoded("P003")])
        self.data["profile"]["allow_contact"] = True
        self.write()
        self.cli("verify", self.project, self.output, error="不一致")
        self.cli("build", self.project, self.output, error="已存在")
        self.assertTrue(self.output.read_text("utf-8") == page, "旧版被改写")
        second = self.root / "v2.html"
        self.cli("build", self.project, second)
        self.assertTrue(private in second.read_text("utf-8"), "授权的联系项未导出")


if __name__ == "__main__":
    unittest.main()
