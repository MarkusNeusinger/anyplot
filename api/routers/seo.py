"""SEO endpoints (sitemap, bot-optimized pages)."""

import html
import json
import re
from datetime import datetime
from urllib.parse import quote, urlparse

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from api.cache import cache_key, get_or_set_cache, get_page_cache, set_page_cache
from api.dependencies import optional_db
from api.routers.stats import _compute_stats, _refresh_stats
from api.schemas import SourceEntry, SpecSources, StatsResponse
from core import palette
from core.config import settings
from core.constants import (
    IMAGE_COPYRIGHT_NOTICE,
    IMAGE_CREATOR_NAME,
    IMAGE_CREATOR_URL,
    IMAGE_CREDIT_TEXT,
    IMAGE_LICENSE_PAGE_URL,
    IMAGE_LICENSE_URL,
    LANGUAGE_NAMES,
    LANGUAGES_METADATA,
    LIBRARIES_METADATA,
    LIBRARY_LANGUAGES,
    LIBRARY_NAMES,
)
from core.database import ImplRepository, SpecRepository
from core.database.connection import get_db_context
from core.utils import strip_noqa_comments


router = APIRouter(tags=["seo"])

# Canonical spec-id shape — lowercase alphanumerics with hyphen separators.
# Same pattern enforced in automation/scripts/sync_to_postgres.py. Used here to
# constrain user-controlled path segments before they land in Location headers.
_SPEC_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


# The date the bot-facing page template last changed materially. `lastmod`
# describes the PAGE, not the row behind it, and those drift apart: when every
# implementation page gained the real render, both themes, the interactive
# version and a rewritten meta description, no `updated` column moved. The
# sitemap consequently told Google nothing had changed, and Google — which had
# last fetched some of these pages three weeks earlier — had no reason to come
# back and see any of it.
#
# The current value is the day every hub and implementation page gained a
# title, H1 and lead paragraph naming its languages and sibling libraries, plus
# a page node with primaryImageOfPage. The library-first meta descriptions
# before it had shipped without a bump, and Google was still showing the older
# snippet.
#
# Bump this ONLY when the rendered page genuinely changes for every URL. It is
# a claim to search engines that ~5,200 pages changed at once; making it
# casually is how a site teaches Google to stop trusting its lastmod.
#
# Google hears of a bump through the sitemap's lastmod. The IndexNow engines
# (Bing, Yandex, Seznam, Naver, Yep) hear of it because
# .github/workflows/indexnow-submit.yml submits the full URL list for any push
# to main whose diff adds or removes this assignment line; other changes to
# this file submit nothing. Keep the assignment at the start of its line, as
# the workflow matches it there.
TEMPLATE_LAST_CHANGED = datetime(2026, 9, 26)


def _lastmod(dt: datetime | None) -> str:
    """Format the later of the record's own date and the template's, as <lastmod>.

    Always returns an element. A record without its own date still has a page,
    and that page was last modified at least when its template was — emitting
    nothing there was the same lost recrawl signal in a smaller form.
    """
    latest = max(dt, TEMPLATE_LAST_CHANGED) if dt else TEMPLATE_LAST_CHANGED
    return f"<lastmod>{latest.strftime('%Y-%m-%d')}</lastmod>"


def _build_sitemap_xml(specs: list) -> str:
    """Build sitemap XML string from specs.

    Emits two URL tiers per spec:
      - /{spec_id}                       Cross-language hub (canonical overview)
      - /{spec_id}/{language}/{library}  Implementation detail

    The /{spec_id}/{language} tier is intentionally omitted: language filtering
    is served as /{spec_id}?language={language} (filtered hub, same canonical),
    so listing it would create duplicate-content entries for Google.
    """
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        "  <url><loc>https://anyplot.ai/</loc></url>",
        "  <url><loc>https://anyplot.ai/plots</loc></url>",
        "  <url><loc>https://anyplot.ai/specs</loc></url>",
        "  <url><loc>https://anyplot.ai/libraries</loc></url>",
        "  <url><loc>https://anyplot.ai/map</loc></url>",
        "  <url><loc>https://anyplot.ai/palette</loc></url>",
        "  <url><loc>https://anyplot.ai/about</loc></url>",
        "  <url><loc>https://anyplot.ai/mcp</loc></url>",
        "  <url><loc>https://anyplot.ai/legal</loc></url>",
        "  <url><loc>https://anyplot.ai/stats</loc></url>",
    ]

    for spec in specs:
        if not spec.impls:
            continue
        spec_id = html.escape(spec.id)
        xml_lines.append(f"  <url><loc>https://anyplot.ai/{spec_id}</loc>{_lastmod(spec.updated)}</url>")
        for impl in spec.impls:
            if not impl.library:
                continue
            language_esc = html.escape(impl.library.language)
            library_id = html.escape(impl.library_id)
            xml_lines.append(
                f"  <url><loc>https://anyplot.ai/{spec_id}/{language_esc}/{library_id}</loc>"
                f"{_lastmod(impl.updated)}</url>"
            )

    xml_lines.append("</urlset>")
    return "\n".join(xml_lines)


_STATIC_SITEMAP = _build_sitemap_xml([])


async def _refresh_sitemap() -> str:
    """Standalone factory for background sitemap refresh (creates own DB session)."""
    async with get_db_context() as db:
        repo = SpecRepository(db)
        specs = await repo.get_all()
    return _build_sitemap_xml(specs)


# HTML template for search/social crawlers. Meta tags drive social previews;
# the {body} slot carries what search engines index (headings, code, links,
# JSON-LD) — an empty body reads as a thin page and wastes the crawl.
#
# The icon links are absolute and mirror app/index.html: a crawler never
# receives index.html, so without them Google's only candidate was the
# /favicon.ico fallback. The files live in app/public/ and are served by the
# app's nginx, whichever host (anyplot.ai, python.anyplot.ai) proxied the bot.
BOT_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <link rel="icon" href="https://anyplot.ai/favicon.ico" sizes="48x48" />
    <link rel="icon" type="image/svg+xml" href="https://anyplot.ai/favicon.svg" />
    <link rel="apple-touch-icon" href="https://anyplot.ai/apple-touch-icon.png" />
    <title>{title}</title>
    <meta name="description" content="{description}" />
    <meta name="robots" content="{robots_content}" />
    <meta property="og:title" content="{title}" />
    <meta property="og:description" content="{description}" />
    <meta property="og:image" content="{image}" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta property="og:image:alt" content="{title}" />
    <meta property="og:url" content="{og_url}" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="anyplot.ai" />
    <meta property="og:locale" content="en_US" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:site" content="@MarkusNeusinger" />
    <meta name="twitter:creator" content="@MarkusNeusinger" />
    <meta name="twitter:title" content="{title}" />
    <meta name="twitter:description" content="{description}" />
    <meta name="twitter:image" content="{image}" />
    <link rel="canonical" href="{url}" />{jsonld}
