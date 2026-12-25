"""HTML proxy endpoint for interactive plots with size reporting."""

import json
import logging
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse


logger = logging.getLogger(__name__)

router = APIRouter(tags=["proxy"])

# Allowed origins for postMessage
ALLOWED_ORIGINS = ["https://anyplot.ai", "http://localhost:3000"]


def get_size_reporter_script(target_origin: str) -> str:
    """Generate size reporter script with specified target origin.

    Uses json.dumps() to safely encode the origin string for JavaScript context,
    preventing XSS even if the origin contained special characters.
    """
    # Safely encode for JavaScript string context (includes quotes)
    safe_origin = json.dumps(target_origin)
    return f"""
<script>
(function() {{
  var root = document.documentElement;
  var seen = {{}};
  var fits;

  // The frame size the page needs along one axis: up to the far edge of what is drawn, plus the body's margin
  function measure(size, start, end) {{
    var body = document.body;
    var css = body.style.cssText;
    var axis = size.charAt(0).toUpperCase() + size.slice(1);
    var frame = window['inner' + axis];
    var charts = Array.from(document.querySelectorAll('svg, canvas, iframe')).filter(function(el) {{
      return !el.ownerSVGElement;
    }});
    function rects(key) {{
      return charts.map(function(el) {{ return el.getBoundingClientRect()[key]; }});
    }}

    // A block is as wide as the frame, whatever it holds. So wrap the body tightly around its content, menus and
    // toolbars included, while measuring; the browser paints nothing in between.
    var sizes = rects(size).join();
    var reach = Math.max.apply(null, rects(end));
    body.style[size] = 'fit-content';
    body.style['min' + axis] = '0';
    // Charts that change with the body are laid out by the frame, so they are measured as they stand in it
    if (rects(size).join() !== sizes) body.style.cssText = css;
    var box = body.getBoundingClientRect();
    var style = getComputedStyle(body);
    var margin = parseFloat(style['margin-' + end]);
    var origin = root.getBoundingClientRect()[start];
    // The JavaScript pages clip what lies beyond the body, mostly empty parts of an SVG; elsewhere a chart may reach out
    var clips = style.overflow === 'hidden';
    // Without a doctype a body can't be wrapped around a chart that takes its height from it (older Plotly pages). It
    // stays as tall as the frame, so there the charts alone say what is needed.
    var stuck = document.compatMode === 'BackCompat' && charts.length > 0 && box[end] - origin + margin >= frame;
    var edge = clips ? box[end] : Math.max.apply(null, rects(end).concat(stuck ? [] : box[end]));
    var needed = edge - origin + margin;
    if (!clips && root['scroll' + axis] > root['client' + axis]) needed = Math.max(needed, root['scroll' + axis]);
    // A centred chart reaches further without the wrapping and could be cut off, so there it stays
    if (reach <= needed) body.style.cssText = css;

    // Keep the frame while nothing is drawn, and when the chart redraws itself for every new frame: it would never settle
    var drawn = edge > box[start];
    var last = seen[size];
    if (!drawn || needed > frame) fits = false;
    if (!drawn || (last && (needed - last.needed) * (frame - last.frame) > 0)) return frame;
    seen[size] = {{ needed: needed, frame: frame }};
    return Math.ceil(needed);
  }}

  // An SVG without a width of its own shrinks to nothing in some page templates (Pygal). When a page shows no chart at
  // all for that reason, give its SVG the size it was drawn for.
  function unfold() {{
    var charts = Array.from(document.querySelectorAll('svg, canvas, iframe'));
    if (charts.some(function(el) {{ return el.getBoundingClientRect().width > 0; }})) return;
    charts.forEach(function(el) {{
      var box = el.viewBox && el.viewBox.baseVal;
      if (!el.ownerSVGElement && box && box.width > 0) el.style.width = box.width + 'px';
    }});
  }}

  function reportSize() {{
    try {{
      unfold();
      fits = true;
      var width = measure('width', 'left', 'right');
      var height = measure('height', 'top', 'bottom');
      // Plotly's page is always 8px taller than its frame, and the scrollbars for that would cover the chart
      root.style.overflow = fits ? 'hidden' : '';

      // Send to parent with specific origin for security
      if (width > 0 && height > 0 && window.parent !== window) {{
        window.parent.postMessage({{
          type: 'anyplot-size',
          width: width,
          height: height
        }}, {safe_origin});
      }}
    }} catch (e) {{
      // Silently fail if postMessage is blocked
    }}
  }}

  // Report after load and after delays (for async rendering libraries)
  if (document.readyState === 'complete') {{
    setTimeout(reportSize, 100);
    setTimeout(reportSize, 500);
    setTimeout(reportSize, 1000);
  }} else {{
    window.addEventListener('load', function() {{
      setTimeout(reportSize, 100);
      setTimeout(reportSize, 500);
      setTimeout(reportSize, 1000);
    }});
  }}
}})();
</script>
"""


