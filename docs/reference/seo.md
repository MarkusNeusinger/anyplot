# SEO architecture

This document describes the SEO infrastructure for anyplot.ai, including bot detection, dynamic meta tags, branded og:images, and sitemap generation.

## Overview

anyplot.ai is a React SPA (Single Page Application). SPAs have a fundamental SEO challenge: social media bots and search engine crawlers cannot execute JavaScript, so they see an empty page without proper meta tags.

Our solution uses **nginx-based bot detection** to serve pre-rendered HTML with correct `og:tags` to bots, while regular users get the full SPA experience.

## Architecture diagram

```
                                    ┌─────────────────────┐
                                    │   Social Media Bot  │
                                    │  (Twitter, FB, etc) │
                                    └──────────┬──────────┘
                                               │
                                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│                           nginx (Frontend)                            │
│                                                                       │
│  1. Check User-Agent against bot list                                │
│  2. If bot → proxy to api.anyplot.ai/seo-proxy/*                     │
│  3. If human → serve React SPA (index.html)                          │
└──────────────────────────────────────────────────────────────────────┘
                    │                               │
                    │ Bot                           │ Human
                    ▼                               ▼
    ┌───────────────────────────┐    ┌───────────────────────────┐
    │   Backend API (FastAPI)   │    │      React SPA            │
    │                           │    │                           │
    │  /seo-proxy/*             │    │  Client-side routing      │
    │  Returns HTML with:       │    │  Dynamic content          │
    │  - og:title               │    │  Full interactivity       │
    │  - og:description         │    │                           │
    │  - og:image (branded)     │    │                           │
    └───────────────────────────┘    └───────────────────────────┘
                    │
                    │ og:image URL
                    ▼
    ┌───────────────────────────┐
    │   /og/{spec_id}.png       │  ← Collage (2x3 grid, top 6 by quality)
    │   /og/{spec_id}/{lib}.png │  ← Single branded implementation
    │                           │
    │   Dynamically generated   │
    │   1-hour cache            │
    └───────────────────────────┘
```

## Bot detection

A request gets the prerendered page for one of two reasons, and nginx's
`$prerender` variable is their "or":