</head>
<body>
{body}
</body>
</html>"""

# Route through API for tracking (was: anyplot.ai/og-image.png)
DEFAULT_HOME_IMAGE = "https://api.anyplot.ai/og/home.png"
DEFAULT_PLOTS_IMAGE = "https://api.anyplot.ai/og/plots.png"
DEFAULT_DESCRIPTION = "library-agnostic, ai-powered plotting."

# Counts and lists for homepage copy, derived from the registry so the text
# can never drift from the actual catalog.
_LIBRARY_COUNT = len(LIBRARIES_METADATA)
_LANGUAGE_LIST = ", ".join(LANGUAGE_NAMES.values())
_LIBRARY_LIST = ", ".join(LIBRARY_NAMES.values())

# Homepage copy sized for SERP display: title ~50-60 chars, description
# ~150 chars. The previous 10-char title / 39-char description read as a
# thin page to search engines.
HOME_TITLE = f"anyplot.ai — AI-generated plot catalog for {_LIBRARY_COUNT} libraries"
HOME_DESCRIPTION = (
    "The open plot catalogue: every chart starts as a library-agnostic spec; "
    f"AI drafts implementations across {_LIBRARY_COUNT} libraries in {_LANGUAGE_LIST}."
)

# Site-level structured data served to crawlers on the homepage. Mirrors the
# three JSON-LD blocks in app/index.html (WebApplication, WebSite +
# SearchAction, Organization) — bots routed to /seo-proxy/ never execute the
# SPA, so schemas living only in index.html are invisible to Googlebot.
# SearchAction: /plots?spec= is the only term-carrying catalog param the SPA
# supports (exact-match spec filter, see parseUrlFilters in
# app/src/hooks/useUrlSync.ts); there is no free-text search URL, so the
# template mirrors index.html and inherits its exact-match limitation.
_HOME_JSONLD = {
    "@context": "https://schema.org",
    "@graph": [
        {
            "@type": "WebApplication",
            "name": "anyplot.ai",
            "url": "https://anyplot.ai",
            "description": HOME_DESCRIPTION,
            "applicationCategory": "DeveloperApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "author": {
                "@type": "Person",
                "name": "Markus Neusinger",
                "url": "https://www.linkedin.com/in/markus-neusinger/",
                "sameAs": ["https://neusinger.com"],
            },
            "keywords": [name.lower() for name in LANGUAGE_NAMES.values()]
            + [name.lower() for name in LIBRARY_NAMES.values()]
            + ["plotting", "data visualization", "charts", "code examples", "colourblind-safe", "imprint palette"],
            "isAccessibleForFree": True,
        },
        {
            "@type": "WebSite",
            "name": "anyplot.ai",
            "url": "https://anyplot.ai",
            "potentialAction": {
                "@type": "SearchAction",
                "target": {"@type": "EntryPoint", "urlTemplate": "https://anyplot.ai/plots?spec={search_term_string}"},
                "query-input": "required name=search_term_string",
            },
        },
        {
            "@type": "Organization",
            "name": "anyplot",
            "url": "https://anyplot.ai",
            "logo": "https://anyplot.ai/icon-512.png",
            "description": (
                f"Open plot catalogue with AI-generated implementations across {_LIBRARY_COUNT} "
                f"libraries in {_LANGUAGE_LIST}."
            ),
            "sameAs": ["https://github.com/MarkusNeusinger/anyplot", "https://www.linkedin.com/in/markus-neusinger/"],
        },
    ],
}

# Site-wide footer nav on every bot page: crawlers that land deep on an impl
# page can reach the hub surfaces without executing the SPA.
#
# The two machine files close the nav, as full URLs. Assistants' fetch tools
# often allow only URLs that already appeared verbatim in fetched content, so
# a guide that is linked from nothing an assistant lands on is findable only by
# guessing the llms.txt convention (docs/reference/seo.md "Discoverability").
_BOT_NAV_HTML = (
    "<nav>"
    '<a href="https://anyplot.ai/">anyplot.ai</a> · '
    '<a href="https://anyplot.ai/plots">plots</a> · '
    '<a href="https://anyplot.ai/specs">specs</a> · '
    '<a href="https://anyplot.ai/libraries">libraries</a> · '
    '<a href="https://anyplot.ai/map">map</a> · '
    '<a href="https://anyplot.ai/palette">palette</a> · '
    '<a href="https://anyplot.ai/mcp">mcp</a> · '
    '<a href="https://anyplot.ai/stats">stats</a> · '
    '<a href="https://anyplot.ai/about">about</a> · '
    '<a href="https://anyplot.ai/llms.txt">llms.txt</a> · '
    '<a href="https://anyplot.ai/llms-full.txt">llms-full.txt</a>'
    "</nav>"
)


# Google truncates the SERP snippet around 155 characters and rewrites what it
# cannot use. Spec descriptions in this catalogue run to a median of 395 (max
# 801), so the sentence that decides the click was never the one being written.
_META_DESCRIPTION_LIMIT = 155


def _meta_description(text: str | None) -> str:
    """Trim a description to what a search result will actually display.

    Only the meta/OG tag is trimmed; the visible body copy and the JSON-LD keep
    the full text, because those are content rather than snippet.

    Ends on the last full sentence that fits — but only where that lands past
    the halfway mark. A description opening with a short sentence ("A Smith
    chart.") would otherwise yield a snippet of a dozen characters, wasting the
    slot that decides the click; below that threshold a word-boundary trim of
    the full text carries more information. The word-boundary fallback also
    keeps the trim off mid-word, and running on raw text rather than an escaped
    string means it can never cut through an HTML entity.
    """
    text = " ".join((text or "").split())
    if len(text) <= _META_DESCRIPTION_LIMIT:
        return text

    window = text[: _META_DESCRIPTION_LIMIT + 1]
    for stop in (". ", "! ", "? "):
        end = window.rfind(stop)
        if end >= _META_DESCRIPTION_LIMIT // 2:
            return text[: end + 1]

    cut = window.rfind(" ")
    if cut <= 0:
        return text[:_META_DESCRIPTION_LIMIT].rstrip() + "\u2026"
    return text[:cut].rstrip(" ,;:\u2014-") + "\u2026"


def _jsonld_script(payload: dict) -> str:
    """Serialize a JSON-LD payload into a <script> element for the template head.

    `</` is emitted as `\\u003c/` so DB-sourced text (titles, descriptions)
    can never close the script element early; the escape is plain JSON and
    parses back to the identical string.
    """
    body = json.dumps(payload, ensure_ascii=False).replace("</", "\\u003c/")
    return f'\n    <script type="application/ld+json">{body}</script>'


def _render_bot_html(
    *,
    title: str,
    description: str,
    image: str,
    url: str,
    og_url: str | None = None,
    body: str = "",
    jsonld: dict | None = None,
    noindex: bool = False,
) -> str:
    """Render a bot-serving page.

    Contract per argument:
    - ``title``, ``description``, ``image``, ``url``: text/URL values that
      must arrive HTML-escaped (same contract the bare template had). ``url``
      is the canonical.
    - ``og_url``: the Open Graph URL, defaulting to ``url``. They are separate
      because they answer different questions: the canonical is what Google
      should consolidate on, while og:url is where a shared card sends its
      reader — so a filtered view canonicalises to the bare page but still
      shares as itself. Google ignores og:url for canonicalisation.
    - ``body``: a trusted, fully-built HTML fragment inserted verbatim (plus
      the site nav). Callers must escape any DB-sourced text BEFORE
      interpolating it into the fragment.
    - ``jsonld``: raw (unescaped) values; ``json.dumps`` handles quoting and
      ``_jsonld_script`` neutralizes ``</``.
    """
    # max-image-preview:large — without it Google Images/Discover cap the
    # preview at thumbnail size, which for an image catalogue is on-mission
    # traffic left on the table. Irrelevant on noindex pages.
    return BOT_HTML_TEMPLATE.format(
        title=title,
        description=description,
        image=image,
        url=url,
        og_url=og_url if og_url is not None else url,
        robots_content="noindex" if noindex else "max-image-preview:large",
        jsonld=_jsonld_script(jsonld) if jsonld else "",
        body=f"{body or f'<h1>{title}</h1><p>{description}</p>'}\n{_BOT_NAV_HTML}",
    )


def _impl_display_names(impl) -> tuple[str, str]:
    """(library display name, language display name) for an impl, falling back to raw ids."""
    language_id = impl.library.language if impl.library else ""
    return LIBRARY_NAMES.get(impl.library_id, impl.library_id), LANGUAGE_NAMES.get(language_id, language_id)


# Registry order (Python, R, Julia, JavaScript), not alphabetical: the language
# a searcher is most likely to have typed comes first in every title and list.
_LANGUAGE_ORDER = {lang["id"]: position for position, lang in enumerate(LANGUAGES_METADATA)}


def _sorted_impls(spec) -> list:
    """Impls with a loaded library relation, in registry language order, then by library id."""
    return sorted(
        (i for i in spec.impls if i.library),
        key=lambda i: (_LANGUAGE_ORDER.get(i.library.language, len(_LANGUAGE_ORDER)), i.library.language, i.library_id),
    )


def _join_en(items: list[str]) -> str:
    """Join as English prose: "A", "A and B", "A, B and C"."""
    return "".join(items) if len(items) < 2 else f"{', '.join(items[:-1])} and {items[-1]}"


def _libraries_phrase(count: int, other: bool = False) -> str:
    """Count phrase: "1 library", "14 libraries"; with ``other``, "14 other libraries"."""
    noun = "library" if count == 1 else "libraries"
    return f"{count} other {noun}" if other else f"{count} {noun}"


def _library_groups(impls: list, first_language: str | None = None) -> str:
    """Library display names grouped by language: "Python: Altair, Bokeh; R: ggplot2".

    ``impls`` must arrive in ``_sorted_impls`` order. ``first_language`` moves
    that group to the front, so an implementation page leads with its own
    language's alternatives. Returns raw text; callers escape it.
    """
    groups: dict[str, list[str]] = {}
    for impl in impls:
        lib_name, lang_name = _impl_display_names(impl)
        groups.setdefault(impl.library.language, []).append(lib_name)
    order = sorted(groups, key=lambda language: language != first_language)
    return "; ".join(f"{LANGUAGE_NAMES.get(language, language)}: {', '.join(groups[language])}" for language in order)


def _hub_heading(spec) -> str:
    """Title and H1 of a hub: the spec title plus the languages it is implemented in.

    "Manhattan Plot for GWAS in Python, R, Julia and JavaScript". The bare
    title never said Python, so for "manhattan plot python" Google ranked a
    single implementation page above the hub that lists all of them. Raw text;
    callers escape it.
    """
    languages = list(dict.fromkeys(i.library.language for i in _sorted_impls(spec)))
    if not languages:
        return str(spec.title)
    return f"{spec.title} in {_join_en([LANGUAGE_NAMES.get(language, language) for language in languages])}"


def _impl_heading(spec, lib_name: str, lang_name: str) -> str:
    """Title and H1 of an implementation page: "Manhattan Plot for GWAS in plotnine (Python)".

    The same phrase the hub's link list, the sibling links and the meta
    description already use, so title, anchors and snippet agree. Raw text.
    """
    return f"{spec.title} in {lib_name} ({lang_name})"


def _spec_index_entries(specs: list) -> list[tuple[str, str]]:
    """(spec_id, title) for every spec with at least one implementation, title-sorted.

    Same inclusion rule as the sitemap: specs without implementations have
    nothing to show and are left out.
    """
    return sorted(((s.id, s.title or s.id) for s in specs if s.impls), key=lambda e: (e[1].lower(), e[0]))


async def _refresh_spec_index() -> list[tuple[str, str]]:
    """Standalone factory for background spec-index refresh (creates own DB session)."""
    async with get_db_context() as db:
        repo = SpecRepository(db)
        specs = await repo.get_all()
    return _spec_index_entries(specs)


async def _get_spec_index(db: AsyncSession) -> list[tuple[str, str]]:
    """Cached (spec_id, title) index backing crawlable link lists and the homepage spec count."""

    async def _fetch() -> list[tuple[str, str]]:
        repo = SpecRepository(db)
        return _spec_index_entries(await repo.get_all())

    return await get_or_set_cache(
        cache_key("seo_spec_index"),
        _fetch,
        refresh_after=settings.cache_refresh_after,
        refresh_factory=_refresh_spec_index,
    )


def _spec_links_html(spec_index: list[tuple[str, str]]) -> str:
    """Crawlable link list to every spec hub.

    /plots and /specs are the catalog surfaces crawlers reach from the site
    nav; without server-rendered links every hub page is an orphan in the
    internal link graph (reachable only via sitemap.xml), which hurts
    discovery and PageRank flow.
    """
    if not spec_index:
        return ""
    items = "".join(
        f'<li><a href="https://anyplot.ai/{html.escape(spec_id, quote=True)}">{html.escape(title)}</a></li>'
        for spec_id, title in spec_index
    )
    return f"<h2>All plot specifications</h2><ul>{items}</ul>"


def _build_home_body(spec_count: int | None) -> str:
    """Real body copy for the bot homepage (was a one-line default body).

    All claims derive from the canonical registry (core/constants.py) or the
    live spec index — nothing hand-maintained that could drift.
    """
    count_phrase = f"{spec_count} plot specifications" if spec_count else "hundreds of plot specifications"
    return (
        "<h1>anyplot.ai — the open plot catalogue</h1>"
        f"<p>anyplot.ai is an open catalog of {count_phrase}. Every plot begins as a "
        "library-agnostic specification; AI drafts an implementation for each supported "
        "library, reviews it, and publishes the result with full source code.</p>"
        f"<p>The catalog covers {_LIBRARY_COUNT} libraries across {_LANGUAGE_LIST}: "
        f"{_LIBRARY_LIST}. Every implementation ships with light and dark theme previews, "
        "uses the colourblind-safe Imprint palette, and can be browsed, copied, and adapted freely.</p>"
        '<p>Browse the catalog on the <a href="https://anyplot.ai/plots">plots</a> page, jump to any '
        'chart type via the <a href="https://anyplot.ai/specs">spec index</a>, or connect an AI '
        'assistant through the <a href="https://anyplot.ai/mcp">Model Context Protocol (MCP) server</a>.</p>'
    )


def _source_item_html(entry: SourceEntry) -> str:
    """One source as a list item: its title linked to its address, a DOI as a link to its resolver, an ISBN as text.

    The DOI goes into the address as it stands: core/spec_sources.py admits only characters that need no escaping
    in a URL path, and the site's page builds the same link the same way.
    """
    parts = [f'<a href="{html.escape(entry.url, quote=True)}">{html.escape(entry.title)}</a>']
    if entry.doi:
        doi_url = html.escape(f"https://doi.org/{entry.doi}", quote=True)
        parts.append(f'<a href="{doi_url}">doi:{html.escape(entry.doi)}</a>')
    if entry.isbn:
        parts.append(f"ISBN {html.escape(entry.isbn)}")
    return f"<li>{' · '.join(parts)}</li>"


def _sources_html(sources: SpecSources | None) -> str:
    """The visible sources of a spec, the crawler copy of the site's "Sources" section; empty without entries.

    In the body as well as in the JSON-LD, because the HTML-to-Markdown converters assistants read pages through
    drop ``<script>``.
    """
    if sources is None or not sources.has_entries:
        return ""
    groups = "".join(
        f"<h3>{label}</h3><ul>{''.join(_source_item_html(entry) for entry in entries)}</ul>"
        for label, entries in (("Inspired by", sources.inspired_by), ("References", sources.references))
        if entries
    )
    return f"<h2>Sources</h2>{groups}"


def _source_node(entry: SourceEntry) -> dict:
    """A source as a schema.org CreativeWork; a DOI or an ISBN becomes an identifier."""
    node: dict = {"@type": "CreativeWork", "name": entry.title, "url": entry.url}
    identifiers = [
        {"@type": "PropertyValue", "propertyID": kind, "value": value}
        for kind, value in (("DOI", entry.doi), ("ISBN", entry.isbn))
        if value
    ]
    if identifiers:
        node["identifier"] = identifiers
    return node


def _sources_jsonld(sources: SpecSources | None) -> dict:
    """The JSON-LD properties of a page node for the spec's sources; empty without entries.

    `isBasedOn` for a work that gave the idea and `citation` for the literature the values follow. They go on the
    page's node, never on the SoftwareSourceCode node: that one is based on the spec alone, because the catalogue
    takes ideas from other works and never their code.
    """
    if sources is None:
        return {}
    properties: dict = {}
    if sources.inspired_by:
        properties["isBasedOn"] = [_source_node(entry) for entry in sources.inspired_by]
    if sources.references:
        properties["citation"] = [_source_node(entry) for entry in sources.references]
    return properties


def _build_spec_hub_html(spec, image: str) -> str:
    """Full bot page for the cross-language spec hub /{spec_id}.

    Body carries the preview image and one link per implementation page;
    JSON-LD carries BreadcrumbList + ItemList so the hub↔impl structure is
    machine-readable, and a CollectionPage node that names the page's
    preferred image.
    """
    spec_id_esc = html.escape(spec.id)
    title_esc = html.escape(spec.title)
    heading = _hub_heading(spec)
    heading_esc = html.escape(heading)
    desc_esc = html.escape(spec.description or DEFAULT_DESCRIPTION)
    # The meta description stays the plain spec description: Google asks for
    # broad descriptions on aggregation pages and rarely shows keyword lists,
    # and the title and lead paragraph already name the languages and libraries.
    meta_desc_esc = html.escape(_meta_description(spec.description or DEFAULT_DESCRIPTION))
    image_esc = html.escape(image, quote=True)
    hub_url = f"https://anyplot.ai/{spec.id}"
    sorted_impls = _sorted_impls(spec)

    impl_links = []
    impl_list_items = []
    for position, impl in enumerate(sorted_impls, start=1):
        lib_name, lang_name = _impl_display_names(impl)
        impl_url = f"{hub_url}/{impl.library.language}/{impl.library_id}"
        impl_links.append(
            f'<li><a href="{html.escape(impl_url, quote=True)}">'
            f"{title_esc} in {html.escape(lib_name)} ({html.escape(lang_name)})</a></li>"
        )
        item = {"@type": "ListItem", "position": position, "name": f"{spec.title} — {lib_name}", "url": impl_url}
        # Per-item render URL: one hub fetch enumerates every plot image
        # instead of costing a follow-up request per implementation.
        if impl.preview_url_light:
            item["image"] = impl.preview_url_light
        impl_list_items.append(item)

    # The body shows the best actual render, not the 1200x630 og collage card:
    # the hub is the sitemap'd, most-shared URL, and it used to be the one
    # page type where a machine could enumerate 15 implementation links yet
    # not reach a single plot image. The collage
    # card stays the og:image — link previews are what it was made for.
    best_impl = max(
        (i for i in spec.impls if i.preview_url_light), key=lambda i: (i.quality_score or 0, i.library_id), default=None
    )
    if best_impl:
        best_lib_name, _ = _impl_display_names(best_impl)
        plot_img = (
            _render_picture(best_impl, title_esc)
            + f"<p>Preview render from the {html.escape(best_lib_name)} implementation.</p>"
        )
    else:
        plot_img = f'<img src="{image_esc}" alt="{title_esc}" width="1200" height="630" />'

    # Plain-text library names right under the H1, where a snippet is drawn
    # from; the link list further down keeps the one link per implementation.
    lead = (
        f"<p>Source code in {_libraries_phrase(len(sorted_impls))} — {html.escape(_library_groups(sorted_impls))}.</p>"
        if sorted_impls
        else ""
    )
    sources = SpecSources.from_stored(spec.sources)
    body = (
        f"<h1>{heading_esc}</h1>{lead}<p>{desc_esc}</p>{plot_img}"
        + (f"<h2>Implementations</h2><ul>{''.join(impl_links)}</ul>" if impl_links else "")
        + _sources_html(sources)
    )
    page_node = {
        "@type": "CollectionPage",
        "@id": hub_url,
        "url": hub_url,
        "name": heading,
        "mainEntity": {"@id": f"{hub_url}#implementations"},
        "breadcrumb": {"@id": f"{hub_url}#breadcrumb"},
        **_sources_jsonld(sources),
    }
    # The search-thumbnail preference Google documents. og:image is the branded
    # card, whose plot is a small inset among text; this is the clean render
    # the body shows, at the exact URL of its <img src>.
    if best_impl:
        page_node["primaryImageOfPage"] = _thumb_1200(best_impl.preview_url_light)
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "@id": f"{hub_url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "anyplot.ai", "item": "https://anyplot.ai/"},
                    {"@type": "ListItem", "position": 2, "name": spec.title, "item": hub_url},
                ],
            },
            {
                "@type": "ItemList",
                "@id": f"{hub_url}#implementations",
                "name": spec.title,
                "itemListElement": impl_list_items,
            },
            page_node,
        ],
    }
    return _render_bot_html(
        title=f"{heading_esc} | anyplot.ai",
        description=meta_desc_esc,
        image=image_esc,
        url=f"https://anyplot.ai/{spec_id_esc}",
        body=body,
        jsonld=jsonld,
    )


def _sized_srcset(full_url: str) -> str:
    """Offer the pipeline's width derivatives for a full-size render URL.

    `plot-light.png` is written alongside `plot-light_400.png`, `_800` and
    `_1200`, and the suffix is the actual pixel width. The original is left out:
    its width differs per plot, so it has no honest `w` descriptor.
    """
    stem = full_url[:-4] if full_url.endswith(".png") else full_url
    return ", ".join(f"{stem}_{w}.png {w}w" for w in (400, 800, 1200))


def _thumb_1200(full_url: str) -> str:
    """The 1200px derivative for a full-size render URL (the original's width
    varies per plot, so 1200 is the largest honest fixed size)."""
    return full_url[:-4] + "_1200.png" if full_url.endswith(".png") else full_url


def _render_picture(impl, alt: str) -> str:
    """The actual plot render, both themes, at a size a consumer can choose.

    ``alt`` must arrive HTML-escaped — the same contract ``_render_bot_html``
    carries, and for the same reason: escaping here instead would double-escape
    the callers that already do it, turning a quoted spec title into a visible
    ``&amp;quot;``. ``html.escape`` defaults to ``quote=True``, so a caller that
    follows the contract is attribute-safe.
    """
    light_default = html.escape(_thumb_1200(impl.preview_url_light), quote=True)
    source = ""
    if impl.preview_url_dark:
        dark_set = html.escape(_sized_srcset(impl.preview_url_dark), quote=True)
        source = f'<source srcset="{dark_set}" media="(prefers-color-scheme: dark)" />'
    # src is the 1200px variant so a naive consumer does not pull a 4766px file;
    # the full original is reachable through the link the body adds beside this.
    return (
        f"<picture>{source}"
        f'<img src="{light_default}" srcset="{html.escape(_sized_srcset(impl.preview_url_light), quote=True)}"'
        f' alt="{alt}" />'
        f"</picture>"
        f"{_render_asset_list(impl)}"
    )


def _render_asset_list(impl) -> str:
    """Name every asset this implementation has, and say which is which.

    The <picture> above already offers both themes, but only through a media
    query — an agent parsing the page cannot tell from that which file is the
    dark one, or that an interactive version exists at all. Two thirds of the
    catalogue has one (plotly, altair, bokeh, pygal, lets-plot and every
    JavaScript library), it is publicly fetchable, and until now nothing in the
    machine-facing page mentioned it.
    """
    items = []
    for url, label in (
        (impl.preview_url_light, "Full-resolution render, light theme"),
        (impl.preview_url_dark, "Full-resolution render, dark theme"),
        (impl.preview_html_light, "Interactive version, light theme"),
        (impl.preview_html_dark, "Interactive version, dark theme"),
    ):
        if url:
            items.append(f'<li><a href="{html.escape(url, quote=True)}">{label}</a></li>')
    return f"<h2>Renders</h2><ul>{''.join(items)}</ul>" if items else ""


def _build_source_code_node(spec, impl, lib_name: str, lang_name: str, page_url: str, hub_url: str, image: str) -> dict:
    """SoftwareSourceCode JSON-LD for an implementation page.

    Mirrors the SPA's node in app/src/pages/SpecPage.tsx (license, author,
    codeRepository, isBasedOn) — crawlers never execute the SPA, so a field
    living only there is invisible to every bot. `license` in particular is
    the one field an assistant checks before copying the code.

    `image` is the actual render as an ImageObject, not the 1200x630 og card
    the meta tags carry: in that card the plot is a thumbnail inside branding
    chrome, and structured-data consumers were being handed the chrome while
    the body served the real plot. The card
    remains the og:image — link previews are the surface it was made for.

    `mainEntityOfPage` marks this node as what the page is about, which is
    one of the two ways Google documents for naming a page's preferred image;
    the page's WebPage node carries the other, `primaryImageOfPage`.
    """
    node = {
        "@type": "SoftwareSourceCode",
        "@id": f"{page_url}#code",
        "mainEntityOfPage": page_url,
        "name": f"{spec.title} — {lib_name}",
        "description": spec.description or DEFAULT_DESCRIPTION,
        "programmingLanguage": lang_name,
        "runtimePlatform": lib_name,
        "codeSampleType": "full solution",
        "codeRepository": "https://github.com/MarkusNeusinger/anyplot",
        "license": "https://opensource.org/licenses/MIT",
        "author": {"@type": "Organization", "name": "anyplot", "url": "https://anyplot.ai"},
        "isBasedOn": hub_url,
        "url": page_url,
        "image": image,
    }
    if impl.preview_url_light:
        node["image"] = {
            "@type": "ImageObject",
            "contentUrl": impl.preview_url_light,
            "thumbnailUrl": _thumb_1200(impl.preview_url_light),
            "encodingFormat": "image/png",
            "caption": f"{spec.title} rendered with {lib_name}",
            "license": IMAGE_LICENSE_URL,
            # Google's image-metadata rich result recommends these four beside
            # `license`; Search Console flags each absence per page. /legal is
            # the page that states the MIT terms the renders are offered under.
            # The same values are embedded as XMP in the files (core/images.py).
            "acquireLicensePage": IMAGE_LICENSE_PAGE_URL,
            "creator": {"@type": "Organization", "name": IMAGE_CREATOR_NAME, "url": IMAGE_CREATOR_URL},
            "creditText": IMAGE_CREDIT_TEXT,
            "copyrightNotice": IMAGE_COPYRIGHT_NOTICE,
        }
    if impl.updated:
        node["dateModified"] = impl.updated.date().isoformat()
    keywords = _spec_keywords(spec)
    if keywords:
        node["keywords"] = keywords
    return node


# Canonical walk order for the tag bag — dict insertion order varies by
# source/roundtrip, and keywords built from it would make the JSON-LD
# non-deterministic across renders (noisy for caches and diff-consumers).
_TAG_CATEGORY_ORDER = ("plot_type", "data_type", "domain", "features")


def _spec_keywords(spec) -> list[str]:
    """Flatten the spec's tag bag into a deduplicated, deterministically ordered keyword list."""
    tags = spec.tags or {}
    ordered_keys = [k for k in _TAG_CATEGORY_ORDER if k in tags]
    ordered_keys += sorted(k for k in tags if k not in _TAG_CATEGORY_ORDER)
    keywords: list[str] = []
    seen: set[str] = set()
    for key in ordered_keys:
        values = tags[key]
        for value in [values] if isinstance(values, str) else values if isinstance(values, list) else []:
            keyword = str(value)
            if keyword not in seen:
                seen.add(keyword)
                keywords.append(keyword)
    return keywords


