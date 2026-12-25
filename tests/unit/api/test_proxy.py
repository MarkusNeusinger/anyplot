"""
Tests for api/routers/proxy.py - HTML proxy endpoint.

Tests URL validation, security checks, and HTML injection.
"""

import json
import re
import shutil
import subprocess
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.routers.proxy import ALLOWED_BUCKET, ALLOWED_HOST, build_safe_gcs_url, get_size_reporter_script


SITE_SCRIPT = get_size_reporter_script("https://anyplot.ai")

# Just enough of a browser for the size reporter: one chart in a body with a margin of 8px, as Plotly writes it. The
# body is as large as the frame unless it is wrapped around the chart, and the frame takes every size it is told, as
# the plot page's frame does. `chart` gives the chart's size in a frame.
FAKE_PAGE = """
const reports = [], timers = [];
const setTimeout = (run) => timers.push(run);
const window = {
  innerWidth: 1600,
  innerHeight: 900,
  parent: {
    postMessage(message, origin) {
      reports.push([message.width, message.height, origin]);
      window.innerWidth = message.width;
      window.innerHeight = message.height;
    },
  },
};
const drawn = () => chart([window.innerWidth, window.innerHeight]);
const rect = (width, height) => ({ left: 8, top: 8, width, height, right: 8 + width, bottom: 8 + height });
const style = {
  get cssText() { return ''; },
  set cssText(css) { this.width = this.height = css; },
};
const body = {
  style,
  getBoundingClientRect: () => rect(
    style.width === 'fit-content' ? drawn()[0] : window.innerWidth - 16,
    style.height === 'fit-content' ? drawn()[1] : window.innerHeight - 16
  ),
};
const documentElement = { style: {}, getBoundingClientRect: () => ({ left: 0, top: 0 }) };
const svg = { getBoundingClientRect: () => rect(...drawn()) };
const document = { readyState: 'complete', documentElement, body, querySelectorAll: () => [svg] };
const getComputedStyle = () => ({ 'margin-right': '8px', 'margin-bottom': '8px' });
"""
RUN_REPORTS = "timers.forEach((run) => run()); console.log(JSON.stringify(reports));"


@pytest.fixture
def client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)


class TestBuildSafeGcsUrl:
    """Tests for build_safe_gcs_url() security function."""

    def test_valid_gcs_url(self):
        """Valid GCS URL should be reconstructed."""
        url = "https://storage.googleapis.com/anyplot-images/plots/scatter-basic/matplotlib/plot.html"
        result = build_safe_gcs_url(url)
        assert result == url

    def test_valid_gcs_url_with_subdirectories(self):
        """Valid GCS URL with multiple subdirectories."""
        url = "https://storage.googleapis.com/anyplot-images/staging/scatter-basic/matplotlib/plot.html"
        result = build_safe_gcs_url(url)
        assert result == url

    def test_http_url_rejected(self):
        """HTTP (non-HTTPS) URLs should be rejected."""
        url = "http://storage.googleapis.com/anyplot-images/plots/scatter-basic/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_wrong_host_rejected(self):
        """URLs with wrong host should be rejected."""
        url = "https://evil.com/anyplot-images/plots/scatter-basic/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_subdomain_rejected(self):
        """URLs with subdomain of allowed host should be rejected."""
        url = "https://evil.storage.googleapis.com/anyplot-images/plots/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_wrong_bucket_rejected(self):
        """URLs with wrong bucket should be rejected."""
        url = "https://storage.googleapis.com/other-bucket/plots/scatter-basic/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_path_traversal_rejected(self):
        """Path traversal attempts should be rejected."""
        url = "https://storage.googleapis.com/anyplot-images/../other-bucket/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_double_dot_in_path_rejected(self):
        """Double dots anywhere in path should be rejected."""
        url = "https://storage.googleapis.com/anyplot-images/plots/..hidden/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_short_path_rejected(self):
        """Paths without file should be rejected."""
        url = "https://storage.googleapis.com/anyplot-images"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_bucket_only_rejected(self):
        """Bucket without path should be rejected."""
        url = "https://storage.googleapis.com/anyplot-images/"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_invalid_characters_rejected(self):
        """Paths with invalid characters should be rejected."""
        # Semicolon is not allowed
        url = "https://storage.googleapis.com/anyplot-images/plots/test;rm+-rf/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_space_in_path_rejected(self):
        """Paths with spaces should be rejected."""
        url = "https://storage.googleapis.com/anyplot-images/plots/test plot/plot.html"
        result = build_safe_gcs_url(url)
        assert result is None

    def test_query_string_stripped(self):
        """Query strings should be stripped (not in reconstructed URL)."""
        url = "https://storage.googleapis.com/anyplot-images/plots/scatter/plot.html?token=abc"
        result = build_safe_gcs_url(url)
        # Query is stripped by urlparse when we only use path
        assert result == "https://storage.googleapis.com/anyplot-images/plots/scatter/plot.html"

    def test_valid_characters_allowed(self):
        """Alphanumeric, hyphens, underscores, dots, slashes, plus are allowed."""
        url = "https://storage.googleapis.com/anyplot-images/plots/scatter-basic_v2/plot+extra.html"
        result = build_safe_gcs_url(url)
        assert result == url

    def test_empty_url_rejected(self):
        """Empty URL should be rejected."""
        result = build_safe_gcs_url("")
        assert result is None

    def test_malformed_url_rejected(self):
        """Malformed URL should be rejected."""
        result = build_safe_gcs_url("not-a-url")
        assert result is None

    def test_fragment_stripped(self):
        """URL fragments should be stripped."""
        url = "https://storage.googleapis.com/anyplot-images/plots/scatter/plot.html#section"
        result = build_safe_gcs_url(url)
        assert result == "https://storage.googleapis.com/anyplot-images/plots/scatter/plot.html"


