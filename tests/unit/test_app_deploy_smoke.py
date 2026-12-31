"""`app/deploy_smoke.sh`, run by its own bash and curl against a small stand-in for the site.

The script decides whether a new frontend revision gets traffic (app/cloudbuild.yaml, step "smoke"), and its first real
run is a deploy. So each test starts a server on a free local port that answers like the site, breaks one thing at a
time, and reads the script's verdict. Every broken answer is a 200, because the script retries an error for 25 seconds.
"""

import gzip
import os
import subprocess
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
SMOKE = REPO_ROOT / "app" / "deploy_smoke.sh"
NONCE = "0123456789abcdef0123456789abcdef"
SECRET = "s3cret-for-the-test"


@dataclass
class Site:
    """What the stand-in answers; a test changes one field to break one thing."""

    gate: str | None = "ok"
    csp_nonce: str = NONCE
    second_tag: str = f'<script nonce="{NONCE}" src="/b.js"></script>'
    script_tags: bool = True
    precompressed_shell: bool = False
    crawlers_get_the_shell: bool = False
    drops_the_route: bool = False
    prerendered_categories: tuple[str, ...] = ("Search Engine Crawler",)
    robots: str = "User-agent: *\nSitemap: https://anyplot.ai/sitemap.xml\n"
    llms: str = "# anyplot — any library\n"
    llms_type: str = "text/plain; charset=utf-8"
    url: str = ""
    seen: list[tuple[str, dict[str, str]]] = field(default_factory=list)

    def shell(self, stamped: bool = True) -> str:
        first = f'<script nonce="{NONCE}">let a = 1</script>' if stamped else "<script>let a = 1</script>"
        second = self.second_tag if stamped else '<script src="/b.js"></script>'
        tags = first + second if self.script_tags else ""
        return f'<html><head>{tags}</head><body><div id="root"></div></body></html>'

    def page(self, path: str) -> str:
        route = "/" if self.drops_the_route else path
        return f'<html><head><link rel="canonical" href="https://anyplot.ai{route}" /></head></html>'


@pytest.fixture
def site() -> Iterator[Site]:
    state = Site()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            """Keep the test output quiet."""

        def do_GET(self) -> None:
            state.seen.append((self.path, {name.lower(): value for name, value in self.headers.items()}))
            headers = {"Content-Type": "text/html; charset=utf-8"}
            crawler = "Googlebot" in self.headers.get("User-Agent", "") and not state.crawlers_get_the_shell
            verified = self.headers.get("X-Verified-Bot-Category") in state.prerendered_categories
            if self.path == "/_health":
                body = b"ok"
                if state.gate is not None:
                    headers["X-Origin-Gate"] = state.gate
            elif self.path == "/robots.txt":
                body = state.robots.encode()
            elif self.path == "/llms.txt":
                body, headers["Content-Type"] = state.llms.encode(), state.llms_type
            elif crawler or verified:
                body = state.page(self.path).encode()
            else:
                headers["Content-Security-Policy"] = f"script-src 'self' 'nonce-{state.csp_nonce}'"
                body = state.shell().encode()
                if state.precompressed_shell and "gzip" in self.headers.get("Accept-Encoding", ""):
                    body, headers["Content-Encoding"] = gzip.compress(state.shell(stamped=False).encode()), "gzip"
            self.send_response(200)
            for name, value in {**headers, "Content-Length": str(len(body))}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    state.url = f"http://127.0.0.1:{server.server_port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield state
    server.shutdown()
    server.server_close()
    thread.join()