def _build_impl_retrieval(spec, impl, page_url: str, hub_url: str) -> str:
    """The machine-readable retrieval record of an implementation page.

    Two properties matter, both learned from assistants that fetched a sister
    project's pages:

    - Every URL is COMPLETE and callable. Assistants' fetch tools often allow
      only URLs that already appeared verbatim in fetched content, so the
      `{spec_id}/{library}` template llms.txt offers is not enough on the page
      an assistant actually lands on — this one spells its own code URL out.
    - It is a VISIBLE ``<pre><code class="language-json">`` block, beside the
      JSON-LD in the head, because the HTML-to-Markdown converters assistants
      read pages through drop ``<script>`` and keep ``<pre>``.

    Same field set as the "Renders" list above it, plus the JSON surfaces —
    the list says which file is which in words, this block says it in a shape
    a program can read without parsing prose.
    """
    code_url = f"https://api.anyplot.ai/specs/{spec.id}/{impl.library_id}/code"
    record: dict[str, object] = {
        "spec_id": spec.id,
        "language": impl.library.language,
        "library": impl.library_id,
        "page": page_url,
        "hub": hub_url,
        "code_json": code_url,
        "spec_json": f"https://api.anyplot.ai/specs/{spec.id}",
    }
    for key, url in (
        ("render_light_png", impl.preview_url_light),
        ("render_dark_png", impl.preview_url_dark),
        ("interactive_light_html", impl.preview_html_light),
        ("interactive_dark_html", impl.preview_html_dark),
    ):
        if url:
            record[key] = url
    if impl.quality_score is not None:
        record["quality_score"] = impl.quality_score
    record["license"] = "MIT"
    record["guide"] = "https://anyplot.ai/llms.txt"
    code_url_esc = html.escape(code_url, quote=True)
    return (
        "<h2>Retrieve this implementation</h2>"
        f'<p>Runnable source as JSON, for any HTTP client: <a href="{code_url_esc}">{code_url_esc}</a>. '
        'Any spec id and library id listed in <a href="https://anyplot.ai/llms-full.txt">llms-full.txt</a> '
        "fit the same URL shape; every URL below is complete and callable.</p>"
        f'<pre><code class="language-json">{html.escape(json.dumps(record, indent=2, ensure_ascii=False))}</code></pre>'
    )