- **Its user agent carries a token of the `$is_bot` map**
  ([Detected bots](#detected-bots)). The list is kept by hand.
- **Cloudflare verified it as a bot of a category that reads content**
  ([By Cloudflare's verdict](#by-cloudflares-verdict)). Cloudflare keeps the
  members, so a new search or AI crawler is served from the day it is verified.

### By Cloudflare's verdict

The edge sets `X-Verified-Bot-Category` on every request it proxies
([Verified or not](machine-readers.md#verified-or-not)), and a client's own
copy of the header never passes the edge. nginx's `$prerender_category` map
turns eight of Cloudflare's 17 categories into "prerender", whatever the user
agent says:

| Prerendered on Cloudflare's word | Typical members |
|---|---|
| Search Engine Crawler | Googlebot, Bingbot, ExaSearchBot, Qwant |
| AI Search | OAI-SearchBot, Parallel's ShapBot |
| AI Crawler | GPTBot, ClaudeBot |
| Page Preview | the link preview fetchers of Slack, Discord, Facebook |
| Archiver | Internet Archive, Common Crawl |
| Aggregator | Pinterest |
| Feed Fetcher | feed readers |
| Academic Research | library and research crawlers |

The list is closed and everything else is off, because "verified" doesn't mean
"never a person", and not every bot should see this page:

| Not prerendered by category | Why |
|---|---|
| AI Assistant | Since 2026-07-01 Cloudflare's signed agents are verified too. Some are remote browsers a person directs (ChatGPT agent, Browserbase, Anchor Browser), and that person must get the app. The assistants' text fetchers are in `$is_bot` by their own tokens. |
| Search Engine Optimization | Cloudflare files Google Lighthouse, GTmetrix, and Pingdom here, which measure the page a person gets. The SEO tools' crawlers are in `$is_bot` by their own tokens. |
| Monitoring & Analytics, Security, Accessibility | They exist to test what people get. A monitor on the prerendered page can't see a blank app. |
| Advertising & Marketing | It judges the landing page a person gets. |
| Social Media Marketing, Webhooks, Other | Off until someone has looked at what they hold. |
| A category Cloudflare adds later | nginx reads an unknown category as `other`, which is off. |

Only the page routing reads `$prerender`. The analytics shield on `/api/event`
keeps reading `$is_bot` alone: a rule that hides traffic from the numbers may
only name automation by its own token
([The principle](../../infra/cloudflare/README.md#the-principle)).

What the change was for, measured in the machine-read lines of the seven days
to 2026-11-12: Cloudflare-verified bots fetched 13,525 pages and got the empty
app shell, because their tokens weren't in the map. ExaSearchBot made 7,971 of
them and runs no JavaScript, so it read nothing; Parallel's ShapBot made 3,954
and rendered the app in a browser of its own, at about 1.7 API reads per page.
The category list covers 12,032 of the 13,525 and the six SEO tokens another
1,467. The remaining 26 (Security 23, Accessibility 2, Advertising & Marketing
1) keep the app on purpose.

To check the verified path, ask the raw origin, where the gate's secret stands
for the edge: `bot-serving-check.yml` and the deploy smoke in
`app/deploy_smoke.sh` send a browser's user agent with
`X-Verified-Bot-Category: Search Engine Crawler` and expect the page's
canonical link, and with `Monitoring & Analytics` and expect the app shell.
Through the edge the header can't be set by a client, so a manual probe there
proves nothing either way.

### Detected bots

nginx detects 62 User-Agent patterns (counted 2026-11-12), organized by category:

**Social Media:**
| Bot | User-Agent Pattern |
|-----|-------------------|
| Twitter/X | `twitterbot` |
| Facebook | `facebookexternalhit` |
| LinkedIn | `linkedinbot` |
| Pinterest | `pinterestbot` |
| Reddit | `redditbot` |
| Tumblr | `tumblr` |
| Mastodon | `mastodon` |

**Messaging Apps:**
| Bot | User-Agent Pattern |
|-----|-------------------|
| Slack | `slackbot` |
| Discord | `discordbot` |
| Telegram | `telegrambot` |
| WhatsApp, Signal | `whatsapp` |
| Viber | `viber` |
| Skype/Teams | `skypeuripreview` |
| Microsoft Teams | `microsoft teams` |
| Snapchat | `snap url preview` |

**An entry names the app's preview fetcher, never the app.** An app's in-app
browser is Safari or Chrome with the app's name appended to the user agent,
and the person in it must get the page a browser gets, with its analytics: a
match in this map serves the prerendered page and drops the Plausible event
(see [The analytics shield](plausible.md#the-analytics-shield)).
`tests/unit/api/test_analytics_event_proxy.py` holds the in-app browsers no
entry may match and the fetchers that must still match. Checked on 2026-11-12:

- **Snapchat**: the fetcher signs as
  `Snap URL Preview Service; bot; snapchat; …`
  ([Snap's documentation](https://developers.snap.com/robots)), and the in-app
  browser carries `Snapchat/<version>`. Until 2026-11-12 the entry was
  `snapchat`, which matched both.
- **Signal**: its fetcher signs as `WhatsApp/2`
  ([Signal-Android #10060](https://github.com/signalapp/Signal-Android/issues/10060)),
  so the `whatsapp` entry serves it. The entry `signal` matched no fetcher and
  was removed on 2026-11-12.
- **Viber**: the fetcher is the sender's own phone and signs as its WebView
  with `Viber/<version>`, the shape an in-app browser has too. The two can't be
  told apart by user agent, so the entry stays for the previews. A person in
  Viber's in-app browser would get the prerendered page.
- **Facebook, Instagram, X, LinkedIn, Pinterest, Telegram**: their in-app
  browsers carry tokens of their own (`FBAN`, `Instagram`, `Twitter for
  iPhone`, `LinkedInApp`, `Pinterest/iOS`, `Telegram-Android`) that no entry
  matches.

In the 30 days before 2026-11-12 the site's request log held no request from
Snapchat, Signal, Viber, Tumblr, or Teams under these names, so nobody was
served the wrong page; the map was wrong for the day someone is.

**User-directed AI fetchers:**

These arrive because a human asked their assistant to open a page — they are
not index crawlers. Google documents its own as
[generally ignoring robots.txt](https://developers.google.com/search/docs/crawling-indexing/google-user-triggered-fetchers),
so this map is the only control point for them: robots.txt cannot govern what
they fetch, only this decides what they receive. Every entry below was verified
receiving the empty SPA shell before it was added (2026-08-18) — an assistant
asked about a plot page could describe nothing at all.

| Fetcher | User-Agent Pattern |
|---------|-------------------|
| Gemini (NotebookLM) | `gemininotebook`, `notebooklm` |
| Gemini Deep Research | `gemini-deep-research` |
| Google agents (Mariner) | `googleagent`, `google-agent` |
| Meta AI | `meta-externalfetcher` |
| Mistral (Le Chat) | `mistralai-user`, `mistralai-index` |
| DuckDuckGo AI | `duckassistbot` |
| Amazon (retrieval) | `amzn-searchbot`, `amzn-user` |
| Meta AI search | `meta-webindexer` |
| xAI / Grok · You.com · Cohere | `grok` (subsumes grokbot, xai-grok, grok-deepsearch and the bare `Grok` token), `xai` (an `xAI-Bot` UA without the grok substring fell through to the shell, 2026-08-28), `youbot`, `cohere-ai` — community-reported tokens, no vendor documentation; best-effort |

Three vendor splits are easy to get backwards, so they are spelled out:

- **Meta**: `meta-externalfetcher` (user-directed) and `meta-webindexer` (AI
  search index) are served; `meta-externalagent`, the training crawler, has
  been served too since 2026-08-19, when the map began to err toward listing.
- **Mistral**: `mistralai-user` and `mistralai-index` are served — Mistral
  documents both as never used for generative-AI training; `mistralai-training`
  is the training crawler and is not mapped.
- **Amazon**: `amzn-searchbot` and `amzn-user` are the sanctioned retrieval
  agents, both documented as not crawling for model training; `amazonbot`,
  Amazon's documented crawler token, has been served too since 2026-08-19.

Mapping is not permission. This map decides only *what* an agent receives once
it arrives; whether it may crawl at all is robots.txt plus Cloudflare's AI Crawl
Control — which is why mapping community-reported tokens costs nothing, and why
an unmapped agent is not thereby declined. Under the current policy every
crawler may crawl, so the mapping question is only ever about rendering.

**Search Engines:**
| Bot | User-Agent Pattern |
|-----|-------------------|
| Google | `googlebot` |
| Google URL inspection | `google-inspectiontool` |
| Google misc crawler | `googleother` |
| Bing | `bingbot` |
| Yandex | `yandexbot` |
| DuckDuckGo | `duckduckbot` |
| Baidu | `baiduspider` |
| Apple | `applebot` |

**AI Assistants & AI Search:**
| Bot | User-Agent Pattern | Role |
|-----|-------------------|------|
| Anthropic crawler | `claudebot` | index/crawl |
| Claude user fetch | `claude-user` | a human asked Claude to open the page |
| Claude search | `claude-searchbot` | citation index |
| OpenAI crawler | `gptbot` | training crawler; allowed and mapped |
| ChatGPT search | `oai-searchbot` | citation index |
| ChatGPT user fetch | `chatgpt-user` | a human asked ChatGPT to open the page |
| Perplexity | `perplexitybot`, `perplexity-user` | citation index / user fetch |
| Amazon crawler | `amazonbot` | index crawler |
| Meta crawler | `meta-externalagent` | training crawler |
| xAI search | `xai-searchbot`, served through `xai` | search index |

None of these execute JavaScript, so without the map entries an AI answer
citing anyplot would describe the empty SPA shell. The map decides **what** a
crawler is served, never **whether** it may fetch — that is the robots.txt +
Cloudflare question in [AI crawler policy](#ai-crawler-policy).

**SEO tools:**
| Bot | User-Agent Pattern |
|-----|-------------------|
| Semrush | `semrushbot` |
| Ahrefs | `ahrefsbot` |
| DataForSEO | `dataforseobot` |
| Majestic | `mj12bot` |
| Moz | `dotbot` |
| Haloscan | `halobot` |

They are in the map since 2026-11-12, by token and not by Cloudflare's
category, which they share with the speed tests
([By Cloudflare's verdict](#by-cloudflares-verdict)). A new SEO vendor in
`AI_AGENTS` needs its token here too; a test holds the two together.

**Counted, without a token in the map:** these crawlers are named in the
vendor table but not here. Each gets the prerendered page when Cloudflare
verifies it in a prerendered category, and the app shell otherwise. Either
read is a machine-read line ([Machine readers](machine-readers.md)), with the
purpose in brackets; the debug page's `shell` column shows who still reads
nothing.

| Bot | User-Agent Pattern | Purpose |
|-----|-------------------|---------|
| Exa | `exasearchbot` | AI search index (`index`); verified as Search Engine Crawler |
| Keenable | `keenable-user`, `keenable` | a person's agent / AI search index |
| Parallel | `shap-user`, `shapbot` | a person's agent / AI search index; ShapBot is verified as AI Search. Until 2026-11-12 it read the page through the shell in a browser of its own (Lightpanda) and the app's API calls |
| Google Vertex AI agents | `google-cloudvertexbot` | builds an agent's grounding on the site owner's request (`index`) |
| ByteDance | `bytespider` | training crawler (`training`) |
| Common Crawl | `ccbot` | training corpus (`training`) |
| Qwant · Petal · Sogou | `qwantbot`, `petalbot`, `sogou web spider` | search engines (`search`); Qwant is verified as Search Engine Crawler |

**Link preview services and small crawlers:**
| Bot | User-Agent Pattern |
|-----|-------------------|
| Embedly | `embedly` |
| Quora | `quora link preview` |
| Outbrain | `outbrain` |
| Rogerbot | `rogerbot` |
| Showyoubot | `showyoubot` |

### nginx configuration

Located in `app/nginx.conf`:

```nginx
# Bot detection map
map $http_user_agent $is_bot {
    default 0;
    ~*twitterbot 1;
    ~*facebookexternalhit 1;
    # ... more bots
}

# Cloudflare's verdict: the categories that read content
map $machine_category $prerender_category {
    default 0;
    "Search Engine Crawler" 1;
    "AI Search" 1;
    # ... six more
}

# A token, or a verified bot of a listed category
map "$is_bot:$prerender_category" $prerender {
    default 1;
    "0:0" 0;
}

# SPA routing with bot detection
location / {
    error_page 418 = @seo_proxy;
    if ($prerender) {
        return 418;  # Trigger proxy to backend
    }
    try_files $uri $uri/ /index.html;
}

# Named location for bot proxy
location @seo_proxy {
    proxy_pass https://api.anyplot.ai/seo-proxy$request_uri;
    proxy_connect_timeout 3s;
    proxy_read_timeout 10s;
    proxy_next_upstream_timeout 10s;
}
```

### What bounds the crawler path

The site's nginx is one instance with 80 request slots that people and
crawlers share, and each prerendered page is a request to the API. Four things
keep a crawler from costing a person anything:

- **The hop gives up early.** `@seo_proxy` and `@seo_proxy_python` connect
  within 3 seconds and wait 10 seconds for the answer, where nginx's default is
  60 seconds each. A crawler page takes 40 ms at the median, and the slowest of
  the 3,718 served from 2026-11-09 to 2026-11-12 took 2.3 seconds. Past the
  limit the crawler gets nginx's 504 and comes back later.
  `proxy_next_upstream_timeout 10s` keeps that limit whole: the API's host
  name resolves to several addresses, and without it nginx would ask the next
  one after a timeout, with another 10 seconds for each. There is no fallback
  to the app shell: a shell with the home page's title in place of a plot page
  is worse for an index than a 5xx. The sitemap and `llms-full.txt` hops keep
  nginx's default, because a cold generation of either can be slow.
- **An impossible path is a 404 without a query.** `/seo-proxy/{spec_id}` and
  `/seo-proxy/{spec_id}/{language}/{library}` check the shape of the spec id,
  and the implementation route checks that the library exists and belongs to
  the language, before they ask the database. Every scanner probe that carries
  a crawler's user agent (`/.env`, `/wp-login.php`) arrives on the first route.
- **The pages have a cache of their own.** The API keeps up to 1,000 of them
  for a day (`prerender_cache_maxsize` in `core/config.py`), apart from the
  cache of its other answers. One crawler reading the catalogue writes a few
  thousand pages within the hour; in a shared cache that pushed out the
  filters, the sitemap and the stats, and each of those is a database read on
  a person's next request. Most pages are read about once a day, so a cache
  that held the whole catalogue would add memory and few hits. The flush after
  a database sync (`POST /debug/cache/invalidate`) empties both caches.
- **The debug page shows who got nothing.** The machine readers section counts
  a vendor's prerendered pages and its shell reads in two columns
  ([Machine readers](machine-readers.md#the-debug-section)).

### The crawler path only exists behind the edge

Since the app's origin gate, every server block in `app/nginx.conf` refuses a
request that does not carry the `X-Origin-Secret` Cloudflare stamps — so this
whole path is reachable at `https://anyplot.ai/...` and nowhere else. That is
the point: on the raw `*.run.app` URL, the `$is_bot` map above was a free relay
into `@seo_proxy`, which is a repository query on a cache miss and an outbound
Plausible event per request, for anyone who set a user agent.

Two consequences for anything that measures this path:

- **`bot-serving-check.yml` sends the header** out of the `ORIGIN_SECRET`
  repository secret, because it probes the Cloud Run origin on purpose
  (Cloudflare 403s runner IPs even for a UA-spoofed Googlebot). It reads the
  origin's `/_health` first and fails with a message naming the secret rather
  than reporting ~42 403s as a broken crawler path.
- **A manual crawler probe goes through the edge**, which it always should have:
  `curl -A "Googlebot" https://anyplot.ai/scatter-basic`. The same curl against
  the `run.app` URL now answers 403 by design.

The gate itself, its rollout and the hostnames it covers:
[`infra/cloudflare/README.md`](../../infra/cloudflare/README.md#the-sites-own-origin-anyplot-app).

## SEO proxy endpoints

Backend endpoints that serve HTML with correct meta tags for bots.

**Router**: `api/routers/seo.py`

### Endpoints

| Endpoint | Purpose | og:image |
|----------|---------|----------|
| `GET /seo-proxy/` | Home page | Default (`api.anyplot.ai/og/home.png`) |
| `GET /seo-proxy/plots` | Plots page | Default |
| `GET /seo-proxy/specs` | Specs page | Default |
| `GET /seo-proxy/about` | About page: who built it, how it is built, the pipeline, the stack and running costs, and the origin | Default |
| `GET /seo-proxy/legal` | Legal page: legal notice and privacy policy | Default |
| `GET /seo-proxy/agent` | The data assistant's explainer at `/agent`: what the chat does and which model it runs on, three example pairs, the line on how the chat is built, and the terms of use under their heading, word for word and in the order `AgentIntro.tsx` has them. It answers a chat's address (`/agent?spec=…`) too, because nginx passes the query on. `noindex`, as the page is. Declared before `{spec_id}`, which would otherwise answer 404 for an unknown spec `agent`. | Default |
| `GET /seo-proxy/{spec_id}` | Spec overview (cross-language hub) | Collage (2x3 grid) |
| `GET /seo-proxy/{spec_id}/{language}` | **301** → `/seo-proxy/{spec_id}` (consolidated) | — |
| `GET /seo-proxy/{spec_id}/{language}/{library}` | Implementation | Single branded |

### HTML template

All SEO proxy endpoints share one template (`BOT_HTML_TEMPLATE` + `_render_bot_html()`):
the `<head>` carries the meta/OG/Twitter tags plus an optional JSON-LD script, and the
`<body>` carries what search engines actually index. Every page ends with a site-wide
`<nav>` (home, plots, specs, libraries, map, palette, mcp, stats, about) so crawlers
landing deep can walk the site without executing the SPA.

```html
<!DOCTYPE html>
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
    <link rel="canonical" href="{url}" />
    {jsonld}
</head>
<body>
{body}
</body>
</html>
```

### Site icons

The three icon links in the template mirror `app/index.html`. A crawler never receives
`index.html`, so the bot `<head>` has to declare the icons itself; without them Google's only
candidate is the `/favicon.ico` fallback. The files live in `app/public/` and are generated by
`scripts/generate_favicon.py`:

| File | Purpose |
|------|---------|
| `favicon.ico` (16, 32, 48 px) | Google's favicon fallback and clients without SVG icon support |
| `favicon.svg` | Browser tab. Outlined paths, because an SVG favicon loads no webfonts |
| `apple-touch-icon.png` (180 px) | iOS home screen and link previews |
| `icon-512.png` | Square `Organization.logo` in the JSON-LD of `index.html` and `seo.py` |

The links are absolute (`https://anyplot.ai/...`) so they resolve the same way whichever host
proxied the bot. After an icon change, request re-indexing of the home page in Search Console;
Google refreshes favicons over days to weeks.

Per-page body content:

| Page | Body | JSON-LD |
|------|------|---------|
| Static pages (`/`, `/plots`, …) | `<h1>` + description + nav | — |
| Spec hub `/{spec_id}` | lead paragraph naming every library by language, description, preview `<img>`, one link per implementation page, the spec's sources if it names any | `BreadcrumbList` + `ItemList` + `CollectionPage` (`primaryImageOfPage`, `mainEntity` → the `ItemList`, and `isBasedOn` + `citation` for the sources) |
| Implementation `/{spec_id}/{language}/{library}` | lead paragraph naming the sibling libraries and linking the hub, description, preview `<img>`, full source in `<pre><code>` (noqa-stripped, HTML-escaped), hub link, the spec's sources if it names any, sibling-implementation links | `BreadcrumbList` + `SoftwareSourceCode` (`mainEntityOfPage`) + `WebPage` (`primaryImageOfPage`, `mainEntity` → the code, and `isBasedOn` + `citation` for the sources) |

Display names (Matplotlib, Makie.jl, Apache ECharts, …) are derived from
`core/constants.py` (`LANGUAGES_METADATA` / `LIBRARIES_METADATA`) — never
hand-maintained in the router.

### A spec's sources

A spec can name the works that gave the idea for the plot and the literature its values
follow, in the `sources` block of its `specification.yaml`
([repository reference](repository.md#plotsspecification-idspecificationyaml)). For a
spec that names at least one work, both page types show them under a "Sources" heading,
in the groups "Inspired by" and "References": each title links to the work's address, a
DOI links to `https://doi.org/<doi>` as `doi:<doi>`, and an ISBN is plain text. A spec
without entries gets neither the section nor the properties below. The section is in the
body as well as in the JSON-LD, because the HTML-to-Markdown converters that assistants
read pages through drop `<script>`.

In the JSON-LD, the entries go on the page's node: `CollectionPage` on the hub, `WebPage`
on an implementation page. Each entry is a `CreativeWork` with `name`, `url`, and, for a
DOI or an ISBN, an `identifier` list of `PropertyValue` nodes (`propertyID` `DOI` or
`ISBN`).

- `isBasedOn` holds the works under "Inspired by". schema.org defines it as a resource
  the work is derived from; the page presents the spec, whose idea comes from these
  works.
- `citation` holds the works under "References".

The `SoftwareSourceCode` node of an implementation page keeps `isBasedOn` pointing at the
hub alone and carries no `citation`: the catalog takes ideas from other works and never
their code, so the code derives from the spec only. The SPA builds the same nodes in
`app/src/pages/SpecPage.tsx` (`app/src/utils/specSources.ts`) for clients that run it.

### Titles, headings, and snippets

The `<title>` repeats the `<h1>` text and adds the ` | anyplot.ai` suffix,
because Google builds its title link from both:

| Page | `<title>` (example) | Meta/OG description |
|---|---|---|
| Spec hub | `Manhattan Plot for GWAS in Python, R, Julia and JavaScript \| anyplot.ai` | the plain spec description |
| Implementation | `Manhattan Plot for GWAS in plotnine (Python) \| anyplot.ai` | `{title} in {library} ({language}), also in {n} other libraries: {spec description}` |

A searcher on 2026-09-26 reported that "manhattan plot python" returned
`Manhattan Plot for GWAS - plotnine`, with nothing to say that seven other
Python libraries had the same plot. Neither title then named a language: the
hub's was the bare spec title, so an implementation page, whose body said
"Python", outranked the hub that lists all of them. The formats above fix both
sides:

- The hub title names the languages the spec is implemented in, so a query
  that includes one matches the page that offers every library.
- The implementation title and description name the page's own library and
  language, and the description says how many other libraries have the plot.
  A count rather than the names keeps the spec's own description in the
  155-character snippet, so the up to 15 implementation pages of a spec still
  differ from one another. Bing Webmaster Tools flagged identical descriptions
  across them in 2026-09.
- A lead paragraph right under each `<h1>` names the libraries in plain text,
  grouped by language: all of them on the hub, the siblings on an
  implementation page with the page's own language first. Google often builds
  the snippet from body text, so this is where "also in Matplotlib, Seaborn, …"
  has to be. On an implementation page the paragraph links the hub with the
  hub's own title as anchor text, so every implementation page tells Google
  which page covers all the languages.

The hub's meta description stays the plain spec description: Google asks for
broad descriptions on aggregation pages and rarely shows keyword lists, and the
title and lead paragraph already carry the languages and libraries. The meta
description is trimmed to 155 characters (`_meta_description()`); body copy and
JSON-LD carry the full text.

Languages follow the registry order (Python, R, Julia, JavaScript) and libraries
their id order within a language, in titles, lead paragraphs, link lists and the
`ItemList` alike, so a page reads the same after every regeneration.

Implementation pages don't declare the hub as their canonical. Each one carries
its own source code, so it's a distinct page rather than a duplicate, and
consolidating 15 of them onto the hub would drop the code a library-specific
query is looking for.

## What a crawler sees of the plot

Two different images exist per implementation, and the bot page carries both,
deliberately:

| Image | What it is | Where it appears |
|---|---|---|
| `api.anyplot.ai/og/{spec}/{language}/{library}.png` | 1200×630 branded social card; the plot is a thumbnail inside chrome | `og:image`, `twitter:image` |
| `…/plot-light.png`, `…/plot-dark.png` in GCS | the actual render, full resolution | the page body, as a `<picture>` |
| `…/plot-light_1200.png` in GCS | the light render at 1200 px, the body's `<img src>` | `primaryImageOfPage` in the JSON-LD |

The card is right for a shared link and wrong for an assistant asked to show the
plot — in it the plot is roughly a third of the frame and the cell labels are
barely legible. So the body carries the real render instead. Attribution does not
suffer: every render's own title reads `{spec} · {language} · {library} ·
anyplot.ai`, so the source travels with the image wherever it is embedded.

The same reasoning applies to the thumbnail next to a Google result. Google
documents three ways to name a page's preferred image: `primaryImageOfPage`,
an image on the page's `mainEntity`, and `og:image`. Until 2026-09-26 only
`og:image` was set, and it named the text-heavy card, so no result showed a
thumbnail. Both page types now carry a `WebPage` node (`CollectionPage` on the
hub) whose `primaryImageOfPage` is the exact URL of the body's `<img src>`: the
page's own render, or on the hub the render of the best-scoring implementation.
On an implementation page the `SoftwareSourceCode` node is also the page's
`mainEntity`, with the render as its `image`.

`og:image` stays the card, because link previews and the share counter
(`api/shared_links.py`) depend on it. So on a page with a render, `og:image` and
`primaryImageOfPage` name different images on purpose: the new signal adds a
clean candidate, it doesn't withdraw the card, and Google weighs the signals
itself. A page without a render gets no `primaryImageOfPage`, so that signal
never names the card; the card is still a candidate there, as `og:image`, as the
body image and, on an implementation page, as the `image` of the
`SoftwareSourceCode` main entity. If results still show no thumbnail a few weeks
after the recrawl, the next lever is pointing `og:image` at the render too,
which costs the branded link preview. Google picks a thumbnail per query and
never guarantees one, so check the result weeks after a recrawl rather than
right after a deploy.

Below the image the page lists every asset **in words**, because a `<picture>`
tells a browser which file to take but tells a reader nothing about which is
which — and says nothing at all about the interactive version:

- full-resolution render, light and dark
- interactive version, light and dark, where the library produces one

The interactive HTML exists for **2,229 of 3,583 implementations** (plotly,
altair, bokeh, pygal, lets-plot and every JavaScript library), is publicly
fetchable, and was mentioned nowhere in the machine-facing page until this list
existed. A static library simply gets no such entry.

The pipeline writes `_400`, `_800` and `_1200` derivatives beside each render and
the suffix is the true pixel width — verified across square and wide plots in all
four languages. Those three form the `srcset`. The full-size original is **not**
in it: its width varies per plot (2400, 3200, 4766 among the ones measured), so
no honest `w` descriptor exists for it. It gets its own link instead, and the
`src` points at the 1200px variant so a consumer ignoring `srcset` does not pull
a five-megapixel file.

## Branded OG images

Dynamically generated preview images with anyplot.ai branding.

**Router**: `api/routers/og_images.py`
**Image Processing**: `core/images.py`

### Endpoints

| Endpoint | Description | Dimensions |
|----------|-------------|------------|
| `GET /og/{spec_id}.png` | Collage of top 6 implementations | 1200x630 |
| `GET /og/{spec_id}/{language}/{library}.png` | Single branded implementation | 1200x630 |

### Single implementation image

Layout:
- anyplot.ai logo (centered, MonoLisa font 42px, weight 700)
- Tagline: "Beautiful Python plotting made easy."
- Plot image in rounded card with shadow
- Label: `{spec_id} · {library}`

### Collage image (spec overview)

Layout:
- anyplot.ai logo (centered, MonoLisa font 38px)
- Tagline
- 2x3 grid of top 6 implementations (sorted by `quality_score` descending)
- Each plot in 16:9 rounded card with label below

### Caching

- **TTL**: 24 hours (`cache_ttl` in `core/config.py`); a database sync clears the cache earlier
- **Cache Key**: `og:{spec_id}:{library}` or `og:{spec_id}:collage`
- **Storage**: In-memory API cache

### Font

Uses **MonoLisa Code 3.000** variable font (commercial, not in repo):

- Downloaded from GCS: `gs://anyplot-static/fonts/v3/desktop/MonoLisaCodeUpright.ttf`.
  The folder is private: whoever runs the renderer needs read access to the bucket,
  and the API's runtime account has it (see
  [Static files and their access](repository.md#static-files-and-their-access))
- Italic variant (`MonoLisaCodeItalic.ttf`) for the tagline swashes
- Cached locally in `/tmp/anyplot-fonts/v3/` (the version is part of the path
  so a warm container never serves an older file under the same name)
- Two variable axes (`wght`, `GRAD`); the renderer sets only `wght` and leaves
  `GRAD` at its default of 0
- Fallback: DejaVuSansMono-Bold. A card drawn in it is still a valid 200 PNG; the
  signal is the warning `Could not load MonoLisa font from GCS` in the API's log.
  The loader tries again after 10 minutes, but the home card keeps the fallback
  until the instance restarts, and a cached card keeps it until its cache entry
  expires or a database sync clears the cache

### Text shaping (libraqm)

The home card draws its `— any library.` line with the OpenType stylistic set
`ss01` (`ss02` in MonoLisa 2), which turns MonoLisa Italic into its script forms. Pillow can only apply
OpenType features and kerning when it is built with libraqm; without it, Pillow
silently switches to its BASIC layout engine and the card renders unkerned and
without swashes — the response stays a valid 200 PNG, so nothing else signals
the degradation.

Two guards keep that visible:

- `api/Dockerfile` fails the build when the installed Pillow lacks libraqm.
- The API logs the capability at startup (`Text shaping (libraqm): available`,
  or an error line when it is missing), and `core.images` logs a warning the
  first time a feature run is dropped.

To check an environment yourself, run:

```bash
uv run python -c "from PIL import features; print(features.check('raqm'))"
```

## Robots.txt

### Frontend (anyplot.ai)

Static file at `app/public/robots.txt`. It carries the full policy, the content
signals included, so it holds regardless of what Cloudflare does or does not
prepend (see [AI crawler policy](#ai-crawler-policy)):

One group, the wildcard that allows everyone. The retrieval-yes / training-no
split this section used to describe is gone — the policy is open to every
operator, so the named allow-groups it needed became redundant with
`User-agent: *`. The `Bytespider` group, which declined that crawler on
bandwidth grounds, went on 2026-11-09 with its Cloudflare block, when the owner
decided that every crawler is welcome. The group reads as follows; the rest of
the file is comments and the `Sitemap:` line:

```txt
User-agent: *
Content-Signal: search=yes,ai-input=yes,ai-train=yes
Disallow: /debug
Disallow: /interactive
Allow: /
```

The file opens with two terse comment lines naming `llms.txt` and the OpenAPI
spec, and closes with a fuller block beside `Sitemap:` that also names
`llms-full.txt` — see [Discoverability for assistants](#discoverability-for-assistants)
for why a guide that nothing points to is findable only by guessing.

Four properties of that file are deliberate and should survive any cleanup. The
second and third bind again as soon as a named group returns:

- The `Content-Signal` line carries exactly the three
  [contentsignals.org](https://contentsignals.org) tokens — `search`,
  `ai-input`, `ai-train` — and nothing else. A `use=reference` token used to
  ride along; it is not a signal, and a strict parser may discard the whole
  line over an unknown token, taking the three real ones with it (dropped
  2026-08-28, after kurrentschrift verified the vocabulary).
- The `Content-Signal` line is repeated in **every** group. A crawler reads only
  the group that matches it, so a signal declared once under `User-agent: *`
  never reaches a named agent.
- A named group comes **before** the wildcard. A spec-compliant crawler picks
  the most specific match regardless of order, but simpler parsers take the
  first match and would read `Allow: /` and stop.
- Inside each group, `Disallow:` comes **before** `Allow: /` — same reason: with
  the broad allow first, a first-match parser (Python's `urllib.robotparser`,
  for one) hands out `/debug` and `/interactive`.

### Backend (api.anyplot.ai)

Dynamic endpoint at `GET /robots.txt`:

```txt
# api.anyplot.ai — the open read API of anyplot.ai (JSON, no auth).
# Machine guide with every retrieval recipe and full example URLs:
# https://anyplot.ai/llms.txt — catalogue index: https://anyplot.ai/llms-full.txt
# OpenAPI: https://api.anyplot.ai/openapi.json — MCP: https://api.anyplot.ai/mcp/
User-agent: *
Content-Signal: search=yes,ai-input=yes,ai-train=yes
Disallow: /debug
Disallow: /proxy
Allow: /
```

The read API is deliberately open. The earlier blanket `Disallow: /` (with
only `/og/` excepted) told every robots-compliant AI assistant that the REST
endpoints, `/openapi.json` and the MCP transport were off-limits — on the very
host `llms.txt` advertises as the machine interface to the catalogue
(AI-access audit 2026-08-19). Only `/debug` (internal diagnostics) and
`/proxy` (a parameterised fetch proxy) stay excluded. `Disallow` lines come
before the `Allow: /` catch-all for the first-match parsers described above.
The comment head names the guide because this is the host an agent may reach
first — through the README, a citation, a search result — and the
`Content-Signal` line states the site's one policy on every host it covers.

The API host also answers `GET /llms.txt` with a `302` to
`https://anyplot.ai/llms.txt`: agents guess the convention on the host the
README and both robots.txt files name, and a redirect beats a 404 and beats a
served copy that would drift.

### AI crawler policy

**Decision (2026-08-18, supersedes issue #9633):** everything is open. Retrieval,
citation, search indexing and model training are permitted for every operator.

Three questions, three places: what a crawler receives is the `$is_bot` map in
[Bot detection](#bot-detection); whether it may fetch is robots.txt plus
Cloudflare, below; how much it reads, and whether Cloudflare verified it, is in
[Machine readers](machine-readers.md).

The previous policy drew a retrieval-yes / training-no line and expressed the
training half as a reservation of rights under Article 4 of EU Directive
2019/790. That line was never coherent here: the catalogue is MIT-licensed and
published to be reused, so declining a training crawler protected nothing the
licence had not already given away, while costing reach.

It also had a concrete, unintended consequence. Google offers a single token,
`Google-Extended`, that governs Gemini **grounding and training together** —
there is no finer control, verified against Google's crawler documentation. The
old policy declined it as if it were a training-only token, which kept anyplot
out of Gemini's answers entirely. `Applebot-Extended` genuinely *is*
training-only (retrieval and Siri answers ride on `Applebot`), so declining it
was correct under the old policy and is simply no longer wanted under this one.

| Group | Agents | Policy |
|---|---|---|
| Everything | search engines, AI assistants, their index and training crawlers, social and link previews | allowed |
| App internals | `/debug`, `/interactive` for all agents | declined |

Until 2026-11-09 `Bytespider` was the one exception, an operational one: it is
documented as ignoring robots.txt and crawling far more aggressively than this
catalogue can justify serving, so a robots group declined it and Cloudflare
blocked it. Both went when the owner decided that every crawler is welcome.
Blocking returns only on evidence from the request logs.

#### Cloudflare is the enforcement layer

The edge can be stricter than this file and answers blocked agents with `HTTP
403` regardless of what is written here — so **a permission granted in
`robots.txt` that the dashboard still blocks is a published lie**. Keep the two
in step.

The dashboard (zone `anyplot.ai` → **AI Crawl Control** → Security) was
brought in line with the open policy on 2026-08-18. On 2026-11-09 its block
rule was first narrowed to the two ByteDance crawlers and then deleted, when
the owner decided that every crawler is welcome. State after that change:

| State | Agents |
|---|---|
| Blocked at the edge | none; blocking returns only on evidence from the request logs |
| Passing | everyone, including `Bytespider`, `TikTok Spider`, `Anchor Browser`, `Novellum AI Crawl`, and `Timpibot`, which were blocked until 2026-11-09 |

The `Bytespider` group in `robots.txt`, which the edge no longer enforced, went
in #12868. The zone's other security rules, and the principle that no rule
hard-blocks traffic that could be a human, are in
[`infra/cloudflare/README.md`](../../infra/cloudflare/README.md#security-rules-pro-since-2026-11-09).

Cloudflare is **not** prepending a managed robots.txt block: the live file is
byte-identical to this repo's, and since 2026-11-09 the edge blocks no crawler.
That was different at the 2026-07-25 measurement, so re-check rather than
assume.

A crawler that nobody blocks can still be challenged. nginx fetches the
prerendered pages, `sitemap.xml`, and `llms-full.txt` from `api.anyplot.ai`
through the edge, with the crawler's user agent but from a Google address, and
until 2026-12-21 the managed rules took that hop for a forged crawler when the
user agent was Yandex's or, on the prerendered pages at least, Baidu's. These
paths are exempt now; the measurement and the rule are under
[Managed rules (WAF)](../../infra/cloudflare/README.md#managed-rules-waf).

`bot-serving-check` deliberately asks the Cloud Run origin, so it never sees a
rule on `anyplot.ai` itself; drift there has to be checked by hand. It does see
a rule that stops nginx's hop to `api.anyplot.ai`, and it takes that hop as
Yandex and Baidu too.

Verify afterwards:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -A "Mozilla/5.0 (compatible; GPTBot/1.4; +https://openai.com/gptbot)" https://anyplot.ai/   # expect 200 once unblocked
curl -s -o /dev/null -w '%{http_code}\n' -A "Mozilla/5.0 (compatible; Bytespider)" https://anyplot.ai/                              # expect 200: no edge block since 2026-11-09
curl -sA "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)" https://anyplot.ai/scatter-basic | grep -o '<title>[^<]*</title>'   # per-route title, not the SPA shell
```

The last command is the part this repo owns: `app/nginx.conf` maps the AI UAs
onto the seo-proxy path, and `.github/workflows/bot-serving-check.yml` guards it
daily against the Cloud Run origin. That covers the nginx map and its hop to the
API, whatever the zone's policy for `anyplot.ai` is.

## IndexNow

[IndexNow](https://www.indexnow.org/) is the free, open push protocol shared by
Bing, Yandex, Seznam, Naver and Yep: instead of waiting for a crawl, the site
posts the URLs that changed. Google does not take part and keeps reading the
sitemap. Three pieces, kept in sync when the key is rotated:

| Piece | Where | Purpose |
|-------|-------|---------|
| Key file | `app/public/<key>.txt` (served by nginx to every client, bots included — an explicit `location =` like `robots.txt`) | Proves the submitter controls `anyplot.ai`; the engines fetch it on every submission. The key is public by design. |
| Submission workflow | `.github/workflows/indexnow-submit.yml` | On every push to `main` that touches `plots/`, maps the diff to page URLs (`/{spec}` and `/{spec}/{language}/{library}`; a changed specification covers the hub and all of its implementation pages) and POSTs them to `https://api.indexnow.org/indexnow`, 10,000 per request. Only a metadata `.yaml` makes an implementation page, and an implementation file counts only beside one, so a placeholder such as `.gitkeep` never becomes a URL. A deleted implementation is submitted too — the protocol means "this URL changed". A push that changes the workflow file itself, one carrying more than one commit, or one that bumps `TEMPLATE_LAST_CHANGED` (see below) submits the full list instead of a diff. |
| Manual full load | `gh workflow run indexnow-submit.yml -f scope=sitemap` | Submits every page the checkout holds — the static pages, each spec hub and each implementation page — built from the repository, not fetched from the live sitemap; used once at rollout and after a long outage of the workflow. |

The engines answer `200` or `202` for an accepted batch; `4xx` means a key or
payload problem and fails the run so it is visible. One `4xx` is transient by
nature: after a rollout or a key rotation IndexNow verifies the key file
asynchronously and answers `403 SiteVerificationNotCompleted` for a while, so
the workflow retries that case once a minute until a ten-minute deadline has
passed (elapsed time, so slow responses cannot stretch it) and then fails — a
`changed` run must not report success without its URLs accepted, because later
pushes submit only their own diffs. Bing Webmaster Tools shows
the received submissions under *IndexNow*.

A template change reaches the IndexNow engines too. Bumping
`TEMPLATE_LAST_CHANGED` in `api/routers/seo.py` claims that every bot-facing
page changed (see
[`lastmod` describes the page, not the row](#lastmod-describes-the-page-not-the-row)).
Google learns of it from the sitemap's `lastmod`; the IndexNow engines never
read that. So `api/routers/seo.py` is in the workflow's `push.paths`, and a push
whose diff adds or removes a line starting with `TEMPLATE_LAST_CHANGED`
submits the full list. Any other change to that file submits nothing. Before
this rule, the retitling of all 5,172 spec pages in #11844 had to be submitted
by hand.

## Discoverability for assistants

Two session protocols of external assistants against the sister project
kurrentschrift (2026-08-28) showed the machine-facing chain failing at its
first link: an assistant's fetch tool often allows only URLs that **already
appeared verbatim in fetched content or a search result**. A URL the assistant
composes itself, a path elided with `…` in a README, a relative link, or the
bare `/llms.txt` convention are not enough — and the API host is in no search
index. So the guide and one complete, callable example per surface stand
wherever an agent actually reads, ranked by reach:

1. **The SPA shell** (`app/index.html`), served on every route to every client
   the nginx map does not recognise: a `<link rel="alternate" type="text/plain"
   href="/llms.txt">` in the head and a `<noscript>` block with the **absolute**
   URLs of `llms.txt`, `llms-full.txt`, one implementation's code endpoint
   (`https://api.anyplot.ai/specs/bar-error/seaborn/code`, with the note that
   spec id and library id are free parameters), one render PNG, `openapi.json`
   and the MCP endpoint. Invisible in the rendered app; a JS-off human gets a
   useful paragraph. Hidden indexable text beyond `<noscript>` was rejected
   (cloaking risk).
2. **Guessed paths resolve**: `/.well-known/llms.txt` on the site answers `302
   /llms.txt` (nginx; it used to soft-404 with the SPA shell), and `/llms.txt`
   on the API host redirects to the site file (`api/routers/seo.py`).
3. **Both `robots.txt` files name the guide** — two terse lines at the very top
   of the site file for readers that only take the file head seriously, a
   fuller block beside `Sitemap:`, and the API host's comment head.
4. **Every bot page links the guide** as a full URL in its footer nav, and every
   implementation page spells out its own code URL in prose and carries a
   visible `<pre><code class="language-json">` retrieval record (page, hub,
   `code_json`, `spec_json`, renders, interactive versions, quality score)
   beside the JSON-LD — the HTML-to-Markdown converters assistants read pages
   through drop `<script>` and keep `<pre>`.

The nginx `$is_bot` map, the `AI_AGENTS` taxonomy and the robots.txt file
shape are shared verbatim with kurrentschrift (owner decision 2026-08-28): a
change on one site is copied to the other in the same session.

Guards: `app/src/routes/seoCoverage.test.ts` pins llms.txt ↔ route registry ↔
robots.txt ↔ shell (including the example pair, which must be the same in the
guide and the shell); `tests/unit/api/test_routers.py` pins the API host's
robots.txt, the `/llms.txt` redirect, the nav links and the implementation
record; `bot-serving-check.yml` probes the `.well-known` redirect daily.

## Sitemap

Dynamic XML sitemap for search engine indexing.

### Endpoint

`GET /sitemap.xml` (proxied from frontend nginx to backend)

### Structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://anyplot.ai/</loc></url>
  <url><loc>https://anyplot.ai/plots</loc></url>
  <url><loc>https://anyplot.ai/specs</loc></url>
  <url><loc>https://anyplot.ai/legal</loc></url>
  <!-- For each spec with implementations: -->
  <url><loc>https://anyplot.ai/{spec_id}</loc></url>
  <url><loc>https://anyplot.ai/{spec_id}/{language}/{library}</loc></url>
  <!-- ... -->
</urlset>
```

The `/{spec_id}/{language}` tier is intentionally **not** listed: language
filtering is served as `/{spec_id}?language={language}` (the hub with a filter
query param, same canonical as the unfiltered hub), so listing it would create
duplicate-content entries for Google.

### `lastmod` describes the page, not the row

`lastmod` is the later of the record's own `updated` date — `spec.updated` for a
hub URL, `impl.updated` for an implementation URL — and `TEMPLATE_LAST_CHANGED`
in `api/routers/seo.py`. The two drift apart, and the
drift matters: on 2026-08-18 every implementation page gained the real render,
both themes, the interactive version and a rewritten meta description, while no
`updated` column moved. The sitemap accordingly told Google nothing had changed
— and Google, which had last fetched some of those pages three weeks earlier,
had no reason to come back and see any of it.

The last bump, to 2026-09-26, came with the titles, lead paragraphs and
`primaryImageOfPage` described in
[Titles, headings, and snippets](#titles-headings-and-snippets). It also covers
the library-first meta descriptions of 2026-09-02, which shipped without a bump:
three weeks later Google was still showing the older snippet.

Bump `TEMPLATE_LAST_CHANGED` **only** when the rendered page genuinely changes
for every URL. It asserts to search engines that ~5,200 pages changed at once;
making that claim casually is how a site teaches Google to ignore its `lastmod`
altogether.

A sitemap resubmission in Search Console pairs with the bump — the file is only
re-read every few days on its own. The IndexNow engines need no manual step:
the bump's push to `main` submits the full list (see [IndexNow](#indexnow)).

### Included URLs

1. Home page (`/`)
2. Plots page (`/plots`)
3. Legal page (`/legal`)
4. Spec overview pages (`/{spec_id}`) — only if spec has implementations
5. Implementation pages (`/{spec_id}/{language}/{library}`) — all implementations

### nginx proxy

```nginx
location = /sitemap.xml {
    proxy_pass https://api.anyplot.ai/sitemap.xml;
}
```

## Search Console API access

Search Console holds data that no crawl of the site can reproduce: what people actually searched
for, which URLs Google indexed, and when it last crawled them. Without it the `seo-auditor` in
`/audit` falls back to `structural-only` mode. Credentials are per-machine, so set this up once
on every machine you audit from.

### Property and account

The property is a domain property, `sc-domain:anyplot.ai`. Access is tied to the Google account
that owns it — not to a service account, and not to the repository. Keep the machine-specific
values in `.env`, which is gitignored:

```bash
SEARCH_CONSOLE_PROPERTY=sc-domain:anyplot.ai
SEARCH_CONSOLE_ACCOUNT=owner@example.com
```

The same account also owns `sc-domain:pyplots.ai`, the site's former domain. Keep that property:
it carries the crawl and redirect history of the migration to `anyplot.ai`.

### Set up credentials

1. Enable the API on the GCP project. This is already done for `anyplot` and only needs
   repeating for a new project:

   ```bash
   gcloud services enable searchconsole.googleapis.com --project=anyplot
   ```

2. Authenticate with Application Default Credentials. The Search Console API needs the
   `webmasters.readonly` scope, and ADC is the only credential on this machine that can carry
   it:

   ```bash
   gcloud auth application-default login \
     --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/webmasters.readonly
   gcloud auth application-default set-quota-project anyplot
   ```

   Always keep `cloud-platform` in the scope list. The login overwrites ADC, and dropping the
   scope locks this machine's other Google clients (Cloud SQL, GCS) out.

3. Verify that the property comes back, using the snippet below.

The verification snippet is deliberately unindented: pasted with leading whitespace, the
heredoc terminator stops closing the block and Python rejects the indented program.

```bash
uv run --with google-auth --with requests python - <<'PY'
import google.auth
from google.auth.transport.requests import AuthorizedSession

creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
resp = AuthorizedSession(creds).get("https://www.googleapis.com/webmasters/v3/sites")
print(resp.status_code, resp.text[:400])
PY
```

You want HTTP 200 and `sc-domain:anyplot.ai` with `permissionLevel: siteOwner` in the list.

### Two traps that cost a session

**`gcloud auth print-access-token` returns the wrong token.** It mints a token for the gcloud CLI
credential, whose scope set is fixed (`cloud-platform`, `compute`, `sqlservice.login`) and can
never include `webmasters.readonly`. Every Search Console call made with it fails, which is why
audits before 2026-08-18 all reported `structural-only`. Read the token from ADC instead — either
`google.auth.default()` in a script, or `gcloud auth application-default print-access-token`.

**The localhost callback flow may never complete.** On some machines — WSL2 in particular — the
default browser flow dies within seconds with `(missing_code) Missing code parameter in
response`, because a port probe or a browser prefetch reaches `127.0.0.1:8085` before you finish
the consent screen, and gcloud aborts on the first request without a `code` parameter. Retrying
does not help. Use `--no-launch-browser` instead and paste the `4/0A…` code that Google displays;
that code is single-use and PKCE-bound to the waiting process. When you run the login
non-interactively, hold its stdin open (for example with `tail -f` on a file you append the code
to), otherwise gcloud crashes with `EOFError` before you can answer the prompt.

### What the API cannot answer

Search Analytics (queries, pages, dates — without the UI's 1000-row cap), the `sitemaps`
endpoint, and per-URL `urlInspection/index:inspect` (2000 calls per day) are all available. The
**page indexing report buckets** — "Crawled – currently not indexed", "Discovered – currently not
indexed", "Duplicate without user-selected canonical" — have no API at all. Those numbers only
come from a CSV export in the Search Console UI, so ask for one when the question is about
indexing coverage rather than about ranking.

## Testing

### Test bot detection locally

```bash
# Simulate Twitter bot
curl -H "User-Agent: Twitterbot/1.0" https://anyplot.ai/scatter-basic

# Should return HTML with og:tags, not React SPA
```

### Test OG images

```bash
# Single implementation
curl -o test.png https://api.anyplot.ai/og/scatter-basic/matplotlib.png

# Collage
curl -o test.png https://api.anyplot.ai/og/scatter-basic.png
```

### Validate with social media debuggers

- **LinkedIn**: https://www.linkedin.com/post-inspector/

## Files

| File | Purpose |
|------|---------|
| `app/nginx.conf` | Bot detection, SPA routing, sitemap proxy, `.well-known/llms.txt` redirect |
| `app/public/robots.txt` | Frontend robots.txt (content signals, AI crawler policy, blocks /debug, names the machine guide) |
| `app/public/llms.txt` | Agent-facing site summary; served directly, never via the seo-proxy |
| `app/index.html` | SPA shell; its head link and `<noscript>` block are the machine fallback for unmapped agents |
| `app/src/routes/seoCoverage.test.ts` | Drift guard: llms.txt ↔ route registry ↔ robots.txt ↔ shell |
| `api/routers/seo.py` | SEO proxy endpoints, robots.txt, `/llms.txt` redirect, sitemap generation |
| `api/routers/og_images.py` | Branded og:image endpoints |
| `core/images.py` | Image processing, branding functions |
| `.github/workflows/bot-serving-check.yml` | Daily synthetic check of the bot → seo-proxy path |

## Multi-language URL strategy

Spec URLs are organised so the spec slug is the top-level identifier and the
language sits between spec and library. This keeps the spec — the actual SEO
entity — at the URL root and lets us add Julia, R, and MATLAB without touching
existing Python URLs.

### URL structure

| URL | Purpose | canonical |
|-----|---------|-----------|
| `/` | Landing | self |
| `/{spec_id}` | Cross-language hub — lists every implementation across all languages | self |
| `/{spec_id}?language={language}` | Hub filtered to one language (client-side filter) | `/{spec_id}` (without query) |
| `/{spec_id}/{language}/{library}` | Implementation detail — preview ↔ interactive toggle | self |
| `/{spec_id}/{language}/{library}?view=interactive` | Same page, interactive iframe pre-selected | base URL without query |
| `/plots`, `/specs`, `/libraries`, `/palette`, `/about`, `/legal`, `/mcp`, `/stats` | Static pages | self |

There is intentionally no canonical `/{spec_id}/{language}` URL. Language
filtering is served via a `?language=` query param on the hub, and the hub's
canonical tag omits the query — so the hub and its language-filtered variants
all consolidate on the same canonical URL. Legacy links to
`/{spec_id}/{language}` redirect to `/{spec_id}?language={language}` (SPA
client-side redirect via `app/src/routes/index.tsx`; bots get a 301 from
`/seo-proxy/{spec_id}/{language}` to the public `/{spec_id}` — never to a
`/seo-proxy/` path, which nginx would prefix again into a redirect loop).

The interactive view follows the same pattern: `?view=interactive` is a
deep-link parameter only; the canonical tag always points at the base URL
without the query string.

### Reserved spec slugs

Spec IDs are top-level path segments, so they must not collide with reserved
routes. The blocklist is enforced at runtime in `app/src/routes/paths.ts`
(`RESERVED_TOP_LEVEL`) and at spec creation time in `.github/workflows/spec-create.yml`:

```
plots, specs, libraries, palette, about, legal, mcp, stats, debug,
sitemap.xml, robots.txt
```

### Legacy URLs

There is no legacy redirect layer. Old `/python/{spec_id}[/{library}]` and
`/python/interactive/{spec_id}/{library}` URLs return the SPA's NotFoundPage
(catch-all `*` route) and emit a 404 on bot requests via `/seo-proxy`. The
sitemap stops listing those URLs, and Google removes them on next crawl.

### Marketing subdomain

`python.anyplot.ai` is served by a dedicated nginx server block
(`app/nginx.conf`) that proxies bot requests to the main-domain hub / detail
proxies:

| Subdomain URL | Internal rewrite | Canonical (in HTML) |
|---|---|---|
| `python.anyplot.ai/{spec_id}` | `/seo-proxy/{spec_id}` | `https://anyplot.ai/{spec_id}` |
| `python.anyplot.ai/{spec_id}/{library}` | `/seo-proxy/{spec_id}/python/{library}` | `https://anyplot.ai/{spec_id}/python/{library}` |

The user keeps the marketing-friendly hostname; Google sees a canonical on the
main-domain hub so authority and ranking signals stay consolidated on a single
URL. Human visitors: the SPA may detect
`window.location.hostname === 'python.anyplot.ai'` and append
`?language=python` on spec routes so the grid renders filtered without
changing the canonical.

### Path utility

Frontend URL generation is centralized in `app/src/routes/paths.ts`:
- `specPath(specId, language?, library?)` — builds the three-tier URL based on
  which arguments are provided.
- `specIdFromPath(pathname)` — extracts the spec ID from a path.
- `RESERVED_TOP_LEVEL` — Set of slugs that cannot be used as spec IDs.

### Adding a new language

When adding Julia, R, or MATLAB:

1. Set `Library.language = "julia"` (etc.) on each library row.
2. Implementations automatically appear under
   `/{spec_id}/julia/{library_id}`; sitemap and OG image routes pick them up.
3. The cross-language hub `/{spec_id}` lists the new language's
   implementations alongside Python's — no per-spec migration needed.
4. Users can filter the hub to a single language via `/{spec_id}?language=julia`
   (no new canonical URL is created; the filter is UX-only).
5. Optionally add a `julia.anyplot.ai` server block mirroring the Python one.

## Security

- All user input (spec_id, library) is HTML-escaped before rendering
- XSS prevention via `html.escape()` for all dynamic content
- og:image URLs use `html.escape(url, quote=True)` to prevent attribute injection