class TestProxyHtmlEndpoint:
    """Tests for /proxy/html endpoint."""

    def test_invalid_url_returns_400(self, client):
        """Invalid URL should return 400 error."""
        response = client.get("/proxy/html", params={"url": "http://evil.com/page.html"})
        assert response.status_code == 400
        assert ALLOWED_HOST in response.json()["message"]

    def test_wrong_bucket_returns_400(self, client):
        """Wrong bucket should return 400 error."""
        response = client.get("/proxy/html", params={"url": "https://storage.googleapis.com/other-bucket/plot.html"})
        assert response.status_code == 400

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_valid_url_injects_script_before_body(self, mock_client_class, client):
        """Valid URL should inject script before </body>."""
        mock_response = AsyncMock()
        mock_response.text = "<html><body><h1>Test</h1></body></html>"
        mock_response.raise_for_status = lambda: None  # Sync method, no-op

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 200
        assert "anyplot-size" in response.text
        assert SITE_SCRIPT.strip() in response.text
        assert response.text.index("<script>") < response.text.index("</body>")

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_security_headers_present(self, mock_client_class, client):
        """Response should include security headers."""
        mock_response = AsyncMock()
        mock_response.text = "<html><body><h1>Test</h1></body></html>"
        mock_response.raise_for_status = lambda: None

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 200
        assert response.headers.get("x-content-type-options") == "nosniff"
        assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_valid_url_injects_script_before_html_if_no_body(self, mock_client_class, client):
        """If no </body>, inject before </html>."""
        mock_response = AsyncMock()
        mock_response.text = "<html><h1>Test</h1></html>"
        mock_response.raise_for_status = lambda: None  # Sync method, no-op

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 200
        assert "anyplot-size" in response.text
        assert response.text.index("<script>") < response.text.index("</html>")

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_valid_url_appends_script_if_no_body_or_html(self, mock_client_class, client):
        """If no </body> or </html>, append to end."""
        mock_response = AsyncMock()
        mock_response.text = "<div>Just content</div>"
        mock_response.raise_for_status = lambda: None  # Sync method, no-op

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 200
        assert response.text.endswith("</script>\n")

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_script_goes_in_once_when_a_library_carries_a_closing_tag(self, mock_client_class, client):
        """A "</body>" in a library's string is not the page's own: the script goes in once, before the last one."""
        library = "<script>var page = '<body>' + image + '</body>'; draw();</script>"
        mock_response = AsyncMock()
        mock_response.text = f"<html><body>{library}</body></html>"
        mock_response.raise_for_status = lambda: None  # Sync method, no-op

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 200
        assert response.text == f"<html><body>{library}{SITE_SCRIPT}</body></html>"

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_http_error_from_upstream(self, mock_client_class, client):
        """HTTP error from upstream should return appropriate status."""
        # Create a proper mock response for HTTPStatusError
        mock_request = httpx.Request("GET", "https://storage.googleapis.com/test")
        mock_http_response = httpx.Response(404, request=mock_request)

        mock_response = AsyncMock()
        mock_response.status_code = 404

        def raise_status():
            raise httpx.HTTPStatusError("Not found", request=mock_request, response=mock_http_response)

        mock_response.raise_for_status = raise_status

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 404
        assert "Failed to fetch HTML" in response.json()["message"]

    @patch("api.routers.proxy.httpx.AsyncClient")
    def test_connection_error_returns_502(self, mock_client_class, client):
        """Connection error should return 502."""
        mock_request = httpx.Request("GET", "https://storage.googleapis.com/test")

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=httpx.RequestError("Connection failed", request=mock_request))
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_client

        response = client.get(
            "/proxy/html", params={"url": "https://storage.googleapis.com/anyplot-images/plots/test/plot.html"}
        )

        assert response.status_code == 502
        assert "Failed to connect to storage" in response.json()["message"]