def _smoke(site: Site, workdir: Path, secret: str = SECRET) -> tuple[int, str]:
    result = subprocess.run(
        ["bash", str(SMOKE), site.url],
        cwd=workdir,
        env={"PATH": os.environ["PATH"], "NO_PROXY": "127.0.0.1", "ORIGIN_SECRET": secret},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return result.returncode, result.stdout + result.stderr


def test_a_healthy_candidate_passes_and_every_probe_sends_the_secret(site: Site, tmp_path: Path) -> None:
    code, output = _smoke(site, tmp_path)

    assert code == 0, output
    assert "origin gate: ok" in output and "OK: all 2 script tags" in output, output
    assert [path for path, _ in site.seen] == [
        "/_health",
        "/",
        "/",
        "/",
        "/scatter-basic",
        "/scatter-basic",
        "/scatter-basic",
        "/robots.txt",
        "/llms.txt",
        "/llms.txt",
    ]
    assert {headers.get("x-origin-secret") for _, headers in site.seen} == {SECRET}
    assert SECRET not in output
    assert [headers.get("x-verified-bot-category") for _, headers in site.seen if _ == "/scatter-basic"] == [
        None,
        "Search Engine Crawler",
        "Monitoring & Analytics",
    ]


def test_without_a_secret_the_probes_run_bare_while_the_gate_is_off(site: Site, tmp_path: Path) -> None:
    site.gate = "off"
    code, output = _smoke(site, tmp_path, secret="")

    assert code == 0, output
    assert not any("x-origin-secret" in headers for _, headers in site.seen)


@pytest.mark.parametrize(
    ("broken", "verdict"),
    [
        ({"gate": "missing"}, "this build sent no secret"),
        ({"gate": "mismatch"}, "not the one it was given"),
        ({"gate": None}, "carries no X-Origin-Gate header"),
        ({"csp_nonce": ""}, "carries no 32-hex-digit nonce"),
        ({"script_tags": False}, "served no <script> tag at all"),
        ({"second_tag": '<script src="/b.js"></script>'}, "1 of 2 <script> tag(s)"),
        ({"second_tag": f'<script nonce="{"f" * 32}"></script>'}, "1 of 2 <script> tag(s)"),
        ({"precompressed_shell": True}, "0 of 2 <script> tag(s)"),
        ({"crawlers_get_the_shell": True}, "a crawler did not get the prerendered home page"),
        ({"drops_the_route": True}, "a crawler did not get the prerendered page for this route"),
        ({"prerendered_categories": ()}, "a verified crawler without a token did not get the prerendered page"),
        (
            {"prerendered_categories": ("Search Engine Crawler", "Monitoring & Analytics")},
            "a verified bot of a category that is not prerendered did not get the app",
        ),
        ({"robots": "User-agent: *\n"}, "robots.txt did not come from the location = bypass"),
        ({"llms": "an empty page\n"}, "llms.txt did not come from the location = bypass"),
        ({"llms_type": "text/plain"}, "expected a utf-8 charset"),
    ],
)
def test_one_broken_answer_refuses_the_promotion(
    site: Site, tmp_path: Path, broken: dict[str, object], verdict: str
) -> None:
    for name, value in broken.items():
        setattr(site, name, value)
    code, output = _smoke(site, tmp_path)

    assert code == 1, output
    assert verdict in output, output


def test_the_step_runs_the_script_between_its_two_looks_at_the_tag() -> None:
    """The step keeps what needs gcloud: the candidate, the secret and the second look at the shared tag."""
    config = yaml.safe_load((REPO_ROOT / "app" / "cloudbuild.yaml").read_text(encoding="utf-8"))
    step = next(step for step in config["steps"] if step.get("id") == "smoke")
    script = step["args"][-1]
    call = 'ORIGIN_SECRET="$$ORIGIN_SECRET" bash app/deploy_smoke.sh "$$URL"'

    assert step["args"][0] == "-ceu"  # a failing script ends the step
    assert script.count(call) == 1
    assert script.index("candidate tag moved to $$REV ") < script.index(call) < script.index("REV_AFTER=")
    assert script.index("--secret=ORIGIN_SECRET") < script.index(call)
    assert "curl" not in script
    assert "$$" not in SMOKE.read_text(encoding="utf-8")  # a plain script: no Cloud Build escapes