def _build_impl_html(spec, impl, code: str | None, image: str) -> str:
    """Full bot page for an implementation detail /{spec_id}/{language}/{library}.

    Body carries the preview image, the implementation source in a <pre>
    block, and hub + sibling links; JSON-LD carries BreadcrumbList +
    SoftwareSourceCode + a WebPage node that names the preferred image.
    """
    language_id = impl.library.language
    lib_name, lang_name = _impl_display_names(impl)
    title_esc = html.escape(spec.title)
    lib_name_esc = html.escape(lib_name)
    heading = _impl_heading(spec, lib_name, lang_name)
    heading_esc = html.escape(heading)
    desc_esc = html.escape(spec.description or DEFAULT_DESCRIPTION)
    image_esc = html.escape(image, quote=True)
    hub_url = f"https://anyplot.ai/{spec.id}"
    page_url = f"{hub_url}/{language_id}/{impl.library_id}"
    sorted_impls = _sorted_impls(spec)
    siblings = [s for s in sorted_impls if not (s.library_id == impl.library_id and s.library.language == language_id)]
    sources = SpecSources.from_stored(spec.sources)

    # The meta/OG description names the library first. Reusing the spec
    # description verbatim gave every implementation page of a spec (up to 15)
    # and its hub the same snippet — Bing Webmaster Tools flagged the catalogue
    # for "too many pages with identical meta descriptions", and a
    # searcher who typed "matplotlib funnel chart" saw nothing about matplotlib
    # in the result. The visible body and the JSON-LD keep the plain text.
    #
    # It also says the plot exists in other libraries: a searcher who found the
    # plotnine page for "manhattan plot python" could not tell from the result
    # that seven other Python libraries had it too.
    # A count, not the names, so the spec's own description still fits.
    also = f", also in {_libraries_phrase(len(siblings), other=True)}" if siblings else ""
    meta_desc_esc = html.escape(_meta_description(f"{heading}{also}: {spec.description or DEFAULT_DESCRIPTION}"))

    # Named in plain text under the H1, the page's own language first; the
    # "Other implementations" list at the bottom keeps one link per sibling.
    # The hub link's anchor text is the hub's own title, so every
    # implementation page tells Google which page covers all the languages.
    lead = ""
    if siblings:
        lead = (
            f"<p>The same plot in {_libraries_phrase(len(siblings), other=True)} — "
            f"{html.escape(_library_groups(siblings, first_language=language_id))}. "
            f"Compare all {len(sorted_impls)} side by side: "
            f'<a href="{html.escape(hub_url, quote=True)}">{html.escape(_hub_heading(spec))}</a>.</p>'
        )

    sibling_links = []
    for sibling in siblings:
        sib_lib_name, sib_lang_name = _impl_display_names(sibling)
        sibling_url = f"{hub_url}/{sibling.library.language}/{sibling.library_id}"
        sibling_links.append(
            f'<li><a href="{html.escape(sibling_url, quote=True)}">'
            f"{title_esc} in {html.escape(sib_lib_name)} ({html.escape(sib_lang_name)})</a></li>"
        )

    # og:image stays the 1200x630 social card — it is what a shared link needs.
    # The body carries the actual render, because in that card the plot is a
    # small thumbnail inside branding chrome: fine for a link preview, useless
    # to an assistant asked to show the plot. Attribution is not lost, the plot
    # title itself reads "{spec} · {language} · {library} · anyplot.ai".
    #
    # The pipeline already writes _400/_800/_1200 derivatives beside every
    # render, and their suffix is the true pixel width (verified across square
    # and wide plots in four languages). The full-size original is NOT in the
    # srcset: its width varies per plot — 2400, 3200, 4766 — so no honest `w`
    # descriptor exists for it. It is linked separately instead.
    if impl.preview_url_light:
        plot_img = _render_picture(impl, f"{title_esc} rendered with {lib_name_esc}")
    else:
        plot_img = f'<img src="{image_esc}" alt="{title_esc} rendered with {lib_name_esc}" width="1200" height="630" />'

    body = (
        f"<h1>{heading_esc}</h1>"
        f"{lead}"
        f"<p>{desc_esc}</p>"
        f"{plot_img}"
        + (
            f"<h2>{html.escape(lang_name)} source ({lib_name_esc})</h2><pre><code>{html.escape(code)}</code></pre>"
            if code
            else ""
        )
        + _build_impl_retrieval(spec, impl, page_url, hub_url)
        + f'<p>Part of <a href="{html.escape(hub_url, quote=True)}">{title_esc}</a> on anyplot.ai.</p>'
        + _sources_html(sources)
        + (f"<h2>Other implementations</h2><ul>{''.join(sibling_links)}</ul>" if sibling_links else "")
    )
    page_node = {
        "@type": "WebPage",
        "@id": page_url,
        "url": page_url,
        "name": heading,
        "mainEntity": {"@id": f"{page_url}#code"},
        "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
        **_sources_jsonld(sources),
    }
    # The search-thumbnail preference, at the exact URL of the body's <img src>
    # — see the hub builder. Without a render the card is the only image, and
    # it stays reachable through the og tags and the SoftwareSourceCode node.
    if impl.preview_url_light:
        page_node["primaryImageOfPage"] = _thumb_1200(impl.preview_url_light)
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "@id": f"{page_url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "anyplot.ai", "item": "https://anyplot.ai/"},
                    {"@type": "ListItem", "position": 2, "name": spec.title, "item": hub_url},
                    {"@type": "ListItem", "position": 3, "name": lib_name, "item": page_url},
                ],
            },
            _build_source_code_node(spec, impl, lib_name, lang_name, page_url, hub_url, image),
            page_node,
        ],
    }
    return _render_bot_html(
        title=f"{heading_esc} | anyplot.ai",
        description=meta_desc_esc,
        image=image_esc,
        url=html.escape(page_url, quote=True),
        body=body,
        jsonld=jsonld,
    )


@router.get("/robots.txt")
async def get_robots():
    """Serve robots.txt for the API backend.

    The read API is deliberately open. The previous blanket `Disallow: /`
    (with only `/og/` excepted) told every robots-compliant agent that the
    REST endpoints, `/openapi.json` and the MCP transport were off-limits —
    on the very host `app/public/robots.txt` and llms.txt advertise as the
    machine interface to the catalogue. The API
    is public, read-only and cached; there is nothing to protect by
    forbidding it, and compliant AI assistants were the only clients the
    Disallow actually stopped.

    Only surfaces that are useless or hazardous to crawl stay disallowed:
    `/debug` (internal diagnostics) and `/proxy` (a parameterised fetch
    proxy — crawling it just re-downloads GCS objects through the API).

    `Disallow` lines are placed before the `Allow: /` catch-all: first-match
    parsers stop at the first matching rule, so the specific exclusions must
    precede the blanket allow — the same ordering rule `app/public/robots.txt`
    documents. Specificity-compliant crawlers reach the same answer either way.

    The comment head names the machine guide and the OpenAPI spec: this host
    is the one llms.txt advertises, so an agent that reaches it first — via
    the README, a search result, a citation — must be able to get to the
    guide without guessing the convention. The Content-Signal line is the
    site's: one open policy,
    stated on every host it covers (contentsignals.org vocabulary only).
    """
    return Response(content=_API_ROBOTS_TXT, media_type="text/plain")


_API_ROBOTS_TXT = (
    "# api.anyplot.ai — the open read API of anyplot.ai (JSON, no auth).\n"
    "# Machine guide with every retrieval recipe and full example URLs:\n"
    "# https://anyplot.ai/llms.txt — catalogue index: https://anyplot.ai/llms-full.txt\n"
    "# OpenAPI: https://api.anyplot.ai/openapi.json — MCP: https://api.anyplot.ai/mcp/\n"
    "User-agent: *\n"
    "Content-Signal: search=yes,ai-input=yes,ai-train=yes\n"
    "Disallow: /debug\n"
    "Disallow: /proxy\n"
    "Allow: /\n"
)


