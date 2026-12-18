#!/usr/bin/env python3
"""Install only the static website from the public main branch. Python 3.9+."""
import argparse
import fcntl
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser

REMOTE = "https://github.com/anthony-schurle/anthonyschurle.com.git"
BASE = Path("/var/lib/anthony-site")
FILES = (
    "index.html", "styles/style.css", "assets/anthony-schurle.jpg", "assets/CV.pdf",
    "assets/mark.svg", "assets/fonts/Lora_400Regular.ttf", "assets/fonts/DMSans_400Regular.ttf",
    "assets/fonts/DMSans_700Bold.ttf", "assets/fonts/DM-Sans-LICENSE.txt",
    "assets/fonts/Lora-LICENSE.txt",
)
MAX_BYTES = 8 * 1024 * 1024


class HomePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = set()
        self.ids = set()
        self.fragments = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            if attrs['id'] in self.ids:
                raise ValueError("Duplicate page ID")
            self.ids.add(attrs['id'])
        for k in ("href", "src"):
            url = attrs.get(k)
            if not url or url.startswith(("https://", "mailto:")):
                continue
            if url.startswith("#"):
                self.fragments.add(url[1:])
            else:
                self.references.add(url.split("?")[0].split("#")[0])


def check(folder):
    """Validate the same set locally and in the new release before switching."""
    for name in FILES:
        obj = folder / name
        if not obj.is_file() or obj.is_symlink() or not 0 < obj.stat().st_size <= MAX_BYTES:
            raise ValueError(f"Missing or invalid file: {name}")
        if obj.suffix == ".ttf" and obj.read_bytes()[:4] != b"\0\1\0\0":
            raise ValueError(f"Invalid font: {name}")
    pdf = (folder / "assets/CV.pdf").read_bytes()
    if not (pdf.startswith(b"%PDF-") and b"%%EOF" in pdf[-1024:]):
        raise ValueError("Incomplete CV")
    if not (folder / "assets/anthony-schurle.jpg").read_bytes().startswith(b"\xff\xd8\xff"):
        raise ValueError("Invalid photo")
    doc = HomePage()
    html = (folder / "index.html").read_text(encoding="utf8")
    doc.feed(html)
    doc.close()
    if "Anthony Schurle" not in html or "</html>" not in html or doc.fragments - doc.ids:
        raise ValueError("Incomplete homepage or broken anchor")
    if doc.references.difference(FILES) or not {"assets/CV.pdf", "styles/style.css"}.issubset(doc.references):
        raise ValueError("Unexpected local asset or missing CV or stylesheet link")
    css = (folder / "styles/style.css").read_text(encoding="utf8")
    if css.count("{") != css.count("}") or not css.strip():
        raise ValueError("Incomplete stylesheet")
    for url in re.findall(r"""url\(\s*["']?([^"')]+)""", css):
        path = (folder / "styles" / url).resolve().relative_to(folder.resolve())
        if path.as_posix() not in FILES:
            raise ValueError(f"Unknown CSS resource: {url}")


def fetch(base, remote):
    repo = base / "cache.git"
    repo.mkdir(mode=0o700, exist_ok=True)

    def git(*args):
        return subprocess.check_output(
            ["git", "--git-dir=" + str(repo), *args], timeout=90,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": os.devnull},
        )
    if not (repo / "HEAD").exists():
        git("init", "-q", "--bare")
    # Keep a tracking ref so repeated polls can reuse the existing objects.
    git("fetch", "-q", "--no-tags", "--depth=1", remote,
        "+refs/heads/main:refs/remotes/origin/main")
    rev = git("rev-parse", "--verify", "FETCH_HEAD^{commit}").decode().strip()

    def read(name):
        entry = git("ls-tree", rev, "--", name)
        if not entry.startswith(b"100644 blob ") or not entry.endswith(b"\t" + name.encode() + b"\n"):
            raise ValueError(f"Expected a regular file: {name}")
        obj = rev + ":" + name
        if int(git("cat-file", "-s", obj)) > MAX_BYTES:
            raise ValueError(f"File too large: {name}")
        return git("cat-file", "blob", obj)

    return rev, read


def pointer(base, name, target):
    tmp = base / (name + ".new")
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(target)
    os.replace(tmp, base / name)


def update(base=BASE, remote=REMOTE, *, rollback=False, resume=False):
    base.mkdir(parents=True, exist_ok=True)
    releases = base / "releases"
    releases.mkdir(exist_ok=True)
    active = base / "current"
    previous = base / "previous"
    paused = base / "paused"
    with (base / "deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if rollback:
            if not previous.is_symlink():
                raise ValueError("No prior release available")
            check(previous.resolve(strict=True))
            paused.touch()
            pointer(base, "current", os.readlink(previous))
            print("Rolled back. Automatic updates paused until --resume.")
            return
        if paused.exists() and not resume:
            print("Deployment paused after rollback.")
            return
        rev, read = fetch(base, remote)
        dest = releases / rev
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=releases, prefix=".staging-") as tmp:
                folder = Path(tmp)
                for name in FILES:
                    out = folder / name
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(read(name))
                check(folder)
                folder.chmod(0o755)
                folder.rename(dest)
        else:
            check(dest)
        if active.resolve() != dest.resolve():
            if active.is_symlink() and active.is_dir():
                pointer(base, "previous", os.readlink(active))
            pointer(base, "current", dest.relative_to(base))
            print("Activated", rev)
        if resume:
            paused.unlink(missing_ok=True)
        keep = {active.resolve(), previous.resolve()}
        older = sorted((p for p in releases.iterdir() if re.fullmatch("[a-f0-9]{40,64}", p.name)
                        and p.is_dir() and not p.is_symlink() and p.resolve() not in keep),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        for old in older[3:]:
            shutil.rmtree(old)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", type=Path, help="check a local project without deploying")
    mode.add_argument("--rollback", action="store_true", help="restore previous release and pause")
    mode.add_argument("--resume", action="store_true", help="deploy main and resume after rollback")
    args = parser.parse_args()
    if args.check:
        check(args.check)
        print("Static files verified.")
    else:
        if os.geteuid() == 0:
            parser.error("Run updates as the unprivileged anthony-site account.")
        os.umask(0o022)
        update(rollback=args.rollback, resume=args.resume)