class TestSizeReporterScript:
    """Tests for the script that get_size_reporter_script() builds."""

    def test_script_uses_specific_origin(self):
        """Script should use specific origin, not wildcard."""
        assert "'*'" not in SITE_SCRIPT
        assert '"*"' not in SITE_SCRIPT
        # Use regex to verify postMessage uses specific origin, not substring check
        # This avoids CodeQL's "incomplete URL substring sanitization" false positive
        # Pattern matches: }, "https://anyplot.ai") - json.dumps() produces double quotes
        pattern = r'\},\s*"https://anyplot\.ai"\)'
        assert re.search(pattern, SITE_SCRIPT), 'postMessage must use specific origin "https://anyplot.ai", not "*"'

    def test_script_sends_anyplot_size_message(self):
        """Script should send anyplot-size message type."""
        assert "anyplot-size" in SITE_SCRIPT

    def test_script_reports_width_and_height(self):
        """Script should report width and height."""
        assert "width:" in SITE_SCRIPT
        assert "height:" in SITE_SCRIPT

    @pytest.mark.parametrize(
        ("chart", "size"),
        [
            pytest.param("() => [700, 450]", [716, 466], id="smaller than the frame"),
            pytest.param("() => [2400, 2400]", [2416, 2416], id="square and larger than the frame"),
            pytest.param("(frame) => [frame[0] - 16, frame[1]]", [1600, 916], id="redraws itself for its frame"),
            pytest.param("() => [0, 0]", [1600, 900], id="nothing drawn yet"),
        ],
    )
    def test_all_reports_give_the_size_of_the_drawing(self, chart, size):
        """The three reports agree on the chart plus the body's margin, whatever the size of the frame."""
        node = shutil.which("node")
        if node is None:
            pytest.skip("Node.js is not available")
        script = SITE_SCRIPT.replace("<script>", "").replace("</script>", "")
        code = f"const chart = {chart};\n{FAKE_PAGE}\n{script}\n{RUN_REPORTS}"
        result = subprocess.run([node, "-e", code], capture_output=True, text=True, timeout=30, check=True)

        assert json.loads(result.stdout) == [[*size, "https://anyplot.ai"]] * 3


class TestConstants:
    """Tests for module constants."""

    def test_allowed_host(self):
        """ALLOWED_HOST should be GCS domain."""
        assert ALLOWED_HOST == "storage.googleapis.com"

    def test_allowed_bucket(self):
        """ALLOWED_BUCKET should be anyplot-images."""
        assert ALLOWED_BUCKET == "anyplot-images"