@router.get("/llms.txt", include_in_schema=False)
async def get_llms_txt() -> RedirectResponse:
    """Redirect to the site's machine guide.

    The guide lives on the site host (app/public/llms.txt, one source of
    truth), but agents that land on this host — the README, both robots.txt
    files and llms-full.txt name it — guess /llms.txt here too. A redirect
    beats the 404 this used to answer, and beats a served copy that
    would drift.
    """
    return RedirectResponse("https://anyplot.ai/llms.txt", status_code=302)


@router.get("/sitemap.xml")
async def get_sitemap(db: AsyncSession | None = Depends(optional_db)):
    """
    Generate dynamic XML sitemap for SEO.

    Includes root, plots/specs pages, and all specs with implementations.
    """
    if db is None:
        return Response(content=_STATIC_SITEMAP, media_type="application/xml")

    async def _fetch() -> str:
        repo = SpecRepository(db)
        specs = await repo.get_all()
        return _build_sitemap_xml(specs)

    xml = await get_or_set_cache(
        cache_key("sitemap_xml"), _fetch, refresh_after=settings.cache_refresh_after, refresh_factory=_refresh_sitemap
    )
    return Response(content=xml, media_type="application/xml")


def _build_llms_full(specs: list) -> str:
    """Whole-catalogue index for AI agents: one line per spec, one fetch.

    llms.txt names the surfaces; this is the llmstxt.org companion file that
    makes the catalogue enumerable without walking the 400 KB sitemap or
    fetching every hub page. The header documents the retrieval recipes that
    work for EVERY client — the prerendered pages are user-agent-gated, these
    URLs are not.
    """
    lines = [
        "# anyplot — full catalogue index",
        "#",
        "# One line per plot specification:",
        "# spec_id | title | hub page | implementations as {language}/{library}",
        "# (plug an implementation's {language}/{library} straight into the render URL below)",
        "#",
        "# Retrieval recipes (any HTTP client, no crawler user agent needed):",
        "#   source code:  https://api.anyplot.ai/specs/{spec_id}/{library}/code",
        "#   spec detail:  https://api.anyplot.ai/specs/{spec_id}",
        "#   render (PNG): https://storage.googleapis.com/anyplot-images/plots/{spec_id}/{language}/{library}/plot-light.png",
        "#                 dark theme: plot-dark.png; responsive widths: plot-light_400.png / _800 / _1200; WebP: plot-light.webp",
        "#   OpenAPI: https://api.anyplot.ai/openapi.json - MCP endpoint: https://api.anyplot.ai/mcp/",
        "",
    ]
    # {language}/{library} rather than the bare library id: the render URL
    # template needs both segments, and without the language every consumer
    # had to make a second /specs/{id} call just to build an image URL
    # (verified live).
    for spec in sorted((s for s in specs if s.impls), key=lambda s: s.id):
        libraries = ",".join(sorted(f"{i.language_id}/{i.library_id}" for i in spec.impls))
        title = " ".join((spec.title or spec.id).split())
        lines.append(f"{spec.id} | {title} | https://anyplot.ai/{spec.id} | {libraries}")
    return "\n".join(lines) + "\n"


async def _refresh_llms_full() -> str:
    """Standalone factory for background llms-full refresh (creates own DB session)."""
    async with get_db_context() as db:
        repo = SpecRepository(db)
        specs = await repo.get_all()
    return _build_llms_full(specs)


@router.get("/llms-full.txt")
async def get_llms_full(db: AsyncSession | None = Depends(optional_db)):
    """Serve the full catalogue index (llmstxt.org llms-full.txt convention).

    nginx serves anyplot.ai/llms-full.txt from this endpoint the same way it
    proxies the prerendered pages, so the file is reachable on the site's own
    origin for every client.
    """
    if db is None:
        return Response(content=_build_llms_full([]), media_type="text/plain; charset=utf-8")

    async def _fetch() -> str:
        repo = SpecRepository(db)
        specs = await repo.get_all()
        return _build_llms_full(specs)

    text = await get_or_set_cache(
        cache_key("llms_full_txt"),
        _fetch,
        refresh_after=settings.cache_refresh_after,
        refresh_factory=_refresh_llms_full,
    )
    return Response(content=text, media_type="text/plain; charset=utf-8")


# =============================================================================
# Bot SEO Proxy Endpoints
# These endpoints serve HTML with correct meta tags for social media bots.
# nginx proxies bot requests here based on User-Agent detection.
# =============================================================================


@router.get("/seo-proxy/")
async def seo_home(request: Request, db: AsyncSession | None = Depends(optional_db)):
    """Bot-optimized home page: og:tags, site-level JSON-LD, and real body copy.

    Passes query params (e.g., ?lib=plotly&dom=statistics) to og:image URL for tracking.
    """
    # Pass filter params to og:image URL for tracking shared filtered URLs
    # Use html.escape to prevent XSS via query params
    query_string = html.escape(str(request.query_params), quote=True) if request.query_params else ""
    image_url = f"{DEFAULT_HOME_IMAGE}?{query_string}" if query_string else DEFAULT_HOME_IMAGE
    # The canonical never carries the filter params. It used to, which made every
    # filter combination self-canonicalising: /?spec=point-basic was indexed as a
    # page in its own right, competing with the home page it is a view of.
    #
    # og:url is a different question and keeps them. Facebook and LinkedIn use it
    # as the destination of a shared card, so dropping the params there would
    # land every shared filter link on the bare home page — defeating the same
    # "tracking shared filtered URLs" this handler parameterises og:image for.
    # Google does not use og:url for canonicalisation, so the two can differ.
    page_url = "https://anyplot.ai/"
    og_page_url = f"https://anyplot.ai/?{query_string}" if query_string else page_url

    spec_count = len(await _get_spec_index(db)) if db is not None else None
    return HTMLResponse(
        _render_bot_html(
            title=html.escape(HOME_TITLE),
            description=html.escape(HOME_DESCRIPTION),
            image=image_url,
            url=page_url,
            og_url=og_page_url,
            body=_build_home_body(spec_count),
            jsonld=_HOME_JSONLD,
        )
    )


@router.get("/seo-proxy/plots")
async def seo_plots(db: AsyncSession | None = Depends(optional_db)):
    """Bot-optimized plots page: og:tags plus a crawlable link to every spec hub."""
    description = (
        f"Browse and filter visualization examples across {_LIBRARY_COUNT} libraries "
        f"in {_LANGUAGE_LIST}: {_LIBRARY_LIST}."
    )
    body = ""
    if db is not None:
        body = f"<h1>plots</h1><p>{description}</p>{_spec_links_html(await _get_spec_index(db))}"
    return HTMLResponse(
        _render_bot_html(
            title="plots | anyplot.ai",
            description=description,
            image=DEFAULT_PLOTS_IMAGE,
            url="https://anyplot.ai/plots",
            body=body,
        )
    )


@router.get("/seo-proxy/specs")
async def seo_specs(db: AsyncSession | None = Depends(optional_db)):
    """Bot-optimized specs page: og:tags plus a crawlable link to every spec hub."""
    description = (
        "Browse all plot specifications alphabetically — every chart type in the anyplot.ai "
        f"catalog, implemented across {_LIBRARY_COUNT} libraries in {_LANGUAGE_LIST}."
    )
    body = ""
    if db is not None:
        body = f"<h1>specs</h1><p>{description}</p>{_spec_links_html(await _get_spec_index(db))}"
    return HTMLResponse(
        _render_bot_html(
            title="specs | anyplot.ai",
            description=description,
            image=DEFAULT_PLOTS_IMAGE,
            url="https://anyplot.ai/specs",
            body=body,
        )
    )


def _build_libraries_body() -> str:
    """Real bot body for /libraries, derived from the canonical registry.

    The page was a 29-word stub even though its entire content already sits in
    core/constants.py — a crawler following
    llms.txt's "the fifteen supported plotting libraries" link found no such
    list. Registry-derived, so it can never drift from the actual catalog. It
    names no version: versions live in the database (core/library_versions.py
    reads them from the pin files at sync time), and a number frozen into this
    import-time body showed crawlers matplotlib 3.9.0 long after 3.11 shipped.
    """
    sections = [
        f"<h1>{_LIBRARY_COUNT} plotting libraries across {len(LANGUAGES_METADATA)} languages</h1>",
        "<p>Every plot specification on anyplot.ai is implemented once per library below. "
        'Browse renders per library in the <a href="https://anyplot.ai/plots">gallery</a>.</p>',
    ]
    for lang in LANGUAGES_METADATA:
        libs = [lib for lib in LIBRARIES_METADATA if lib["language_id"] == lang["id"]]
        if not libs:
            continue
        items = "".join(
            f'<li><a href="{html.escape(str(lib["documentation_url"]), quote=True)}">'
            f"{html.escape(str(lib['name']))}</a> — "
            f"{html.escape(str(lib['description']))}</li>"
            for lib in libs
        )
        sections.append(f"<h2>{html.escape(str(lang['name']))}</h2><ul>{items}</ul>")
    return "".join(sections)


_LIBRARIES_BOT_BODY = _build_libraries_body()


@router.get("/seo-proxy/libraries")
async def seo_libraries():
    """Bot-optimized libraries page: the full registry, not just og:tags."""
    return HTMLResponse(
        _render_bot_html(
            title="libraries | anyplot.ai",
            description="All supported plotting libraries across languages.",
            image=DEFAULT_PLOTS_IMAGE,
            url="https://anyplot.ai/libraries",
            body=_LIBRARIES_BOT_BODY,
        )
    )


