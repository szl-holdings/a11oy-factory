"""The actual HTTP server and Docker stage must close the referenced asset set."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "/szl-holo-v2.css": "text/css; charset=utf-8",
    "/szl-holo-v2.js": "text/javascript; charset=utf-8",
}


class HologramAssetContractTests(unittest.TestCase):
    def test_docker_stage_serves_only_exact_assets_without_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            copied = set()
            for line in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines():
                match = re.fullmatch(r"COPY (?:--\S+ )+(.+) (\./\S*)", line)
                if match is None:
                    continue
                sources, destination = match.groups()
                names = sources.split()
                for index, source in enumerate(names):
                    source_path = ROOT / source
                    self.assertTrue(source_path.exists(), source)
                    target = stage / destination.removeprefix("./")
                    if len(names) > 1:
                        target /= Path(source).name
                    if source_path.is_dir():
                        shutil.copytree(source_path, target)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(source_path, target)
                    copied.add(source)
            self.assertEqual(
                {"space/server.py", "space/index.html", "space/szl-holo-v2.css", "space/szl-holo-v2.js"},
                {path for path in copied if path.startswith("space/")},
            )
            probe = f'''
import json
import threading
from http.client import HTTPConnection
from pathlib import Path
import a11oy_factory
import server

root = Path.cwd()
assert Path(server.__file__).parent == root
assert Path(a11oy_factory.__file__).is_relative_to(root)
assert not (root / "space").exists()
expected_assets = {ASSETS!r}
assert set(server.ASSET_PATHS) == set(expected_assets)
for path, mime in expected_assets.items():
    assert (root / path[1:]).is_file(), path
httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
thread = threading.Thread(target=httpd.serve_forever)
thread.start()
def request(method, path):
    connection = HTTPConnection("127.0.0.1", httpd.server_port, timeout=10)
    connection.request(method, path)
    response = connection.getresponse()
    result = response.status, response.getheader("Content-Type"), response.read()
    connection.close()
    return result
try:
    for path, mime in expected_assets.items():
        status, actual_mime, body = request("GET", path)
        assert (status, actual_mime) == (200, mime), (path, status, actual_mime)
        assert body == (root / path[1:]).read_bytes(), path
        status, actual_mime, body = request("HEAD", path)
        assert (status, actual_mime, body) == (200, mime, b""), path
    for path in ("/../server.py", "/%2e%2e/server.py", "/szl-holo-v2.js/extra"):
        for method in ("GET", "HEAD"):
            assert request(method, path)[0] == 404, (method, path)
    (root / "szl-holo-v2.js").unlink()
    for method in ("GET", "HEAD"):
        assert request(method, "/szl-holo-v2.js")[0] == 503, method
finally:
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=10)
assert not thread.is_alive()
print("STAGED_ASSET_CONTRACT_OK")
'''
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            result = subprocess.run(
                [sys.executable, "-B", "-c", probe],
                cwd=stage,
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "STAGED_ASSET_CONTRACT_OK")


if __name__ == "__main__":
    unittest.main()
