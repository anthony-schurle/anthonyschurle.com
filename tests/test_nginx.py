"""Exercise the verification script with a local stand-in for HTTPS."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NginxTests(unittest.TestCase):
    def test_install_and_verify_syntax(self):
        for script in ("install.sh", "verify-live.sh"):
            subprocess.run(["bash", "-n", str(ROOT / "deploy" / script)], check=True)

    def test_live_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            script = (ROOT / "deploy/verify-live.sh").read_text()
            script = script.replace("current=/var/lib/anthony-site/current", 'current="$FIXTURE"')
            fake = folder / "curl"
            fake.write_text("""#!/bin/bash
set -eu
url="${!#}"
[[ $url == https://www.anthonyschurle.com/* ]] || exit 2
asset="${url#https://www.anthonyschurle.com/}"
if [[ $asset == assets/CV.pdf && -n ${STALE_CV:-} ]]; then
    echo 'old CV'
else
    cat "$FIXTURE/${asset:-index.html}"
fi
""")
            fake.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], FIXTURE=str(ROOT))
            result = subprocess.run(["bash"], input=script, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.count("Verified /"), 8)
            result = subprocess.run(["bash"], input=script, env=dict(env, STALE_CV="1"),
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not verify /assets/CV.pdf", result.stderr)


if __name__ == "__main__":
    unittest.main()