# Mirrors the load-bearing facts of app/src/pages/LegalPage.tsx — keep the two
# in sync when operator, analytics, or hosting details change.
_LEGAL_BOT_BODY = (
    "<h1>Legal notice</h1>"
    "<p>Operator: Markus Neusinger "
    '(<a href="https://github.com/MarkusNeusinger">GitHub</a>, '
    '<a href="https://x.com/MarkusNeusinger">X</a>). Full legal notice with '
    'contact details on the <a href="https://anyplot.ai/legal">interactive page</a>.</p>'
    "<h2>Privacy</h2>"
    "<ul>"
    "<li>Who is responsible: Markus Neusinger (see above).</li>"
    "<li>Analytics: Plausible Analytics (EU), through this domain, counts page views, searches, "
    "clicks, copies and downloads, only in aggregate, on a "
    '<a href="https://plausible.io/anyplot.ai">public dashboard</a>; no cookies, no cross-site id, '
    "no IP address stored. Search texts sent up to and including November 2026 are still stored "
    "by Plausible, no longer shown.</li>"
    "<li>Hosting: Google Cloud Run, SQL, Storage, Logging and BigQuery in the Netherlands (europe-west4).</li>"
    "<li>Server logs: IP address, URL and user-agent of each request, for security and debugging; "
    "kept 30 days in Google Cloud Logging in the Netherlands (europe-west4).</li>"
    "<li>Machine readers and shared links: each request by a crawler, an AI assistant or an MCP "
    "client is one line, kept up to 180 days in Google Cloud Logging and BigQuery. Shared links: "
    "counts of the link previews that messengers and social networks fetch, kept without a time limit "
    "in Google Cloud SQL. Both in the Netherlands (europe-west4). Neither holds an IP address or a "
    "user-agent.</li>"
    "<li>Searches without a hit: when a gallery search finds nothing, two seconds after you stop typing "
    "or when you leave the field, its text (lowercase, first 40 "
    "characters) is counted per day, so the operator sees what the catalogue lacks. An e-mail address "
    "or a link with http:// is not kept; anything else you type may be, so please type no personal "
    "data. A row holds no IP address and no time of day; only timestamps could match one to the 30-day "
    "server logs, so it is pseudonymous. Only the operator reads the list, and he deletes an entry on "
    "request. Kept 180 days in Google Cloud SQL in the Netherlands (europe-west4).</li>"
    "<li>Cloudflare (global, EU data centers for EU visitors): as the CDN, it uses your IP address to "
    "rate-limit, filter bots and absorb DDoS attacks. Its Turnstile runs when you send feedback, rate "
    "a plot or open the data assistant, and checks that a browser, not a script, is asking. For that "
    "it reads your IP address, user-agent and TLS fingerprint and keeps an item in your browser's "
    "storage, with no cookie; anyplot learns only whether the check passed. Cloudflare also uses "
    "these signals on its own behalf, to improve the check.</li>"
    "<li>Feedback: your message and reaction, the optional contact field, the page, window size, "
    "user-agent and a random id that ties your own submissions together; kept until you ask to delete "
    "it, in Google Cloud SQL in the Netherlands (europe-west4). The operator reads the entries, and "
    "when he works on one, its message, page and reaction can go to an AI coding assistant (such as "
    "Claude Code by Anthropic), which processes it under its provider's own terms, outside the EU "
    "hosting named above, with training on what he sends switched off. The salted IP hash against "
    "spam is cleared by the next feedback after ten "
    "minutes, and its salt dies with the server instance.</li>"
    "<li>No cookies for visitors (the operator: the Cloudflare Access login cookie) unless Cloudflare's "
    "bot check stops you first, no accounts, and no name or email unless you type one. The browser's "
    "storage keeps UI settings, your plot votes, a release number, the random ids named here and "
    "Cloudflare Turnstile's own item. If Cloudflare asks you to pass a bot check before a page opens, it "
    "sets its own strictly necessary security cookies, such as cf_clearance, which remembers that you "
    "passed. Suggesting a "
    "plot type on GitHub may credit your public username in its spec. Ask and the operator removes "
    "it; the public history keeps it.</li>"
    "<li>No AI training on what you send.</li>"
    "<li>Why this is allowed: a legitimate interest in protecting the site, counting its readers, "
    "seeing what its catalogue lacks, and the assistant's telemetry and limits; your request: making "
    "the plot you ask the data assistant for; and your consent to a feedback case: you give it when "
    "you send it and can withdraw it at any time by asking.</li>"
    "<li>Google Cloud and Cloudflare apply their data processing terms, with safeguards for "
    "transfers outside Switzerland and the EU.</li>"
    "<li>Rights: you can ask what is stored about you and have it corrected, erased or restricted, "
    "object to the processing for a reason specific to your situation, and complain to a data "
    "protection authority. A few lines to "
    '<a href="mailto:admin@anyplot.ai">admin@anyplot.ai</a> are enough, also to have a feedback case '
    "deleted early. Tell the operator what you sent and roughly when, or the contact you typed, so the "
    "entry can be found. Log lines cannot be deleted one by one: they expire after 30 days (server "
    "logs) or 180 days (machine reads, assistant telemetry). The database's automatic backups keep a "
    "deleted entry for about 30 days.</li>"
    "</ul>"
    '<h2 id="assistant">Data assistant (experimental)</h2>'
    "<ul>"
    "<li>Only if you use it. It adapts a catalogue plot to your data. Status, limits and your code: see "
    '<a href="https://anyplot.ai/agent">the data assistant\'s page</a>.</li>'
    "<li>Input goes to Claude by Anthropic via Google Cloud Vertex AI in the EU, under Google "
    "Cloud's data processing terms; it is not used for training. Don't paste personal data you are "
    "not allowed to share.</li>"
    "<li>Sessions (data, chat, plots): server memory only, cleared after an hour idle. The render "
    "service keeps its last 16 results in memory.</li>"
    "<li>Logs and telemetry hold no content: never your text, data, column or file names. Telemetry "
    "holds event types, formats, sizes, plot type, library, language code (rare ones as "
    '"other"), attempts, defect ids, statuses, latencies and token counts. For 30 days, the time or '
    "the token counts of a telemetry line could match it to the request that wrote it. "
    "Telemetry: up to 180 "
    "days in Google Cloud Logging and BigQuery in the Netherlands (europe-west4).</li>"
    "<li>Ids: a random tab id stands in for you. The per-tab limits and a pause after misuse go by that "
    "id, the per-network limits by your IP address. Both ids are salted with a value that "
    "lives only as long as the server instance, in memory, never written down. Nothing durable: only "
    "timestamps could match them to the 30-day server logs, so they are pseudonymous. Admins: a "
    "keyed hash (HMAC).</li>"
    "<li>Stored only with feedback: the conversation, a profile of your data with its first 5 rows, "
    "the plot's code and images, and the whole data file only if you tick "
    '"# include data.csv" (it starts unticked, which leaves out that file only). The files go to a '
    "private bucket in Google Cloud Storage in the Netherlands (europe-west4) for 180 days. The "
    "triage row stays until you ask to delete it, in Google Cloud SQL in the Netherlands "
    "(europe-west4): your reaction, message, hashes of your tab id and of the session id, and the "
    "run's details. The operator reads the cases to fix what went wrong, also with AI coding "
    "assistants (such as Claude Code by Anthropic) and in test runs on other AI models: your reaction "
    "and message, the conversation, the data sample or file, the plot and its code, the run's details "
    "and the two hashes. Those tools process a case under their providers' own terms, outside the EU "
    "route named above, with training on what he sends switched off.</li>"
    "</ul>"
)


@router.get("/seo-proxy/legal")
async def seo_legal():
    """Bot-optimized legal page: operator and privacy facts."""
    return HTMLResponse(
        _render_bot_html(
            title="Legal | anyplot.ai",
            description="Legal notice and privacy policy for anyplot.ai",
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/legal",
            body=_LEGAL_BOT_BODY,
        )
    )


# The /mcp page's entire audience is AI agents, yet its bot rendering carried
# only a title and one-line description — no endpoint URL, no tool list, no
# setup snippet; everything useful sat behind JS in app/src/pages/McpPage.tsx.
# Keep this body in sync with the MCP tools in api/mcp/server.py and the human
# page in McpPage.tsx.
_MCP_BOT_BODY = (
    "<h1>anyplot MCP server</h1>"
    "<p>Query the plot catalogue from an AI assistant via the Model Context "
    "Protocol. Transport: Streamable HTTP at "
    '<a href="https://api.anyplot.ai/mcp/">https://api.anyplot.ai/mcp/</a> '
    "(POST JSON-RPC; the endpoint requires an MCP client and answers plain GET "
    "with an error by design). No authentication, read-only.</p>"
    "<h2>Setup</h2>"
    "<pre><code>claude mcp add --transport http anyplot https://api.anyplot.ai/mcp/</code></pre>"
    "<h2>Tools</h2>"
    "<ul>"
    "<li><code>list_specs(limit, offset)</code> — all plot specifications with tags and library counts</li>"
    "<li><code>search_specs_by_tags(plot_type, data_type, domain, features, library, ...)</code>"
    " — filter the catalogue by spec- and implementation-level tags</li>"
    "<li><code>get_spec_detail(spec_id, libraries?)</code> — one spec with its implementations"
    " (full source code; filter by library ids to keep the payload small)</li>"
    "<li><code>get_implementation(spec_id, library)</code> — one implementation: runnable code,"
    " light/dark render URLs, quality score, review data</li>"
    "<li><code>list_libraries()</code> — the supported plotting libraries</li>"
    "<li><code>get_tag_values(category)</code> — the vocabulary of any tag category</li>"
    "</ul>"
    "<p>Prefer plain HTTP? The same catalogue is served by the "
    '<a href="https://api.anyplot.ai/openapi.json">JSON API</a> and indexed in '
    '<a href="https://anyplot.ai/llms-full.txt">llms-full.txt</a>; retrieval '
    'recipes live in <a href="https://anyplot.ai/llms.txt">llms.txt</a>.</p>'
)


@router.get("/seo-proxy/mcp")
async def seo_mcp():
    """Bot-optimized MCP page: endpoint, setup snippet and tool list, not just og:tags."""
    return HTMLResponse(
        _render_bot_html(
            title="MCP Server | anyplot.ai",
            description="Connect your AI assistant to anyplot via the Model Context Protocol (MCP).",
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/mcp",
            body=_MCP_BOT_BODY,
        )
    )


