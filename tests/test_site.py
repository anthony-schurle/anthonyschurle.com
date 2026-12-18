"""Run with python3 -B -m unittest discover -s tests -v from the repository root."""
from configparser import ConfigParser
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deploy"))
import sync


class WebsiteTests(unittest.TestCase):
    def test_files_and_links(self):
        sync.check(ROOT)
        ElementTree.parse(ROOT / "assets/mark.svg")
        html = (ROOT / "index.html").read_text(encoding="utf8")
        for content in ("mailto:as556@rice.edu", "https://github.com/anthony-schurle/Graft",
                        "COMP 182", "COMP 140", "finite model theory", "descriptive complexity",
                        "structural graph theory"):
            self.assertIn(content, html)
        research = html.split('<section id="research"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("?", research)
        self.assertNotIn("<figure", html)
        self.assertNotIn('id="differences"', html)

    def test_timer_and_service(self):
        timer = ConfigParser()
        service = ConfigParser()
        timer.read(ROOT / "deploy/anthony-site.timer")
        service.read(ROOT / "deploy/anthony-site.service")
        self.assertEqual(timer["Timer"]["Unit"], "anthony-site.service")
        self.assertEqual(timer["Timer"]["OnUnitInactiveSec"], "2min")
        self.assertEqual(service["Service"]["User"], "anthony-site")
        self.assertEqual(service["Service"]["StateDirectory"], sync.BASE.name)
        self.assertTrue(service["Service"].getboolean("NoNewPrivileges"))
        self.assertIn("/usr/local/lib/anthony-site/sync.py", service["Service"]["ExecStart"])

    def test_release_cycle(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src"
            dest = root / "deploy"
            source.mkdir()

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", str(source), "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgSign=false", *args],
                    env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}, text=True
                ).strip()

            def commit():
                git("add", "-A")
                git("commit", "-qm", "fixture")
                return git("rev-parse", "HEAD")

            def deploy(**kwargs):
                sync.update(dest, source.as_uri(), **kwargs)

            git("init", "-q", "-b", "main")
            for name in sync.FILES:
                target = source / name
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(ROOT / name, target)
            (source / "other.txt").write_text("Never part of a deployment.")
            first = commit()
            deploy()
            live = dest / "current"
            self.assertEqual(live.resolve().name, first)
            self.assertEqual({p.relative_to(live).as_posix() for p in live.rglob("*") if p.is_file()}, set(sync.FILES))
            deploy()
            self.assertFalse((dest / "previous").exists())
            git("switch", "-qc", "development")
            html = source / "index.html"
            html.write_text("Work in progress")
            commit()
            deploy()
            self.assertEqual(live.resolve().name, first)
            git("switch", "-q", "main")
            html.write_text(html.read_text() + "\n")
            second = commit()
            deploy()
            self.assertEqual(live.resolve().name, second)
            self.assertEqual((dest / "previous").resolve().name, first)
            deploy(rollback=True)
            deploy()
            self.assertEqual(live.resolve().name, first)
            deploy(resume=True)
            self.assertEqual(live.resolve().name, second)
            pdf = source / "assets/CV.pdf"
            pdf.write_bytes(b"%PDF-incomplete")
            commit()
            with self.assertRaises(ValueError):
                deploy()
            self.assertEqual(live.resolve().name, second)
            pdf.unlink()
            pdf.symlink_to("../other.txt")
            commit()
            with self.assertRaises(ValueError):
                deploy()
            self.assertEqual(live.resolve().name, second)
            self.assertEqual((live / "assets/CV.pdf").read_bytes(), (ROOT / "assets/CV.pdf").read_bytes())
            pdf.unlink()
            shutil.copyfile(ROOT / "assets/CV.pdf", pdf)
            for i in range(6):
                html.write_text(html.read_text() + "\n")
                latest = commit()
                deploy()
                self.assertEqual(live.resolve().name, latest)
            self.assertEqual(len(list((dest / "releases").iterdir())), 5)


if __name__ == "__main__":
    unittest.main()