# Allowed GCS bucket for security
ALLOWED_HOST = "storage.googleapis.com"
ALLOWED_BUCKET = "anyplot-images"


def _trusted_gcs_content(content: str) -> str:
    """Mark content from our validated GCS bucket as trusted.

    This function serves as an explicit trust boundary for static analysis tools.
    Content passed here MUST come from our controlled GCS bucket (anyplot-images)
    after URL validation via build_safe_gcs_url().

    The content is interactive plot HTML (plotly, bokeh, altair, etc.) generated
    by our own workflows. It cannot be HTML-escaped as it must render correctly.

    Security guarantees:
    - URL is validated to only allow storage.googleapis.com/anyplot-images/*
    - Path traversal and special characters are rejected
    - Content is generated by our CI/CD pipelines, not user uploads
    """
    return content


def build_safe_gcs_url(url: str) -> str | None:
    """
    Validate URL and return a reconstructed safe GCS URL.

    This prevents SSRF by constructing the URL from hardcoded values
    instead of passing user input directly.

    Args:
        url: User-provided URL to validate

    Returns:
        Reconstructed safe URL or None if validation fails
    """
    try:
        parsed = urlparse(url)
        # Must be HTTPS
        if parsed.scheme != "https":
            return None
        # Must be exact host (no subdomains)
        if parsed.netloc != ALLOWED_HOST:
            return None
        # Path must start with bucket name
        path_parts = parsed.path.strip("/").split("/")
        if len(path_parts) < 2:
            return None
        if path_parts[0] != ALLOWED_BUCKET:
            return None
        # Check for path traversal attempts
        if ".." in parsed.path:
            return None
        # Validate path contains only safe characters (alphanumeric, hyphens, underscores, dots, slashes)
        safe_path = parsed.path.strip("/")
        if not all(c.isalnum() or c in "-_./+" for c in safe_path):
            return None
        # Reconstruct URL from hardcoded values to prevent SSRF
        # This breaks the taint flow by not using the original URL
        return f"https://{ALLOWED_HOST}/{safe_path}"
    except Exception as e:
        logger.warning("URL validation failed for %s: %s", url, e)
        return None


@router.get("/proxy/html", response_class=HTMLResponse)
async def proxy_html(url: str, origin: str | None = None):
    """
    Proxy an HTML file and inject size reporting script.

    This endpoint fetches HTML from GCS, injects a script that reports
    the content's actual dimensions via postMessage, and returns the
    modified HTML. This allows the frontend to dynamically scale the
    iframe based on actual content size.

    Args:
        url: The GCS URL to fetch (must be from allowed bucket)
        origin: Target origin for postMessage (must be in ALLOWED_ORIGINS)

    Returns:
        Modified HTML with size reporting script injected
    """
    # Security: Validate and reconstruct URL to prevent SSRF
    safe_url = build_safe_gcs_url(url)
    if safe_url is None:
        raise HTTPException(status_code=400, detail=f"Only URLs from {ALLOWED_HOST}/{ALLOWED_BUCKET} are allowed")

    # Validate origin parameter - default to production if not specified or invalid
    target_origin = "https://anyplot.ai"
    if origin and origin in ALLOWED_ORIGINS:
        target_origin = origin

    # Fetch the HTML with shorter timeout
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(safe_url)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail="Failed to fetch HTML") from e
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail="Failed to connect to storage") from e

    # Security: Content is fetched from our controlled GCS bucket (anyplot-images),
    # which only contains HTML generated by our own workflows. The URL validation
    # above ensures only our bucket is accessible. This is NOT arbitrary user HTML -
    # it's our own trusted interactive plot output (plotly, bokeh, altair, etc.).
    # We cannot escape this HTML as it must render as interactive plots.
    # CodeQL flags this as XSS but it's a false positive - the content source is
    # validated and trusted. See: build_safe_gcs_url() which restricts to our bucket.
    html_content: str = response.text  # Trusted content from validated GCS bucket

    # Generate script with correct target origin
    size_script = get_size_reporter_script(target_origin)

    # Inject the size reporter script before the page's own closing tag, which is the last one: the ECharts library
    # carries a "</body>" inside a string, and a script put there ends the library's script and breaks the page.
    # Without either tag the script goes to the end.
    for closing_tag in ("</body>", "</html>"):
        before, found, after = html_content.rpartition(closing_tag)
        if found:
            html_content = f"{before}{size_script}{closing_tag}{after}"
            break
    else:
        html_content += size_script

    # Security headers for defense-in-depth (content is from trusted GCS bucket)
    return HTMLResponse(
        # Suppress CodeQL false positive: content is from our controlled GCS bucket (anyplot-images),
        # validated via build_safe_gcs_url(). This is trusted interactive plot HTML, not user input.
        content=_trusted_gcs_content(html_content),  # codeql[py/reflective-xss]
        headers={"X-Content-Type-Options": "nosniff", "Referrer-Policy": "strict-origin-when-cross-origin"},
    )