# Mirrors app/src/pages/AboutPage.tsx — who built the site, how, the pipeline
# story, the stack (the page's table, one sentence per row) and the origin;
# counts derive from the registry so they cannot drift. The page's palette
# section has no copy here. The review's "more than thirty" is a floor on the
# changes to prompts/quality-criteria.md after its first commit (35 when the
# sentence was written); CI clones shallow, so no test counts them.
_ABOUT_BOT_BODY = (
    "<h1>About anyplot</h1>"
    f"<p>anyplot.ai is a catalogue of plotting examples across {_LIBRARY_COUNT} libraries "
    f"in {_LANGUAGE_LIST}. Plot ideas come in as GitHub issues; AI drafts the specification, "
    "generates code for every library, and reviews each implementation. I approve new specs "
    "and tune the rules when something repeatedly fails.</p>"
    "<h2>Who built it</h2>"
    "<p>Markus Neusinger "
    '(<a href="https://www.linkedin.com/in/markus-neusinger/">LinkedIn</a>, '
    '<a href="https://github.com/MarkusNeusinger">GitHub</a>, '
    '<a href="https://neusinger.com">neusinger.com</a>). I\'m a chart nerd. Physicist by training, '
    "senior data analyst by trade. Since 2013 I have built data pipelines, models and the tools "
    "around them, lately with AI agents doing the legwork. I know the stack from building it by "
    "hand: from 2022 to 2024 I built and ran a platform for blockchain market data, largely without "
    "AI. On anyplot the agents write the code; I decide, test and send back. I have built it alone "
    "and in my own time since November 2025, in Visp, a small town in the Swiss Alps. I wanted one "
    "place to find the right plot for my data.</p>"
    "<h2>How it is built</h2>"
    "<p>AI models write anyplot's code: the site, the API, and the agents behind Use with my data. I "
    "decide what gets built, cut the work into tasks and give each one to Claude Code, Claude in "
    "GitHub Actions, Gemini or Copilot, depending on what it needs and what it costs. I test what "
    "comes back and send it back until it's right. Outside the plot pipeline the agents merge "
    "nothing without my OK, and what I correct becomes a rule they follow. More on GitHub: "
    '<a href="https://github.com/MarkusNeusinger/anyplot/blob/main/README.md#how-i-build-anyplot">'
    "How I build anyplot</a> and "
    '<a href="https://github.com/MarkusNeusinger/anyplot/blob/main/README.md#engineering-highlights">'
    "Engineering highlights</a> in the README, and the whole story in "
    '<a href="https://github.com/MarkusNeusinger/anyplot/blob/main/docs/concepts/ai-workflow.md">'
    "How anyplot is built with AI agents</a>.</p>"
    "<h2>Pipeline</h2>"
    "<p>The pipeline runs on its own schedule, by rules I set. Every night a job regenerates the "
    "oldest implementations, and a new version replaces the live one only with no regression, a "
    "score at most a point lower and a fix the review can verify; a code conversion for the chat "
    "passes on an unchanged picture instead. When a better example pattern emerges, I update the "
    "spec and regenerate its libraries. I don't fix a plot by editing its code: a patch fixes one "
    "plot, a fix to the spec or a rule reaches every plot it governs when that plot is next "
    "regenerated.</p>"
    "<p>idea → a GitHub issue; spec → AI drafts, I approve; code → AI writes (per library); "
    "review → AI scores (24 criteria); fix → AI repairs (up to 4 times); rules → I set and "
    "change them.</p>"
    "<h2>Review</h2>"
    "<p>Every implementation is scored before it ships. Automated checks come first: the code "
    "runs, the canvas has its size. Then an AI reviewer scores the render "
    "on a 100-point rubric of 24 criteria (visual quality, design, spec compliance, data quality, "
    "code quality, and library mastery), with the stored score kept out of its working tree and its "
    "prompt. A first review needs 90; below that, AI repairs the defects the review named and the "
    "plot is reviewed again, up to four times, and the bar drops 10 points per repair, "
    "to 50 at the last review. What counts as a good plot is my call; AI helped turn it into 24 "
    "criteria and their points. The rubric isn't fixed: it has changed more than thirty times since November 2025, for "
    "example after a review passed a plot whose title was cut off. The "
    '<a href="https://anyplot.ai/stats">stats page</a> shows the score distribution per library.</p>'
    "<h2>Use with my data</h2>"
    "<p>Experimental, open to everyone since November 2026. "
    '<a href="https://anyplot.ai/plots">Pick any plot</a>, choose .use_my_data() on its page, and '
    "paste your data. An agent adapts that plot's code to your columns, renders it in a sandbox with no "
    "network access, reviews the render against the catalogue's rubric, repairs it once if "
    "needed, and hands back the image and the code. Your chat and data live only in server "
    "memory and are deleted after an hour idle, unless you send feedback.</p>"
    "<p>One agent talks to you, an adapter writes the code changes, and a reviewer scores the "
    "render; the loop that calls them is plain code. A validator reads the code before anything "
    "runs, and code decides from the reviewer's points whether a repair is due: one repair and two "
    "reviews at most. What the review still finds comes back as notes with the plot. My rules: open "
    "to everyone, no login, hosted in the EU, and I keep what you paste or write only if you send "
    "feedback. By those rules I decided which model answers, where the code it writes runs, and "
    "what the usage logs may hold; "
    '<a href="https://github.com/MarkusNeusinger/anyplot/blob/main/docs/concepts/agent-network.md">'
    "the design document on GitHub</a> records these decisions with their dates.</p>"
    "<h2>MCP server</h2>"
    "<p>The same catalogue, served to AI coding assistants over the Model Context Protocol. Six "
    "tools search specs by tag, return a spec with its implementations, and fetch one library's "
    "code, so your assistant starts from code that already rendered and passed review. Setup is "
    'on the <a href="https://anyplot.ai/mcp">MCP page</a>; the '
    '<a href="https://anyplot.ai/stats">stats page</a> shows, per day, how many assistants and '
    "crawlers read the catalogue and how many came on behalf of a person.</p>"
    '<h2 id="transparency">Transparency</h2>'
    "<p>The site runs on React 19, Vite, MUI 9 with MUI X and TypeScript. The API runs on Python 3.14, "
    "FastAPI, SQLAlchemy and PostgreSQL 18. The catalogue pipeline runs on GitHub Actions with Claude "
    "Code. The data assistant runs on Google ADK and Claude Haiku 5.5 via Vertex AI (EU), and renders "
    "plots in Cloud Run sandboxes (gVisor). On Google Cloud: Cloud Run, Cloud SQL, Cloud Storage, Cloud "
    "Logging, BigQuery, Cloud Build and Artifact Registry in the Netherlands (europe-west4), plus Secret "
    "Manager and Cloud Monitoring. At the edge and for analytics: Cloudflare, and Plausible with no "
    "cookies and a public dashboard. For reviews: Gemini via Vertex AI for second opinions and GitHub "
    "Copilot for pull requests. Checks: tests and lint on every pull request that changes Python or "
    "frontend code outside the plot catalogue, an 80 % patch-coverage target, CodeQL, every migration "
    "run on a throwaway PostgreSQL, and by rule a check of the live site after a merge. Editor and "
    "typography: JetBrains PyCharm, MonoLisa by Marcus Sterz, and "
    "JetBrains Mono 2.304 (SIL Open Font License 1.1) for the attribution strip under plots created "
    "from your own data.</p>"
    "<p>The whole stack — specs, pipeline, API and frontend — is open source under the MIT License at "
    '<a href="https://github.com/MarkusNeusinger/anyplot">github.com/MarkusNeusinger/anyplot</a>. '
    "Running costs about $75 a month (as of November 2026).</p>"
    "<h2>Origin</h2>"
    "<p>It started in November 2025 as pyplots.ai, a catalogue of Python plotting examples. It grew "
    "out of everyday work: showing colleagues a chart instead of explaining it at length. They, and "
    "later people who found it online, wanted two things from it: ideas for which plot fits their "
    "data, and to get to know libraries they hadn't used yet, since each has its own strengths. "
    "After a few months on pyplots.ai, I decided to go bigger. In April 2026 it became anyplot.ai. "
    "Today it covers fifteen libraries in four languages, and one colourblind-safe palette travels "
    "across all of them.</p>"
    "<h2>Open</h2>"
    '<p>Machine access is documented in <a href="https://anyplot.ai/llms.txt">llms.txt</a>; '
    "propose a new plot type via a "
    '<a href="https://github.com/MarkusNeusinger/anyplot/issues/new?labels=spec-request">spec request</a>.</p>'
)


@router.get("/seo-proxy/about")
async def seo_about():
    """Bot-optimized about page: the pipeline story, not just og:tags."""
    return HTMLResponse(
        _render_bot_html(
            title="About | anyplot.ai",
            description=(
                "About anyplot.ai: built by Markus Neusinger with AI agents he directs. How the "
                "catalogue is written and reviewed, the stack, and what it costs to run."
            ),
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/about",
            body=_ABOUT_BOT_BODY,
        )
    )


# The crawler copy of `/agent` without a plot, the explainer
# (app/src/sections/agent-chat/AgentIntro.tsx). llms.txt links the address,
# and it is where the assistant's terms of use live; without a
# route of its own a recognised crawler or AI assistant that followed the link
# fell into the spec route below as an unknown spec and read a 404. nginx
# passes the query on, so a chat's address (`/agent?spec=…`) gets this copy
# too: the chat itself is a tool that only runs in a browser.
#
# The strings are the page's own. tests/unit/test_agent_intro_crawler_copy.py
# reads AgentIntro.tsx and fails when the title, the description, the intro's
# sentences around it, the example pairs, the line on how the chat is built or
# the terms (their heading, order and sentences) here differ from it.
AGENT_INTRO_TITLE = "use with my data | anyplot.ai"
AGENT_INTRO_DESCRIPTION = (
    "pick any plot, choose .use_my_data() on its page, and paste your data. an agent adapts that plot's code "
    "to your columns, renders it in a sandbox with no network access, reviews the render against the "
    "catalogue's rubric, repairs it once if needed, and hands back the image and the code."
)
# The explainer's paragraph is the description between the opening sentence and
# the two after it, the model's and the closing one.
AGENT_INTRO_OPENING = "experimental, open to everyone since November 2026."
# The provider and the location as the legal page states them; they hold where the
# agents service is deployed (agents/cloudbuild.yaml) and configured (agents/anyplot/settings.py).
AGENT_INTRO_MODEL = "the model is Claude by Anthropic, served through Google Cloud Vertex AI in the EU."
AGENT_INTRO_CLOSING = (
    "your chat and data live only in server memory and are deleted after an hour idle, unless you send feedback."
)
AGENT_INTRO_EXAMPLES = (("scatter-basic", "matplotlib"), ("bar-basic", "ggplot2"), ("line-basic", "d3"))
# The line between the way on and the terms; its last words link the README's section on the chat.
AGENT_INTRO_HOW = (
    "how it works: one agent talks to you, and the loop around it is plain code. the design and the code are on GitHub."
)
AGENT_DESIGN_URL = "https://github.com/MarkusNeusinger/anyplot#use-with-my-data-agent-chat"
AGENT_TERMS_HEADING = "ground rules"
# The terms' labels in the page's order; every line but `privacy`, a link, is a sentence of AGENT_TERMS.
AGENT_TERM_LABELS = ("your code", "privacy", "limits", "status")
AGENT_TERMS = (
    ("your code", "yours to use, as is. Highcharts needs a licence from Highsoft for commercial use."),
    (
        "limits",
        "use it only with data you may share, never for unlawful content or automated requests. "
        "daily limits apply per tab and per network; a misuse can pause you for the day.",
    ),
    (
        "status",
        "experimental, without warranty: results can be wrong and nobody checks them by hand. "
        "the operator may pause it at any time.",
    ),
)
AGENT_PRIVACY_LINK = "what is stored, where and for how long"


def _build_agent_body() -> str:
    """The explainer as the page shows it: the paragraph, the examples, the way on, the line on how
    the chat is built, the terms."""
    paragraph = html.escape(AGENT_INTRO_DESCRIPTION, quote=False)
    paragraph = paragraph.replace("pick any plot", '<a href="https://anyplot.ai/plots">pick any plot</a>', 1)
    paragraph = paragraph.replace(".use_my_data()", "<code>.use_my_data()</code>", 1)
    how = html.escape(AGENT_INTRO_HOW, quote=False).replace(
        "on GitHub", f'<a href="{AGENT_DESIGN_URL}">on GitHub</a>', 1
    )
    examples = "".join(
        f'<li><a href="https://anyplot.ai/agent?spec={spec}&amp;library={library}'
        f'&amp;language={LIBRARY_LANGUAGES[library]}">{spec} in {library}</a> · {LIBRARY_LANGUAGES[library]}</li>'
        for spec, library in AGENT_INTRO_EXAMPLES
    )
    lines = {term: html.escape(text, quote=False) for term, text in AGENT_TERMS}
    lines["privacy"] = f'<a href="https://anyplot.ai/legal#assistant">{AGENT_PRIVACY_LINK}</a>'
    terms = "".join(f"<dt>{html.escape(term, quote=False)}</dt><dd>{lines[term]}</dd>" for term in AGENT_TERM_LABELS)
    return (
        "<h1>use with my data</h1>"
        f"<p>{html.escape(AGENT_INTRO_OPENING, quote=False)} {paragraph} "
        f"{html.escape(AGENT_INTRO_MODEL, quote=False)} {html.escape(AGENT_INTRO_CLOSING, quote=False)}</p>"
        f"<h2>or start with</h2><ul>{examples}</ul>"
        '<p><a href="https://anyplot.ai/plots">Browse plots</a></p>'
        f"<p>{how}</p>"
        f"<h2>{html.escape(AGENT_TERMS_HEADING, quote=False)}</h2><dl>{terms}</dl>"
    )


_AGENT_BOT_BODY = _build_agent_body()


@router.get("/seo-proxy/agent")
async def seo_agent():
    """Bot-optimized `/agent` explainer: what the chat does, three example pairs, the terms of use.

    noindex, as the page is (`AgentChatPage`): the chat is a tool on one
    catalogue pair, never a page to index. Declared before `/seo-proxy/{spec_id}`,
    which would otherwise take `agent` for an unknown spec.
    """
    return HTMLResponse(
        _render_bot_html(
            title=html.escape(AGENT_INTRO_TITLE),
            description=html.escape(AGENT_INTRO_DESCRIPTION),
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/agent",
            body=_AGENT_BOT_BODY,
            noindex=True,
        )
    )


# Hex values come straight from core/palette.py — the single source of truth —
# so the bot page can never disagree with what the plots actually use.
_PALETTE_SLOT_NAMES = ("green", "lavender", "blue", "ochre", "red", "cyan", "rose", "lime")
_PALETTE_BOT_BODY = (
    "<h1>imprint — the anyplot palette</h1>"
    "<p>A colourblind-safe categorical palette of 8 hues plus 3 semantic anchors, tuned for "
    "warm-paper rendering and validated against deuteranopia, protanopia and tritanopia. "
    "Every plot in the catalogue uses it.</p>"
    "<h2>Categorical hues (slot order)</h2>"
    "<ol>"
    + "".join(
        f"<li>{name} <code>{hex_value}</code></li>"
        for name, hex_value in zip(_PALETTE_SLOT_NAMES, palette.IMPRINT, strict=True)
    )
    + "</ol>"
    "<h2>Semantic anchors (outside the categorical pool)</h2>"
    "<ul>"
    f"<li>amber <code>{palette.AMBER}</code> — warning / caution</li>"
    f"<li>neutral — theme-adaptive ink: <code>{palette.neutral_for('light')}</code> light / "
    f"<code>{palette.neutral_for('dark')}</code> dark</li>"
    f"<li>muted — theme-adaptive soft ink: <code>{palette.muted_for('light')}</code> light / "
    f"<code>{palette.muted_for('dark')}</code> dark</li>"
    "</ul>"
    "<p>Copy-paste snippets for Python, R, Julia and JavaScript are on the "
    '<a href="https://anyplot.ai/palette">interactive page</a>.</p>'
)


@router.get("/seo-proxy/palette")
async def seo_palette():
    """Bot-optimized palette page: the actual hex values, not just og:tags."""
    return HTMLResponse(
        _render_bot_html(
            title="imprint palette | anyplot.ai",
            description="Imprint — a colourblind-safe categorical palette of 8 hues plus 3 semantic anchors (amber, neutral, muted). Tuned for warm-paper rendering, validated against deuteranopia / protanopia / tritanopia. The palette every plot on anyplot.ai uses.",
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/palette",
            body=_PALETTE_BOT_BODY,
        )
    )


@router.get("/seo-proxy/map")
async def seo_map():
    """Bot-optimized network map page with correct og:tags."""
    return HTMLResponse(
        _render_bot_html(
            title="Network Map | anyplot.ai",
            description=(
                "Interactive network map of plot specifications grouped by visual similarity — "
                "explore relationships across all anyplot.ai chart types."
            ),
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/map",
        )
    )


@router.get("/seo-proxy/stats")
async def seo_stats(db: AsyncSession | None = Depends(optional_db)):
    """Bot-optimized stats page: the live catalogue counts, not just og:tags.

    Uses the same cache key the /stats endpoint populates (and the startup
    prewarm fills), so this adds no extra DB load. Without a DB the body
    degrades to the registry-derived counts.
    """
    if db is not None:

        async def _fetch() -> StatsResponse:
            return await _compute_stats(db)

        stats = await get_or_set_cache(
            cache_key("stats"), _fetch, refresh_after=settings.cache_refresh_after, refresh_factory=_refresh_stats
        )
        body = (
            "<h1>anyplot in numbers</h1>"
            "<ul>"
            f"<li>{stats.specs} plot specifications</li>"
            f"<li>{stats.plots} rendered implementations</li>"
            f"<li>{stats.libraries} libraries across {stats.languages} languages</li>"
            "</ul>"
        )
    else:
        body = (
            f"<h1>anyplot in numbers</h1><p>{_LIBRARY_COUNT} libraries across {len(LANGUAGES_METADATA)} languages.</p>"
        )
    body += (
        '<p>Live machine-readable counts: <a href="https://api.anyplot.ai/stats">api.anyplot.ai/stats</a>; '
        "per-library quality scores and coverage on the "
        '<a href="https://anyplot.ai/stats">interactive page</a>.</p>'
    )
    return HTMLResponse(
        _render_bot_html(
            title="Stats | anyplot.ai",
            description="Platform statistics: library scores, coverage, tags, and top implementations.",
            image=DEFAULT_HOME_IMAGE,
            url="https://anyplot.ai/stats",
            body=body,
        )
    )


# =============================================================================
# Spec routes — new structure: /{spec_id}, /{spec_id}/{language}, /{spec_id}/{language}/{library}
# =============================================================================


@router.get("/seo-proxy/{spec_id}")
async def seo_spec_hub(spec_id: str, db: AsyncSession | None = Depends(optional_db)):
    """Bot-optimized cross-language spec hub."""
    # A path that can't be a spec id is answered here: every scanner probe
    # (`/.env`, `/wp-login.php`) arrives on this route, and none of them is
    # worth a query.
    if not _SPEC_ID_RE.fullmatch(spec_id):
        raise HTTPException(status_code=404, detail="Spec not found")
    if db is None:
        # Degraded mode: without the catalogue we cannot tell a real spec from
        # an invented one, so this page must not be indexable — serving it
        # otherwise recreates the defect #10453 removed, an indexable
        # near-duplicate for any string anyone tries.
        return HTMLResponse(
            _render_bot_html(
                title=f"{html.escape(spec_id)} | anyplot.ai",
                description=DEFAULT_DESCRIPTION,
                image=DEFAULT_HOME_IMAGE,
                url=f"https://anyplot.ai/{html.escape(spec_id)}",
                noindex=True,
            )
        )

    key = cache_key("seo", spec_id)
    cached = get_page_cache(key)
    if cached:
        return HTMLResponse(cached)

    repo = SpecRepository(db)
    spec = await repo.get_by_id(spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail="Spec not found")

    has_previews = any(i.preview_url for i in spec.impls)
    image = f"https://api.anyplot.ai/og/{spec_id}.png" if has_previews else DEFAULT_HOME_IMAGE

    result = _build_spec_hub_html(spec, image)
    set_page_cache(key, result)
    return HTMLResponse(result)


@router.get("/seo-proxy/{spec_id}/{language}")
async def seo_spec_language(spec_id: str, language: str):
    """Permanent redirect: language-overview URLs are consolidated onto the hub.

    The /{spec_id}/{language} tier was consolidated into /{spec_id} to eliminate
    duplicate content. Bots following this endpoint get a 301 to the public hub
    URL; humans get the SPA redirect configured in app/src/routes/index.tsx. The
    `language` query parameter is dropped because the hub's canonical tag does
    not include it — Google should consolidate the page, not a filtered variant.
    """
    del language  # referenced for route matching only; deliberately not forwarded
    if not _SPEC_ID_RE.fullmatch(spec_id):
        raise HTTPException(status_code=404, detail="Spec not found")
    # The Location must be the PUBLIC url, not this router's internal path.
    # nginx serves crawlers by prepending /seo-proxy to the incoming request
    # URI (`proxy_pass $seo_backend/seo-proxy$request_uri`), so a Location of
    # /seo-proxy/{spec} is fetched by the bot as anyplot.ai/seo-proxy/{spec},
    # arrives here as /seo-proxy/seo-proxy/{spec}, and re-matches this very
    # route with spec_id="seo-proxy" and language="{spec}" -- which redirects
    # again, forever. Googlebot recorded the loop as 48 "Redirect error" URLs.
    #
    # Belt-and-braces redirect-target sanitisation:
    #   1. _SPEC_ID_RE.fullmatch() above already constrains spec_id to
    #      lowercase alphanum + hyphens, and requires it to be non-empty.
    #   2. urllib.parse.quote() percent-encodes anything outside [-A-Za-z0-9],
    #      which is a CodeQL-recognised sanitizer for `py/url-redirection`.
    #   3. urlparse() + scheme/netloc check guarantees the assembled URL is
    #      a same-origin path, and the explicit "//" rejection keeps it from
    #      being read as a protocol-relative url (`//evil.com`).
    safe_spec = quote(spec_id, safe="-")
    target = "/" + safe_spec
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/") or target.startswith("//"):
        raise HTTPException(status_code=400, detail="Invalid redirect target")
    return RedirectResponse(url=target, status_code=301)


@router.get("/seo-proxy/{spec_id}/{language}/{library}")
async def seo_spec_implementation(
    spec_id: str, language: str, library: str, db: AsyncSession | None = Depends(optional_db)
):
    """Bot-optimized implementation detail."""
    # Answered without a query: a path that can't be a spec id, and a library
    # that doesn't exist or belongs to another language. Such a pair has no
    # row, so the database could only say the same 404.
    if not _SPEC_ID_RE.fullmatch(spec_id):
        raise HTTPException(status_code=404, detail="Spec not found")
    if LIBRARY_LANGUAGES.get(library) != language:
        raise HTTPException(status_code=404, detail="Implementation not found")
    if db is None:
        # Same reasoning as the hub route — unverifiable, so not indexable.
        return HTMLResponse(
            _render_bot_html(
                title=f"{html.escape(spec_id)} - {html.escape(library)} | anyplot.ai",
                description=DEFAULT_DESCRIPTION,
                image=DEFAULT_HOME_IMAGE,
                url=f"https://anyplot.ai/{html.escape(spec_id)}/{html.escape(language)}/{html.escape(library)}",
                noindex=True,
            )
        )

    key = cache_key("seo", spec_id, language, library)
    cached = get_page_cache(key)
    if cached:
        return HTMLResponse(cached)

    repo = SpecRepository(db)
    spec = await repo.get_by_id(spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail="Spec not found")

    impl = next(
        (i for i in spec.impls if i.library_id == library and i.library and i.library.language == language), None
    )
    if impl is None:
        # The spec exists but this language/library pair does not. This used to
        # serve a 200 with a minimal meta-only page, so that bots holding stale
        # URLs after a regen still got something — but neither segment is
        # validated anywhere, so every {spec}/{any string}/{any string} URL was
        # an indexable page carrying its own self-referencing canonical. That is
        # an unbounded supply of thin near-duplicates competing with the real
        # catalogue for the same crawl budget, and it kept 161 URLs from the
        # highcharts Python->JS migration (#8516) indexed months after the
        # implementations were deleted. They are worth 10 clicks per 28 days
        # between them, so they are dropped rather than redirected.
        raise HTTPException(status_code=404, detail="Implementation not found")

    image = f"https://api.anyplot.ai/og/{spec_id}/{language}/{library}.png" if impl.preview_url else DEFAULT_HOME_IMAGE
    code_impl = await ImplRepository(db).get_code(spec_id, library, language)
    code = strip_noqa_comments(code_impl.code) if code_impl and code_impl.code else None
    result = _build_impl_html(spec, impl, code, image)
    set_page_cache(key, result)
    return HTMLResponse(result)
