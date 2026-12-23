# Style Guide

```
❯ anyplot.ai — design system
─────────────────────────────
brand · frontend · plots — one reference for every adjustment
```

The complete design system for **anyplot.ai** — brand identity, frontend visual language, and plot color system in one document. Use this for any frontend adjustment, content tone decision, or plot styling choice.

The guiding principle throughout: **the website is the neutral frame; the plots are the content.** Every design choice should make room for the data visualizations to do the work — and every interaction should feel native to someone who lives in a terminal or code editor.

**Scope:** this guide governs the product — the anyplot.ai website, UI copy, marketing surfaces, and brand voice. Repository prose (`docs/`, `README.md`, `agentic/docs/`, `CHANGELOG.md` entries, PR and issue text) follows the [Google developer documentation style guide](https://developers.google.com/style) instead, as anchored in the `write-docs` skill. Where the two overlap, product surfaces follow this guide (lowercase labels, spaced em-dashes, mono voice); repository docs follow Google style (sentence-case headings, second person, numbered procedures).

---

## 1. TL;DR

anyplot.ai is a considered reference work styled like a code editor over a paper magazine. Three layers, each with a clear role:

| Layer | Role | Anchor |
|-------|------|--------|
| **Brand** | Identity, voice, logo, tone of communication | Lowercase default; `any.plot()` wordmark with green dot |
| **Frontend** | Website visual language: typography, layout, components | Editorial-scientific paper × terminal/code-editor overlay |
| **Plots** | Color palette for every visualization across every catalogue library, in Python, R (ggplot2), Julia (Makie), and JavaScript | imprint 8-color categorical, brand `#009E73` first |

**Aesthetic direction:** `arXiv paper` × `tmux/lazygit` rather than `SaaS dashboard` or `AI startup`. The reader should feel they're browsing a curated journal that happens to live inside a terminal — section headers carry shell prompts (`❯`, `$`, `~/plots/`), hero text types itself with a blinking cursor, action buttons read as method calls (`.copy()`, `.open()`, `.download()`).

**Color discipline:** `#009E73` (brand green) appears only in small, deliberate moments — logo dot, italic accents, hover states, active navigation, terminal cursor. Everything else is warm grayscale, so when a chart appears its colors land with full impact.

**Pipeline transparency:** AI is part of the story, not a hidden production detail. Plot ideas come in as GitHub issues; AI drafts the spec, generates code for every library, and reviews each implementation. I approve new specs and tune the rules when something repeatedly fails. Below the review's bar, AI repairs the defects the review named and the plot is reviewed again; when a better example pattern emerges, I update the spec and regenerate its libraries. Communicated openly in copy and methodology pages.

---

## 2. Design Principles

### 2.1 Visual principles (frontend)

**1. Reserve color for moments that earn it.** The imprint palette has eight categorical colours. If the website itself uses them liberally — brightly colored buttons, banners, hero backgrounds — the actual plots lose their visual punch. We treat the palette as **precious**: the brand green appears in maybe five to ten places on a given page (logo, one italic headline accent, terminal cursor, primary CTA hover, active nav indicator, a handful of link underlines). Everything else is one of the eight gray tones.

**2. Warmth over clinical.** Pure `#FFFFFF` backgrounds make palette colors look harsh and the layout feel like a banking app. We use a warm off-white (`#F5F3EC`) as the base, with slightly lighter surfaces (`#FAF8F1`) for cards. This gives the page a paper-like quality and makes the saturated plot colors look **intentional** rather than loud. Dark mode mirrors this: `#121210` rather than pure black, with a subtle warm undertone.

**3. Code is the native register.** Section headers carry shell prompts (`❯ libraries`, `$ plots`, `~/anyplot/`), action buttons read as method calls (`.copy()`, `.open()`, `.download()`), the hero headline types itself with a blinking cursor. The site speaks the dialect of its visitors. This is not skinning — it's the framing device. Removing the editorial paper underneath would over-tip into "developer toy"; removing the terminal layer would feel sterile and product-marketing-y. The two layers depend on each other.

**4. One typeface, two voices.** The entire site is set in **MonoLisa Code** — body, UI, navigation, prompts, buttons, logo, display headlines, everything. The editorial accent is not a second font but MonoLisa's **italic + `ss01` stylistic set** (the script variant), enabled globally via `font-feature-settings: "ss01"`. Whenever text is set in `font-style: italic`, it renders as a flowing script that carries the emotional/editorial register while staying on the monospace grid.

- **Roman (upright MonoLisa Code)** — default for all prose, labels, navigation, buttons, code, logo. Bold weights (700) for display sizes.
- **Script (italic MonoLisa Code + ss01)** — accents only: hero sub-headlines (`— any library.`), section titles (`libraries`, `specs`), taglines (`steal like an artist.`), emphasized words (`<em>your</em>`). Reserve for semantic emphasis, not decoration.

This is a stricter system than the typical 3-font stack and depends on MonoLisa's breadth (all weights 100–900, italic with ss01) rather than bringing in a separate serif. The trade-off: no Fraunces editorial warmth; in exchange, a single coherent voice. MonoLisa 3 ships a proportional sibling, **MonoLisa Text**; it is registered (`--text`) for experiments but not part of the system until a decision says where it belongs.

**5. Generous vertical rhythm.** Section padding is 80px vertical on desktop. Hero sections get 80–100px. Cards have 24–28px internal padding. The layout should feel **unhurried**, like a journal you read cover to cover rather than a dashboard you scan.

**6. Self-evident, not explained.** Buttons should not need labels saying "click here to copy" — they say `.copy()` and that is enough. Icons may exist but are secondary; the primary affordance is text in mono that reads like code. If a coder would understand `df.head()` without help, they will understand `.preview()` on a plot card. Explanation prose belongs in docs, not on the page chrome.

**7. Details reward attention.** Small touches that reward a user who looks closely: the cursor blinks in the hero, the logo dot pulses subtly in the hero-plot legend, active navigation items have a small green dot prefix, the palette strip at the bottom expands the hovered color and contracts the rest, code blocks have `● ● ●` macOS-style header dots in 10% opacity, the side plot stacks scroll lazily on ultrawide. None essential to function — they signal "this was made with care."

### 2.2 Verbal principles (voice)

The brand voice is:

1. **Precise** — we say exactly what we mean, with the right technical terminology
2. **Understated** — we let the work speak; we don't overhype
3. **Curious** — we share interesting details and reasoning, not just conclusions
4. **Respectful of the reader** — we assume technical literacy without being condescending
5. **Slightly playful** — the occasional small joke, mostly structural (the method-call logo, the `import anyplot as ap` alias, comments-as-prose)
6. **Code-native** — when in doubt, write it as code. Pipelines as arrows (`spec → code → review`), state as flags, errors as stderr lines. Prose only where prose actually helps.
7. **AI-honest** — AI generates the code and runs the reviews. We say so plainly. We don't hype it ("AI-powered"), and we don't hide it ("magically generated").

Tone attributes we avoid:
- **Sales-y** — no "unlock", "supercharge", "revolutionary", "game-changing"
- **Corporate** — no "solutions", "leverage", "empower", "synergies"
- **Breathless** — no excessive exclamation marks, no "literally" or "amazing"
- **AI-hype** — no "powered by AI", "intelligent", "smart" — but we *do* describe what the AI actually does
- **Emoji-heavy** — avoid emojis in documentation and formal writing

---

## 3. Brand Identity

### 3.1 Name & Pronunciation

**anyplot.ai** carries three ideas:

- **"any"** — library-agnostic. Not "py" because the project's long-term vision extends beyond one language.
- **"plot"** — the core object. We're not abstracting away the plot; we're cataloguing it.
- **".ai"** — the modern TLD, inherited from `pyplots.ai`. Signals "contemporary technical project" without claiming AI-generated content.

**Pronunciation:** "any-plot dot AI" — three distinct words, not "any-plottie". The dot is pronounced because the domain structure matters.

Alternative casual forms:
- "anyplot" (when domain isn't needed)
- "ap" (in code: `import anyplot as ap`)

**Relationship to pyplots.ai:** `pyplots.ai` is the predecessor. The rebrand is communicated as evolution, not replacement: "anyplot.ai is the next chapter of pyplots.ai — broader in scope (beyond Python), broader in language (beyond English), and anchored in a colourblind-safe palette that travels across every library."

### 3.2 Logo

The logo is typographic, rendered in MonoLisa Bold:

```
any.plot()
```

Specifically:

- `any` in `--ink` (near-black on light, near-white on dark)
- `.` in `--imprint-green` (`#009E73`), scaled to 145% with 2–3px horizontal margin
- `plot` in `--ink`
- `()` in `--ink` at 45% opacity, normal weight (not bold)

The `.` is the single most important brand element. It is:

- The method-call operator, signaling "this is code"
- A data point, the atomic unit of a plot
- The color anchor (the one place brand green always appears)

All three readings are intentional.

**Geometry:**

```
letter-spacing: -0.02em  (slight negative tracking for density)
font-weight:    700 (bold) for letters, 400 (regular) for parens
```

**Sizes:**

| Context           | Size       | Notes                           |
|-------------------|-----------|---------------------------------|
| Favicon / app icon| 16–64px   | Reduce to `ap` over the green square — the dot, moved below the `a` so both letters keep their full size. Outlined paths, generated by `scripts/generate_favicon.py` |
| Top-nav           | 18–22px   | Standard use                    |
| Hero section      | 40–64px   | Occasional, paired with headline|
| Large display     | 80–96px+  | Landing hero, posters           |

**Color variants:**

- **On light background**: ink-dark letters, green dot — default
- **On dark background**: ink-light letters, green dot stays the same
- **On brand green background**: do not use — too little contrast. Use monochrome white version instead.
- **Monochrome**: all letters in `--ink`, dot also in `--ink`. Used in print, fax-friendly contexts, and the occasional t-shirt.

**What the logo is not:** not an illustration, icon, or mascot. We don't have a plot-graph silhouette, a Python-snake variant, or an anthropomorphic data point. The typographic wordmark is the entire brand mark. Resist the urge to add visual flourishes.

**Clear space:** maintain at least `1em` (one letter-height) around the wordmark on all sides. Inside the clear space, no other text, graphics, or UI elements may appear.

### 3.3 Taglines

**Canonical hero block:**

```
any.plot() — any library.

get inspired.
grab the code.
make it yours.
```

The first line (`any.plot() — any library.`) is the wordmark + product proposition in one breath. The three lines below are the user journey, in the imperative, in lowercase, each one standalone. Together they describe exactly what the site is for: discovery → copy → adaptation. Use this hero block on:

- Landing page hero (full block, with terminal box framing and blinking cursor on the last line)
- Meta description (compress to: `any library. get inspired. grab the code. make it yours.`)
- README headline (full block, in a code fence)
- OG card (line 1 in serif, lines 3–5 in mono)

**Short forms:**

- **"any library."** — when only one phrase fits (browser tab title suffix, social bio one-liner)
- **"get inspired. grab the code. make it yours."** — when the wordmark is already shown nearby (e.g., footer subtitle below the logo)

**Alternative taglines for specific contexts:**

- **"a catalogue of scientific plotting"** — editorial framing, when contextualizing the project in academic writing
- **"from anyplot import *"** — code-playful, good for dev-audience posts
- **"plots that everyone can see"** — accessibility-focused, good for technical articles about colourblind safety
- **"the pipeline runs on its own schedule, by rules I set."** — methodology framing, for about/methodology pages

Rotate alternatives as appropriate. The canonical hero block is always the first choice.

**Taglines we explicitly don't use:**

- "the future of data visualization" (overclaim)
- "AI-powered plotting catalogue" (lazy AI-hype framing — say what the AI does, don't sloganize it)
- "plot anything, anywhere, anytime" (cliché, generic)
- "the GitHub of plots" (imitative framing)

### 3.4 Voice & Tone

See §2.2 for the five tone attributes (precise, understated, curious, respectful, slightly playful) and what to avoid.

The site speaks as its single builder, in the first person singular ("I"), not as "we" or "humans". Meta descriptions describe the site in the third person; a crawler copy that mirrors a page keeps the page's voice.

Spelling: British English on the site (colour, catalogue, centre, licence as a noun). Proper names, citations, code and library or API names keep their own spelling (the MIT License, `color=`).

### 3.5 Capitalization & Punctuation

**Default: lowercase.** UI labels, section titles, taglines, button text — all lowercase unless there's a specific reason.

Reasons to use uppercase:

- Proper nouns (library names like `matplotlib` are lowercase because that's how they're written; `GitHub` is uppercase because that's how it's written — follow upstream conventions)
- First word of a sentence in long-form prose
- Proper names of people or places
- Code identifiers that are uppercase in their original context

The lowercase default matches the code-forward aesthetic and keeps the site feeling quiet.

**Punctuation:**

- **Oxford comma**: yes, always (we write for a technical audience that tends to appreciate grammatical clarity)
- **Em-dashes**: used freely for parenthetical asides — like this — with spaces around them (European style)
- **Sentence structure**: prefer short, declarative sentences. Longer sentences are fine when the content demands it.
- **Questions**: rare. We usually state things rather than ask them.

### 3.6 Voice Examples (do / don't)

**Announcing a new library:**

> Do: `plotnine support just landed. 74 new examples using the grammar of graphics.`
>
> Don't: `🎉 Big news! We're excited to announce that plotnine is now fully supported on anyplot.ai! Check out our awesome new collection of 74 examples! 🚀`

**Error message:**

> Do:
> ```
> $ ap.load("ggplot")
> ✗ unknown library: "ggplot"
>   supported: matplotlib, seaborn, plotly, bokeh, altair,
>              plotnine, pygal, lets-plot, ggplot2, makie,
>              chartjs, d3, echarts, highcharts, muix
> ```
>
> Don't: `Oops! Looks like we don't support "ggplot" yet. But don't worry — we're always adding new libraries! 🙂`

**Changelog entry** (format per `CHANGELOG.md`, Keep a Changelog):

> Do:
> ```
> ### Added
> - **altair support.** 74 examples across the catalog (#412).
>
> ### Changed
> - **Palette exports accept `theme="light"|"dark"`** (#418).
> - **seaborn examples now include legends** (was: omitted) (#421).
> ```
>
> Don't: `🎉 v0.4.0 is here! We've been working hard to bring you some amazing new features...`

**GitHub issue response to a feature request:**

> Do: `interesting idea. doesn't fit the catalogue scope right now — anyplot is static examples, this needs interactive features. keeping open for discussion.`
>
> Don't: `Thanks so much for this amazing feature request!! ❤️ We'll definitely consider this for our roadmap!`

**Describing the AI pipeline:**

> Do:
> ```
> // pipeline
> idea    → a github issue
> spec    → ai drafts, I approve
> code    → ai writes     (per library)
> review  → ai scores     (24 criteria)
> fix     → ai repairs    (up to 4 times)
> rules   → I set and change them
> ```
>
> Don't: `Powered by cutting-edge AI to bring you the best plotting examples!`
>
> Don't: `Specs hand-crafted by experts.` — they aren't: plot ideas come in as GitHub issues, AI drafts the spec, and I approve it.

**The pattern:** state the mechanism, name what does what, no breathless framing. When in doubt, format as code — pipelines as arrows, results as `+`/`~`/`-`/`✗`.

**Long-form transformation example:**

> Instead of: `🚀 Supercharge your data viz workflow with AI-powered plot generation! Unlock 1000+ beautifully crafted charts across multiple libraries. Ship faster, iterate smarter, and empower your team to create stunning visualizations!`
>
> Write: `A catalogue of thousands of plotting examples across fifteen libraries in four languages (Python, R, Julia, JavaScript). Plot ideas come in as GitHub issues; AI drafts the spec, generates code for every library, and reviews each implementation. I approve new specs and tune the rules when something repeatedly fails. Every example uses the same colourblind-safe palette, so switching libraries never breaks your colour grammar.`

The second version is shorter, says what's actually happening (ideas come in as GitHub issues; I approve + tune; AI does the drafting/generating/reviewing), and reads as if written by someone who cares about what they're building.

### 3.7 Positioning

**What anyplot is:**

- A **reference catalogue**, like a cookbook or an atlas. You come for specific examples.
- **Library-agnostic**, showing the same chart types across matplotlib, seaborn, plotly, and others.
- **Colourblind-safe by default**. Every example uses the imprint palette. This isn't a feature, it's a baseline.
- **Copyable**. Every example is self-contained, with the full code visible and executable.
- **Curated**. I don't aggregate every plot on the internet — I maintain a considered collection.
- **The pipeline runs on its own schedule, by rules I set.** Plot ideas come in as GitHub issues; AI drafts the spec, generates code for every library, and reviews each implementation. I approve new specs and tune the rules when something repeatedly fails. I don't fix a plot by editing its code: a patch fixes one plot, a fix to the spec or a rule reaches every plot it governs when that plot is next regenerated. The pipeline is documented and visible.

**What anyplot is not:**

- **A plotting library**. anyplot doesn't compete with matplotlib or plotly; it helps you use them better.
- **An AI plot generator the user prompts.** Users browse a curated catalogue: its plots come from specs I approve, and the AI generates them offline. The experimental chat at `/agent` adapts a plot the user picked from that catalogue to their own data; it doesn't invent a plot from a prompt.
- **A dashboard tool**. The catalogue shows static examples. Interactive dashboards are a different product category.
- **A tutorial platform**. The examples assume you know how to run code in your language; they don't teach from zero.
- **A community forum**. Everything happens on GitHub — issues, releases, discussions. There's no separate forum, no signup, no account.

### 3.8 Story Points

Narrative hooks for talking about anyplot — adapt to context, don't recite verbatim:

**The pipeline story:** Plot ideas come in as GitHub issues; AI drafts the spec, generates code for every library, and reviews each implementation. I approve new specs and tune the rules when something repeatedly fails. The pipeline runs on its own schedule, by rules I set. Every night a job regenerates the oldest implementations, and a new version replaces the live one only with no regression, a score at most a point lower and a fix the review can verify; a code conversion for the chat passes on an unchanged picture instead. When a better example pattern emerges, I update the spec and regenerate its libraries. I don't fix a plot by editing its code: a patch fixes one plot, a fix to the spec or a rule reaches every plot it governs when that plot is next regenerated.

**The palette story:** Every plot uses the imprint palette, colourblind-safe and tuned for warm-paper rendering. About 8% of men have some form of colour vision deficiency — most plotting libraries ignore this entirely. I make it the default.

**The library-agnostic story:** The palette travels with you across libraries. Switching tools doesn't mean re-learning your colour grammar.

**The catalogue story:** Thousands of examples across fifteen libraries in four languages, each reproducible and copy-pasteable. No ads. No affiliate links. No "suggested tutorials you might like." Just the plots and the code that made them.

**The origin story:** It started in November 2025 as pyplots.ai, a Python-only catalogue of plotting examples. It grew when I realized people wanted the same examples across different libraries, and the same safe palette everywhere. After a few months on pyplots.ai, I decided to go bigger, and in April 2026 it became anyplot.ai. anyplot is the grown-up version.

**The personal touch:** Built in Visp, a small town in the Swiss Alps. By a data analyst who spent too many hours trying to figure out why the same chart looked different in seaborn than in plotly.

### 3.9 Naming Conventions

**Library:**
- **Package name**: `anyplot` (lowercase, one word)
- **Import convention**: `import anyplot as ap`
- **Sub-modules**: `anyplot.mpl`, `anyplot.plotly`, `anyplot.bokeh`, etc. — one sub-module per supported library
- **Palette**: `anyplot.palette` (the imprint palette — categorical + semantic anchors + cmap helpers).
- **Datasets**: `anyplot.load("penguins")`, `anyplot.load("iris")` — not `load_penguins()`; consistent loader signature

**Domain:**
- **Primary**: `anyplot.ai`
- **Language redirects**: `python.anyplot.ai` → `anyplot.ai/python/`, etc.
- **Documentation**: `docs.anyplot.ai` (planned)

**Examples and identifiers:**
- A **slug** (URL-safe): `matplotlib-scatter-penguins-species`
- A **title** (human-readable): `Scatter plot of penguin species`
- A **library**: one of the supported libraries (Python, R, Julia, or JavaScript)
- **Tags**: chart type, data domain, complexity level

Slugs are the canonical identifier. They're used in URLs, filenames, and `ap.load()` calls.

---

## 4. Color System

### 4.1 The imprint Palette

anyplot's **imprint** palette is a bespoke, colourblind-safe categorical palette tuned for warm-paper rendering. 8 hues in a hybrid sort order plus 3 semantic anchors (amber for warning, theme-adaptive neutral, theme-adaptive muted). It sits in the academic-publishing family — same neighbourhood as Okabe-Ito, Paul Tol "muted", and ColorBrewer Set2 — and was validated against deuteranopia, protanopia, and tritanopia at full simulation severity. Full design rationale: [`palette-variants/v3/decision-rationale.md`](palette-variants/v3/decision-rationale.md).

Why this palette over a one-shot import of Okabe-Ito:

**Closes the hue-coverage gap of the 7-hue Okabe-Ito layout.** With 7 categorical slots you have to choose either lime or cyan, either lavender or rosé. imprint ships all six primary hue families (red / yellow / green / cyan / blue / purple) plus two tertiary tones.

**Stable across backgrounds and CVD modes.** Every hue holds worst-pair ΔE above the 10-point discrimination floor through n=6 under simulated CVD. The semantic-red anchor is deferred to slot 4 so it stays a free named anchor for bad/loss/error roles instead of being burned on slot 2 of every chart.

**Eight is the practical cap.** Research by Ware, Glasbey, and Miller on distinguishable categorical colours converges on 7 ± 2 as the practical limit. imprint stops at 8 — and recommends adding a marker shape or linestyle from n=6 upward.

```python
imprint_palette = [
    "#009E73",  # slot 0 · brand green   ★ always first series
    "#C475FD",  # slot 1 · lavender      — creative / artistic
    "#4467A3",  # slot 2 · blue          — cool / water / info
    "#BD8233",  # slot 3 · ochre         — earth / commodity
    "#AE3030",  # slot 4 · matte red     — semantic anchor: bad / loss / error
    "#2ABCCD",  # slot 5 · cyan          — sky / tech-cool
    "#954477",  # slot 6 · rose          — wellness / health
    "#99B314",  # slot 7 · lime          — growth / nature
]

# Semantic anchors outside the categorical pool — never returned by palette[:n]
ANYPLOT_AMBER   = "#DDCC77"  # warning / caution (fixed hex)
ANYPLOT_NEUTRAL = "#1A1A17"  # totals / baseline / outline — flips to #F0EFE8 on dark theme
ANYPLOT_MUTED   = "#6B6A63"  # other / rest / disabled    — flips to #A8A79F on dark theme
```

**The colours:**

| Slot | Hex        | Name          | Role                                                  |
|------|------------|---------------|-------------------------------------------------------|
| 0    | `#009E73`  | brand green   | Logo dot, first category in any plot, primary CTAs    |
| 1    | `#C475FD`  | lavender      | Second category, creative / artistic                  |
| 2    | `#4467A3`  | blue          | Third category, cool / water / info                   |
| 3    | `#BD8233`  | ochre         | Fourth category, earth / commodity                    |
| 4    | `#AE3030`  | matte red     | Deferred semantic anchor — bad / loss / error         |
| 5    | `#2ABCCD`  | cyan          | Sky / tech-cool                                       |
| 6    | `#954477`  | rose          | Wellness / health                                     |
| 7    | `#99B314`  | lime          | Growth / nature                                       |

**Semantic anchors** (outside the categorical pool — never returned by `palette[:n]`, reached only by name):

| Anchor   | Hex (light → dark)            | Role                                          |
|----------|-------------------------------|-----------------------------------------------|
| amber    | `#DDCC77`                     | warning / caution (single fixed hex)          |
| neutral  | `#1A1A17` → `#F0EFE8`         | totals / baseline / outline (theme-adaptive)  |
| muted    | `#6B6A63` → `#A8A79F`         | other / rest / disabled (theme-adaptive)      |

The neutral pattern follows the semantic-tokens convention used in Apple HIG, Material Design, and GitHub Primer — the categorical hues stay identical across themes so a category keeps its identity; only the structural neutrals flip.

**Order matters.** Slots are picked by the **hybrid-v3** sort: brand green pinned at slot 0; slots 1..3 filled by greedy max-min worst-CVD ΔE constrained to distinct hue families (red / yellow / green / cyan / blue / purple); semantic red deferred past slot 3 so it stays a free anchor; slots 4..7 filled by unconstrained CVD-greedy on the remainder.

```
green → lavender → blue → ochre → matte red → cyan → rose → lime
slot 0  slot 1     slot 2 slot 3  slot 4      slot 5 slot 6 slot 7
```

### 4.2 Surfaces

Plots and content sit inside **surface containers** with consistent styling:

| Surface     | Light          | Dark           | Use                         |
|-------------|----------------|----------------|-----------------------------|
| `bg-page`   | `#F5F3EC`      | `#121210`      | Outer page background       |
| `bg-surface`| `#FAF8F1`      | `#1A1A17`      | Cards, plot containers      |
| `bg-elevated`| `#FFFDF6`     | `#242420`      | Modals, tooltips            |

The warm off-whites (`#F5F3EC` for the page, `#FAF8F1` for its surfaces) are the foundation — pure white would make the saturated palette colors look harsh.

### 4.3 Warm-tinted Grayscale

A warm-tinted grayscale (reddish-brown undertone instead of blue-gray) matches the paper-like background and avoids the "tech blue" feel.

| Token         | Light                       | Dark                          | Role                       |
|---------------|-----------------------------|-------------------------------|----------------------------|
| `--ink`       | `#1A1A17`                   | `#F0EFE8`                     | Primary text               |
| `--ink-soft`  | `#4A4A44`                   | `#B8B7B0`                     | Secondary text             |
| `--ink-muted` | `#6B6A63`                   | `#A8A79F`                     | Tertiary, meta, labels     |
| `--rule`      | `rgba(26,26,23,0.15)`       | `rgba(240,239,232,0.15)`      | Borders, dividers          |

All three text tokens pass **WCAG 2.1 AA contrast** (≥ 4.5:1 for normal text) against both `--bg-page` surfaces:

| Token         | on `--bg-page` light (`#F5F3EC`) | on `--bg-page` dark (`#121210`) |
|---------------|-----------------------------------|----------------------------------|
| `--ink`       | 15.7 : 1 (AAA)                    | 16.3 : 1 (AAA)                   |
| `--ink-soft`  | 8.03 : 1 (AAA)                    | 9.32 : 1 (AAA)                   |
| `--ink-muted` | 4.89 : 1 (AA)                     | 7.76 : 1 (AAA)                   |

Computed on 2026-11-04 with the WCAG 2.1 contrast formula, the one the [WebAIM Contrast Checker](https://webaim.org/resources/contrastchecker/) uses, from the values in `app/src/styles/tokens.css`. Never use imprint palette colours as body-text colors — they are reserved for plot data marks (and a few documented chrome accents like `#009E73` in §4.4).

A tag cloud (the tags on `/stats`, the common weaknesses on `/debug`) shows how often a word occurs by its size, its weight, and the count beside it, never by fading the word: `--ink-soft` at 50% opacity reads 2.4:1 in light and 3.2:1 in dark.

**Status inks.** Words and glyphs that carry a status (a score, an error line, a warning under a field) take one of three inks, the palette's status hues shaded per theme. The last column is the lowest contrast on the three surfaces of §4.2, for light and then for dark:

| Token           | Light     | Dark      | Role                    | Lowest contrast     |
|-----------------|-----------|-----------|-------------------------|---------------------|
| `--ink-success` | `#007A59` | `#009E73` | Success, a high score, and the green words of §4.4, item 11 | 4.82 : 1 · 4.55 : 1 |
| `--ink-warning` | `#7A5C10` | `#DDCC77` | Warning, a middle score | 5.62 : 1 · 9.63 : 1 |
| `--ink-error`   | `#AE3030` | `#E57373` | Error, a low score      | 5.79 : 1 · 5.22 : 1 |

In code, they are `statusInk.success`, `statusInk.warning`, and `statusInk.error` from `src/theme`. ESLint refuses `colors.success`, `colors.warning`, and `colors.error` as a `color`, and `app/src/theme/palette.test.ts` holds every ink of this section at 4.5:1 or more on every surface.

**Stock MUI controls** take both themes from `app/src/theme/palette.ts`: a light and a dark palette in raw hexes, because MUI computes its hover and disabled shades from them. An icon button, a menu row, or a text field is legible in both themes without an `sx` for its color. A disabled control has its own shades only in the dark palette; the light one keeps MUI's faint default.

### 4.4 UI Color Application

There is one brand green, `#009E73`, in both themes. `#007A59` (`colors.primaryDark`, and `--code-comment` and `--ink-success` on the cream page) is a helper shade only: for green text that must reach 4.5:1 on cream, and for hover accents. It is never a second brand color, and never the light theme's green.

`#009E73` (brand green) appears in the UI **only** in these contexts:

1. Logo dot (always)
2. Italic accent words in headlines (e.g., `any library.`)
3. Hero terminal cursor (the blinking `▌` at the end of `make it yours._`)
4. Active navigation item (green dot prefix + underline on hover)
5. Code-style action button hover (`.copy()` → green on hover) and CTA hover (filled background swap)
6. Code block syntax highlighting (comments — italic, signals editorial commentary inside code)
7. Palette strip and any deliberate palette display; the words of the palette page's own controls (`compare ▸`, the picked comparison, the active sort) take `--ink-success` (§4.3)
8. Small status indicators (pulsing dot in plot-card header), and words that say that something succeeded or that put it right (the `reload` after a chat error), in `--ink-success` (§4.3)
9. Terminal prompt glyphs: `$` and `>>>` in the plot-of-the-day terminal, and `>>>` in the agent chat window's status line (§7.9). They always stand beside words, which carry the meaning.
10. The builder's own steps in the pipeline figure of the about page (`I approve`, `I set and change them`), as text in the helper shade `--code-comment` (`#007A59` on cream, `#009E73` on dark), since `#009E73` reads only 3.08:1 as text on cream. They are labels in a figure, not emphasis in running text, and the "I" says whose step it is; the green repeats it.
11. Words that mark a choice or stand for code, at rest in `--ink-success` (§4.3): the selected tab, filter, or sort, a highlighted tag, the name whose tooltip is open, inline code in a spec, the framework badge of a library card, a stock text or outlined button, and a link that stands alone (`page.home()`, the spec links on the admin pages). A line or border beside them stays `#009E73`. A selected chip or filter stands on `colors.highlight`, a tint of 8% green in the surface color, where the ink reads 4.6:1 in both themes; from 10% it misses 4.5:1 in light. A selected control keeps its ink when it is hovered.

It does **not** appear in:

- Background colors (never)
- Borders of regular cards (use `--rule` = `rgba(26,26,23,0.15)`)
- Body text emphasis (use serif italic instead)
- Icon colors outside of logos (use gray tones)
- Static decorative dots or glyphs (except the terminal prompt glyphs of item 9)
- **Default colour on in-prose links** (see below)

**In-prose link treatment.** Links inside body text default to `--ink-soft` with a 1px `--rule` underline (via `text-decoration`). On hover the colour flips to `--imprint-green` and the underline thickens to `currentColor`. Do **not** set `color: colors.primary` as the default on inline links — brand green stays a signal colour that only appears on interaction. The reusable sx object is exported from `app/src/theme/tokens.ts` (re-exported via `src/theme`) as `proseLinkStyle`; import it everywhere a contextual link lives in prose (About, Legal, MCP, Palette, Stats).

```ts
import { proseLinkStyle } from '../theme';
<Link href="…" sx={proseLinkStyle}>label</Link>
```

Method-call CTAs (`.copy()`, `subject.verb()`, hero buttons) keep their own hover-green treatment — the rule above is scoped to textual prose links only.

### 4.5 Status Colors

The imprint palette and its semantic anchors map onto UI status roles:

- `#AE3030` (matte red, slot 4) — destructive actions, error states
- `#DDCC77` (amber anchor) — "new" badges, warning highlights
- `#4467A3` (blue, slot 2) — informational links in prose, footnotes
- `#BD8233` (ochre, slot 3) — accent for hover highlights on secondary elements

`#AE3030` and `#DDCC77` are fills: for dots, bars, borders, and backgrounds. As text, amber reads 1.46:1 on the light page and matte red 2.42 to 2.92:1 in dark mode, so the words beside them take `--ink-error` and `--ink-warning` (§4.3).

### 4.6 Plot-only Colors

**Lavender (`#C475FD`), cyan (`#2ABCCD`), rose (`#954477`), and lime (`#99B314`) are plot-only and do not appear in the UI chrome.** This preserves their visual impact for the data visualizations.

Using them in navigation or buttons breaks the color hierarchy.

---

## 5. Typography

### 5.1 Font Families

```css
--serif: 'MonoLisa Code', 'MonoLisa Fallback', Consolas, Menlo, Monaco, 'DejaVu Sans Mono', monospace;
--sans:  'MonoLisa Code', 'MonoLisa Fallback', Consolas, Menlo, Monaco, 'DejaVu Sans Mono', monospace;
--mono:  'MonoLisa Code', 'MonoLisa Fallback', 'JetBrains Mono', Consolas, monospace;
--text:  'MonoLisa Text', 'MonoLisa Code', 'MonoLisa Fallback', system-ui, sans-serif;
```

The `--serif` and `--sans` variables are kept as aliases to `--mono` so existing imports resolve, but all three resolve to the same MonoLisa Code stack. `--text` is MonoLisa Text, the proportional sibling introduced in MonoLisa 3: registered for experiments, unused by default (the browser fetches nothing for a family no rule uses). The editorial accent comes from **italic + `ss01` stylistic set**, not from a second font. `ss01` is enabled globally on `html` via `font-feature-settings: "ss01"` — it only affects glyphs rendered with `font-style: italic`, so upright text is unaffected.

**OpenType features in use (v3 tags — they changed from v2):**
- `ss01` — script variant, italic only. Was `ss02` in v2; in v3 `ss02` means "alt i r", so never carry the old tag forward.
- `dlig` — coding ligatures (`->`, `!=`, `===`). v2 shipped them under `liga` (on by default); v3 moved them to `dlig` (off by default). `tokens.css` re-enables them on `pre`, `code`, `kbd`, `samp` only, so prose never ligates.
- `GRAD` (variable axis, −50…50) — typographic color without width change. Off (0) everywhere; the hook for a dark-mode experiment (`font-variation-settings: 'GRAD' 15` under `[data-theme='dark']`) is documented in `tokens.css`.

**Loading:**
- **MonoLisa 3.000**: commercial license required. Self-hosted on GCS (`gs://anyplot-static/fonts/v3/{code,text}/`) as 70 Unicode-range subsets per family (woff2, variable `wght` 100–900 + `GRAD`, normal + italic), plus the four variable TTFs in the private folder `fonts/v3/desktop/`: the two Code files draw the images made in Python (share cards, site icons, README showcase), and nothing in the repository reads the two Text files (who can read which folder: [Static files and their access](repository.md#static-files-and-their-access)). The italic subsets ship with the `ss01` feature table intact — critical for the script variant. CORS restricted to `anyplot.ai` + localhost. `app/src/styles/fonts.css` is generated from the order page's builder CSS by `automation/scripts/monolisa_fonts_css.py`; a font update is a re-run, never a hand edit. The folders of a new version need their public grant before the stylesheet names them.
- **MonoLisa Fallback**: `@font-face` with `local('Consolas'), local('Menlo'), local('Monaco'), local('DejaVu Sans Mono')` + size-adjust metrics — prevents CLS while the webfont loads.
- **No Google Fonts**: Fraunces and Inter were removed in favor of MonoLisa-only. ~40–60 KB transfer + one handshake saved.

### 5.2 Type Roles

The key rule: **mono is the default, italic-ss01 is the editorial accent.** Everything is MonoLisa. Upright for structure, italic (which triggers ss01 script glyphs) for emphasis. No second font. (One exception outside the site: the footer strip the agents service bakes into user plots, "made with any.plot()" and "anyplot.ai/<spec-id>", is set in JetBrains Mono, because MonoLisa's EULA covers desktop, web, application and ePub use only; see `agents/anyplot/render/watermark.py`.)

| Element                | Variant           | Size                       | Weight | Notes                                                           |
|------------------------|-------------------|----------------------------|--------|-----------------------------------------------------------------|
| Display headlines      | mono + script     | `clamp(44, 4.5vw, 76px)`   | 400–700| Hero H1 mixes upright bold (code token) + italic-script (prose accent). |
| Section titles         | mono italic + ss01| `clamp(36, 4.5vw, 56px)`   | 300–400| Script variant on title word. Preceded by a shell prompt.       |
| Shell prompt prefix    | mono upright      | 0.6× section-title size    | 500    | `❯` `$` `~/path/` — `--ink-muted`, sits before the title.        |
| Body paragraph         | mono upright      | 14–16px                    | 300–400| Default body text. Lowercase preferred.                         |
| Intro / lede           | mono upright      | 18–19px                    | 300–500| Paragraph under H1. Subtitle (`one spec · every library…`) at 500. |
| Tagline                | mono italic + ss01| 18–22px                    | 400    | Script variant, e.g. `steal like an artist.`                    |
| Eyebrow / Kicker       | mono upright      | 11px                       | 400    | Lowercase, tracked `.08em`, preceded by an 18×1px `--rule` line. |
| UI labels & buttons    | mono upright      | 12–13px                    | 500    | Buttons lowercase, e.g. `browse plots →`.                       |
| Navigation links       | mono upright      | 14px                       | 500    | Active state: green `•` prefix.                                 |
| Code / logo            | mono upright      | context-dependent          | 700    | Logo: `any.plot()` with green dot and ghosted `()`.             |
| Stats / numerals       | mono upright      | 24–32px                    | 600    | Quiet support — no italic/green accents on numerals anymore.    |
| Emphasis in body       | mono italic + ss01| inherits                   | inherit| `<em>your</em>` reads as script within upright prose.           |
| Inline code in prose   | mono upright      | inherits ×0.95             | 500    | Background `--bg-elevated`, padding 2–4px, radius 3px.          |

### 5.3 Display Type Construction

The hero is a split-column layout: editorial text on the left (paper-tier), terminal-framed plot-of-the-day on the right (catalog-tier). The full-width "terminal box" around everything was dropped; the plot panel alone carries the terminal metaphor now.

```
— by Markus Neusinger                             ┌─ ~/anyplot ──────────────────┐
                                                  │ $ python plots/…/plotly.py  │
any.plot()                                        │                             │
— any library.                                    │  [plot rendered here]       │
                                                  │                             │
one spec · every library ·                        │                             │
always current.                                   │                             │
                                                  │                             │
every plot begins as a                            │                             │
library-agnostic spec…                            │                             │
                                                  │                             │
steal like an artist._▌                           │                             │
                                                  │                             │
[plots.browse() →] | mcp.connect()                └─────────────────────────────┘
                     github.clone()
.use_my_data() →
an ai agent adapts a catalogue plot to your data
─────────────────────────────────────────────────────────────────────────────────
 1            9          310           2,677         441k
 languages    libraries  specifications implementations lines of code
```

**H1 construction (two lines):**
- Line 1: `any.plot()` — MonoLisa Bold (700), upright, with `.` in `--imprint-green` (circle via `scale(1.3)`), ghosted `()` at opacity 0.45. This matches the NavBar logo exactly for brand consistency.
- Line 2: `— any library.` — MonoLisa italic + `ss01`, weight 400, same 0.75em size as `any.plot()` so heights align. The script variant reads as the editorial subline.
- Size: `clamp(2.75rem, 4.5vw, 4.75rem)` on the H1 container, with `0.75em` on both spans.

**Layer hierarchy (top to bottom, left column):**
1. **Eyebrow** — from `md` (900 px) up one line, `— by Markus Neusinger`, since the masthead's centre shows `the open plot catalogue` at those widths (§6.4). Below `md`, where the masthead hides its centre, two lines set in the markup: `— the open plot catalogue`, then `by Markus Neusinger`, which starts under the "t" of "the". Lowercase except the name, 11px MonoLisa upright, `--ink-muted`, tracked `.08em`, line height 1.5, preceded by an 18×1px `--rule` line level with the first line. Only the name is a link, to the about page (`paths.about`), one copy at every width that never breaks: the eyebrow's own colour and no underline at rest, the site's green with a dotted underline on hover, the way the masthead's links behave, and the hero links' focus ring around the name for the keyboard. Below 600 px, padding with an equal negative margin makes it a 44 px touch target without moving the text. A click counts as `nav_click` with `source: hero_about`. Only the landing hero carries the name: the masthead rule, the OG image and the crawler `<h1>` keep `the open plot catalogue`.
2. **H1** — see above.
3. **Subtitle** — `one spec · every library · always current.`, MonoLisa upright weight 500, 18px, `--ink`. Must fit on one line (`whiteSpace: nowrap` + stepped responsive size).
4. **Intro prose** — 4–6 lines MonoLisa upright weight 300, `--ink-soft`, 18px. `<em>your</em>` renders as italic-ss01 script accent inline.
5. **Tagline** — `steal like an artist.`, MonoLisa italic + `ss01`, 22px. Typed out by TypewriterText (see §8.1) at ~68ms/char, with a trailing green block cursor that fades 2.5s after typing completes.
6. **CTAs** — the primary filled pill `plots.browse() →`, then a muted `|` and two stacked text links next to it, `mcp.connect()` over `github.clone()` (§7.4.1). While the agent chat's public lane is open, one more text link stands below them, two lines in one link: `.use_my_data() →` over `an ai agent adapts a catalogue plot to your data`, both 13px MonoLisa, the name in `--ink` at weight 500 and green on hover, the plain words in `--ink-soft`. On a phone the plain words break into two balanced lines. The link leads to `/agent` without a plot, which explains the chat. Until the lane answers, its box is already there, invisible and out of reach, so the answer moves neither the plot of the day nor anything below it; only a closed lane removes the box. Lowercase throughout.
7. **NumbersStrip** — single `borderTop`, five quiet stats (1.5rem MonoLisa weight 600 in `--ink-soft`), labels 12px `--ink-muted`. Hangs directly under the hero inside the same 88svh section so the libraries peek below.

CSS sketch:

```css
.hero-h1 {
  font-family: var(--mono);
  font-size: clamp(2.75rem, 4.5vw, 4.75rem);
  line-height: 0.95;
  letter-spacing: -0.03em;
  color: var(--ink);
}
.hero-h1 .wordmark  { font-weight: 700; font-size: 0.75em; letter-spacing: -0.02em; }
.hero-h1 .dot       { background: var(--imprint-green); border-radius: 50%; /* circle */ }
.hero-h1 .parens    { font-weight: 400; opacity: 0.45; }
.hero-h1 .accent    {
  font-style: italic;
  font-feature-settings: "ss01";   /* script variant */
  font-weight: 400;
  font-size: 0.75em;
  white-space: nowrap;
}
.hero-tagline       { font-style: italic; font-feature-settings: "ss01"; }
.hero-cursor        { width: 0.55em; background: var(--imprint-green); animation: blink 1s steps(2) infinite; transition: opacity 0.6s; }
@keyframes blink { 50% { opacity: 0; } }
```

**NumbersStrip construction** (quiet proof-strip, not dominant numerals):
- Number in MonoLisa weight 600, 24–28px, `--ink-soft`, no italic, no accent color.
- Label below in MonoLisa lowercase 12px, `--ink-muted`, tracked `.04em`.
- Single `borderTop: 1px solid var(--rule)`, no bottom border (matches section-header convention).

### 5.4 Plot-internal Typography

Inside plot containers (axis labels, legends, annotations), use monospace throughout to keep plots consistent with the code-forward brand and align with how readers see plot labels in Jupyter notebooks and documentation.

- **Tick labels, legends, annotations**: MonoLisa or fallback monospace, 10–12px
- **Axis labels**: MonoLisa, 11–13px, `--ink-soft`
- **Plot titles**: MonoLisa, 13–15px, `--ink`, rendered outside the plot in the container header rather than inside the axes

---

## 6. Layout System

### 6.1 Three-tier Width System

Different page types deserve different widths. The system has three tiers:

| Tier            | Max width  | Used for                                                    |
|-----------------|------------|-------------------------------------------------------------|
| **paper**       | 1240px     | Nested reading columns inside editorial pages (About, Legal, MCP, Palette) |
| **catalog**     | 2200px     | Outer container — applied globally by `RootLayout`           |
| **hero-flank**  | full vw    | Landing hero side plot stacks (only ≥1600px viewport)       |

**How it's applied.** `RootLayout` wraps every page in `maxWidth: var(--max-catalog)` (2200px). Paper-width reading columns are opt-in via nested `maxWidth: 760` (or `var(--max)` for wider prose) inside editorial pages — the typical pattern is a full-width `SectionHeader` followed by a `maxWidth: 760, mx: 'auto'` prose column underneath. Stats keeps catalog tier since it's data-dense.

**Why three tiers:**

- **paper**: keeps reading line-length comfortable (60–80 chars) for editorial content
- **catalog**: lets ultrawide screens show many plot cards per row (the user came to browse — give them room)
- **hero-flank**: rewards ultrawide users with extra showcase content (vertical scrolling thumbnails) without compressing the paper-width hero

CSS sketch:

```css
.tier-paper   { max-width: 1240px; margin: 0 auto; padding: 0 var(--gutter); }
.tier-catalog { max-width: 2200px; margin: 0 auto; padding: 0 var(--gutter); }
.tier-flank   { width: 100vw; }   /* full viewport width, used by hero side stacks only */
```

**Grid-column safety on mobile.** Any CSS-grid column that nests potentially wide content (plots, palette strips, raw images) must use `minmax(0, 1fr)` rather than `1fr` so the column can shrink below its min-content and the page doesn't scroll horizontally on narrow viewports. This applies to `HeroSection`, `PaletteSection`, and any similar two-column editorial layout.

**Other layout primitives:**

- **Gutter**: 24px on mobile, scaling to 96px on wide screens (set as `--gutter`)
- **Hero box**: paper-tier, terminal-style box (see §7.1) ~700–900px wide inside the paper container
- **Library grid (catalog tier)**: `repeat(auto-fill, minmax(280px, 1fr))` — responsive across the full 2200px

### 6.2 Spacing & Vertical Rhythm

- **Section padding**: 80px vertical on desktop
- **Hero sections**: 80–100px vertical
- **Card padding**: 24–28px internal

This is significantly more breathing room than most modern sites, and it's deliberate — see principle §2.1.5.

### 6.3 Section Header Pattern

Each section starts with a shell-prompt prefix that names the section as if it were a directory or command. The prompt sits inline with the section title:

```
❯ libraries
─────────────────────────────────────────────────────────
matplotlib   seaborn   plotly   bokeh   altair   ...

$ plots
─────────────────────────────────────────────────────────
[scatter-basic] [bar-grouped] [line-multi] ...

~/anyplot/about
─────────────────────────────────────────────────────────
```

- **Prefix glyph**: `❯` is the default everywhere (navigation, list, editorial). `$` may be used for explicit action/list sections if it adds meaning; `~/path/` for hierarchical/about/meta sections. Earlier drafts used `§` in places (landing, about, libraries) — those have all been migrated to `❯`. No new glyph enters the system.
- **Prefix font**: MonoLisa weight 500, color `--ink-muted`, scaled to ~0.6× the title size
- **Title font**: MonoLisa italic + `ss01` stylistic set, 1.6–2rem weight 400; the `<em>` child is rendered in `--imprint-green` (script accent), the rest of the h2 stays `--ink`
- **Spacing**: header wrapper is `pt: 2.5` (20px), `pb: 1.5` (12px) to sit the underline close to the baseline, `mb: 4` (32px) under the rule before content resumes. Sections wrap in `<Box component="section" sx={{ py: { xs: 2, md: 3 } }}>` so the page rhythm is uniform across editorial pages.
- **Underline**: 1px solid `--rule`, full container width
- **Component**: reuse `app/src/components/SectionHeader.tsx` — it encodes the pt/pb/mb/border rules above. Do not re-implement.

The pattern reads as if the user just typed a command and got a section as output. It collapses the editorial "Section §01" framing into something more native to the visitor.

### 6.4 Masthead Rule

The site opens with a thin horizontal rule displaying:

```
~/anyplot.ai · main · v1.1.0 │ // the open plot catalogue. │ ◐ dark
```

Lowercase, monospace, three slots. The left slot shows the domain + git branch + current release tag (the tag is fetched live from the GitHub releases API with 1h localStorage cache); `main` links to the branch tree, the version links to the release page. The center slot is a code-comment-style sub-tagline. The right slot is a `◐` half-circle theme toggle. This bar immediately positions the site as a tool/publication hybrid rather than a marketing page, and puts the domain in view at all times.

**Sticky behaviour.** Masthead is `position: sticky, top: 0, zIndex: 100` on every route *except* `/plots`. On `/plots` it flows with the page so the `FilterBar` can pin cleanly at the top of the viewport without z-index competition (both used to fight for top 0 and the `0%` counter would visually stack over `any.plot()`). The masthead bg is opaque `var(--bg-page)` (no `backdrop-filter`) so the NavBar scrolls behind it without a cross-fade artefact.

### 6.5 Library Grid

In catalog tier (`max-width: 2200px`): `grid-template-columns: repeat(auto-fill, minmax(280px, 1fr))`. On a 2200px viewport this yields ~7 cards per row (with default 280px min); on a 1280px viewport, ~4 cards. Responsive without explicit breakpoints.

---

## 7. Components

### 7.1 Hero Terminal Box

**Status update**: The terminal-box framing no longer wraps the full hero. The left column is now plain editorial text; on the landing page only the **plot-of-the-day panel on the right** keeps the terminal treatment (with a `~/anyplot` tab label and a `$ python …` prompt header). The CSS below still applies to that panel. See §5.3 for the current hero structure. Since 2026-11-06 the agent chat uses the same construction for its window, with its own tab label and a quieter rule (§7.9).

The plot panel sits inside a single ASCII-style box drawn with CSS borders. The box framing makes the panel feel like a terminal window rendered on editorial paper.

The panel keeps one height from the first paint on (`app/src/sections/landing/PlotOfTheDayTerminal.tsx`). While the plot of the day loads, the same frame stands empty; if the request fails, it says `plot of the day did not load` with `.retry()`. Its prompt header and status footer have a number of rows that depends only on the panel's own width, a container query at 560 px, never on their content:

- Narrower than 560 px, on a phone and in the narrow two-column hero from 900 px, the header puts its actions (`.use_my_data()` when the pair is eligible, and `github.open()`) on a second row, right-aligned, and the footer puts the library and `// plot of the day` on a second row. The empty and the failed frame hold both rows too, so `.use_my_data()`, which arrives with its own answer after the plot, does not add a row.
- From 560 px, the header and the footer take one row each.

A filename or a title too long for its row is cut with an ellipsis instead of wrapping.

```
┌─ ~/anyplot ──────────────────────┐
│                                  │
│ ❯ any.plot() — any library.      │
│                                  │
│ get inspired.                    │
│ grab the code.                   │
│ make it yours._▌                 │
│                                  │
│ [.start()]  [.browse()]          │
│                                  │
└──────────────────────────────────┘
```

```css
.hero-box {
  position: relative;
  border: 1px solid var(--ink-muted);
  border-radius: 6px;       /* slight, terminal-window-like */
  background: var(--bg-surface);
  padding: 36px 40px 32px;
  font-family: var(--mono);
  max-width: 720px;
  margin: 0 auto;
}
.hero-box::before {
  content: "~/anyplot";
  position: absolute;
  top: -0.7em;
  left: 24px;
  padding: 0 10px;
  background: var(--bg-page);    /* punches through the border */
  font-size: 12px;
  color: var(--ink-muted);
  letter-spacing: 0.05em;
}
```

The `::before` pseudo-element ("`~/anyplot`") sits on top of the border line, like a tab label on a tmux pane or a fieldset legend. On dark mode the same construction works because `--bg-page` swaps automatically.

### 7.2 Plot Card

The fundamental display unit for any visualization:

```css
background: var(--bg-surface);
border: 1px solid var(--rule);
border-radius: 12px;
padding: 28px;
box-shadow: 0 1px 2px rgba(0,0,0,0.02),
            0 24px 48px -24px rgba(0,0,0,0.08);
```

Two-layer shadow: the first (`0 1px 2px`) gives a sharp edge that keeps the card visually anchored; the second (`0 24px 48px -24px`) is a soft ambient drop that suggests elevation without being heavy.

The card has three vertical zones:

```
┌──────────────────────────────────────┐
│ scatter-basic              ↗ open    │  ← header: mono slug + open-in-new icon
├──────────────────────────────────────┤
│                                      │
│   [ plot SVG area ]                  │
│                                      │
├── dashed rule ──────────────────────┤
│ matplotlib · 120 LOC                 │  ← footer: library + meta in mono-muted
│                                      │
│ .copy()  .open()  .download()        │  ← actions: code-style buttons (see §7.4)
└──────────────────────────────────────┘
```

The dashed rule between plot and footer differentiates the meta from the plot without drawing attention. Solid rules feel too structural for this role.

Action buttons appear on card hover (`opacity: 0 → 1`, 0.2s).

### 7.3 Library Card

Used in the catalogue grid. Similar to plot card but with specific additions:

- Top 2px accent bar, initially `scaleX(0)`, animates to `scaleX(1)` on hover (color varies per library via `--accent` custom property)
- Hover lifts card by 3px (`translateY`) and softens border toward brand green
- Mini-plot thumbnail uses SVG at fixed 120px height
- Library name in mono-bold, example count in mono-muted (`matplotlib · 142 plots`)

The color of the accent bar is a subtle way to give each library a personality without breaking the shared palette system — every library gets one of the imprint colours as its accent.

### 7.4 Buttons

Three variants. All buttons read as method calls in mono — there is no ambiguity about what they do, and they don't need icons or tooltips to explain themselves.

**Action buttons (code-style — primary affordance throughout the site)**

```css
.btn-action {
  font-family: var(--mono);
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-muted);
  background: transparent;
  border: none;
  padding: 6px 10px;
  border-radius: 4px;
  letter-spacing: -0.01em;
  cursor: pointer;
  transition: color 0.2s, background 0.2s;
}
.btn-action::before { content: "."; color: var(--ink-muted); }
.btn-action:hover {
  color: var(--imprint-green);
  background: var(--bg-elevated);
}
.btn-action:hover::before { color: var(--imprint-green); }
```

Examples: `.copy()`, `.open()`, `.download()`, `.preview()`, `.share()`, `.fork()`, `.raw()`. The leading `.` is part of the visual language — it signals "this is a method on the thing in front of you" without saying so. No icons needed for common actions.

#### 7.4.1 Subject-Prefixed Method Calls

Two forms of the pseudo-function style, used in different contexts:

1. **Implicit subject — `.verb()`** — when a card or surrounding surface visually provides the subject (plot card, detail pane). See the button examples above.
2. **Explicit subject — `subject.verb()`** — when the action stands alone, detached from a carrier. Format follows `any.plot()`: the subject is the object/namespace (`--ink-muted`), `.verb()` is the method (`--ink`, or `--ink-soft` where the action stays in the background, as in the masthead and beside the hero's button). A link turns green as a whole on hover. Where the line is in `--ink-muted` already (`github.open()` in the plot of the day, `results.empty()` in the filter menu), both parts share that one tone.

Examples of the explicit form:

- Hero CTAs: `plots.browse()`, `plots.find()`
- Secondary links: `github.clone()`, `mcp.connect()`
- Search prompt: `❯ plots.find(_▌)` (or bare `.find()` inside a detail pane)
- Page-level fallbacks: `page.miss()`, `results.empty()`

Pluralisation: prefer the natural plural for collections (`plots.browse()`, `libs.list()`) and the singular for a specific item (`plot.open()`, `spec.copy()`). Keep everything lowercase — the wordmark-style capitalisation stops at the logo.

**The subject steps back by its ink, never by `opacity`.** Soft ink faded to 55 or 70% reads 2.7 to 3.8:1 in light; `--ink-muted` reads 4.9:1 and more. The sx object is `methodLinkStyle` in `app/src/theme/tokens.ts`. The exception is the filled hero CTA below: no muted ink reads on `--ink`, so its subject is the button's own text at 65% (`filledSubjectOpacity`), 7.2:1 in light and 5.5:1 in dark.

**Accessibility**: the pseudo-function style is a *visual* convention — it belongs on visible labels, tooltip titles, and placeholder text. `aria-label` and any hidden `<label>` fallback for assistive tech must stay in readable human language (`"Copy code"`, `"Browse plots"`, `"Zoom in"`), because screen readers announce punctuation literally (`.copy()` → "dot copy open close paren"). Icon-only controls should always carry a descriptive `aria-label` even when their tooltip uses the method-call style.

**Hero CTA (filled — only on landing hero, plus the agent chat's step button)**

```css
.btn-cta {
  font-family: var(--mono);
  font-size: 14px;
  font-weight: 500;
  background: var(--ink);
  color: var(--bg-page);
  border: 1px solid transparent;
  border-radius: 4px;
  padding: 10px 16px;
  transition: background 0.2s, color 0.2s;
}
.btn-cta::before { content: "."; opacity: 0.65; }
.btn-cta:hover {
  background: var(--imprint-green);
  color: #FFF;
}
.btn-cta:hover::before { opacity: 1; }
```

Used for `[.start()]` and `[.browse()]` in the hero box. The one other use is the agent chat (`/agent`, one page for visitors and admins), whose composer row has one filled button, the step's action (§7.9, **Composer row**): the plot button from the moment data is stored (`.create_plot() →`, `.update_plot() →` once the library has a plot, `plot the new data`, `.plot_all()` for an admin who turned on the admin menu's fan-out; `app/src/sections/agent-chat/styles.ts`, `composerFilledSx`). Before there is data the row has no filled button: the data line above the box is the highlighted way in. That variant hovers with the light theme's ink (`#1A1A17`) as the foreground in both themes, because 14 px white text on the green reads 3.4:1 and the dark theme's ink 3.0:1, under the 4.5:1 of WCAG AA, while the dark ink on it reads 5.1:1. Pill shape replaced with a more terminal-native rectangle (4px radius). Dark-to-green hover transition stays as the signature moment.

**Ghost (rare — only when a primary already occupies visual space)**

```css
.btn-ghost {
  font-family: var(--mono);
  font-size: 13px;
  background: transparent;
  color: var(--ink);
  border: 1px solid var(--rule);
  border-radius: 4px;
  padding: 8px 14px;
}
.btn-ghost:hover { border-color: var(--ink-muted); }
```

### 7.5 Side Plot Stacks (Ultrawide Hero)

The two vertical strips of plot thumbnails flanking the hero on ultrawide viewports. See §8.5 for the auto-scroll animation and viewport gating.

Container:

```css
.hero-flank {
  display: none;
  position: absolute;
  top: 0; bottom: 0;
  width: clamp(180px, 18vw, 320px);
  overflow: hidden;
  mask-image: linear-gradient(to bottom, transparent, black 10%, black 90%, transparent);
}
.hero-flank--left  { left: 0; }
.hero-flank--right { right: 0; }
@media (min-width: 1600px) { .hero-flank { display: block; } }
```

Each thumbnail in the stack:
- 1:1 aspect ratio, 12px border-radius
- Static plot image (PNG/SVG), no axes, no labels — pure visual
- Dimmed by default (`opacity: 0.5`), full opacity on hover
- Click navigates to the plot's spec page

### 7.6 Code Block

Warm-dark block, even in light mode. The reasoning: code is "different material" — like a photograph inside a magazine. Forcing it to be light-on-light would make it blend into the surrounding text and lose its "this is code" signal. The light-mode background matches `--ink` (warm near-black), so the code reads as inverted body text — softer than pure black, in-keeping with the editorial aesthetic. Dark mode steps a shade deeper than `--bg-page` for a recessed/inset feel.

```css
background: var(--code-bg);   /* #1A1A17 light · #0E0E0C dark */
color:      var(--code-text); /* #E8E8E0 in both modes */
border-radius: 12px;
padding: 28px 32px;
font: 14px/1.7 var(--mono);
box-shadow: 0 24px 48px -16px rgba(0,0,0,0.2);
```

The fake macOS window-controls (`● ● ●` in 10% opacity) are rendered via a `::before` pseudo-element at the top-left. Playful but not distracting. They also subtly communicate "this is a screenshot of real code running somewhere" which fits the developer-tool framing.

**Syntax highlighting** uses the imprint palette:

- Keywords → sky blue
- Strings → brand green
- Function names → orange
- Comments → gray (`#666`, italic)
- Variables → purple
- Numbers → yellow (rare, because the cold Yellow works fine on dark bg)

### 7.7 Navigation

Horizontal text links, no icons, no boxes. On hover, a 1px green underline animates in from the left. On active state, a small green bullet (`•`) appears 12px to the left of the text.

```css
.nav a { position: relative; }
.nav a::after {
  content: '';
  position: absolute; bottom: 0; left: 0; right: 0;
  height: 1px;
  background: var(--imprint-green);
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.nav a:hover::after { transform: scaleX(1); }
```

The `cubic-bezier(0.4, 0, 0.2, 1)` is the standard material-motion "ease-in-out" curve — smooth but with enough snap to feel crisp.

**Mobile NavBar (below 720px).** The nav collapses into a two-row grid so nothing drops off:

```
┌─────────────────────────────────────┐
│ any.plot()            plots.search()│  row 1: logo + search link
├─────────────────────────────────────┤
│ specs plots map libs stats pal about│  row 2: seven items · space-between
└─────────────────────────────────────┘
```

- Row 1: `any.plot()` wordmark (18px xs, 22px sm), `plots.search()` method-call link (11px xs, 12px sm) right-aligned.
- Row 2: all seven nav items (`NAV_LINKS` in `app/src/layouts/NavBar.tsx`) evenly distributed. Short labels show below md, in both the two-row and the single-row layout: `libraries` → `libs`, `palette` → `pal`. Keep `specs`, `plots`, `map`, `stats`, `about` as-is. The single row needs them at 720px, where it has 5.6px to spare.
- The single row starts at 720px, not at sm: with MonoLisa the logo, the seven short labels and the search need 716px. Below that a single row wraps the logo onto two lines, and below about 624px it also pushes the search past the screen's edge.
- Active marker below 360px: a drawn 4px green dot, 2px before the label, instead of the `•` glyph. At 320px the gap before a label is 9.6px, narrower than the glyph's 11.5px box plus 3px.
- Font size ramps 12px xs → 12px sm → 13px md. Gap (the least space between two labels) ramps 1 (8px) xs → 2.25 sm → 2.5 md → 3.5 lg: 8px lets seven labels fit a 320px phone, and from 900px to 1199px the full labels at 13px leave the logo room for one line only with 20px gaps.
- `/mcp` has no slot in the bar; the footer, the about page and the landing page link it.
- The NavBar is static (flows with the page). On `/plots` the masthead *also* flows so the FilterBar is the only sticky surface; on every other page the masthead stays sticky while the NavBar scrolls away naturally.

**Masthead on mobile.** `ThemeToggle` collapses to the glyph only (`◐` / `☀`) — label hidden via `display: { xs: 'none', sm: 'inline' }` — so the breadcrumb (`~/anyplot.ai · main · v1.1.0`) has room to stay visible even on narrow viewports. Grid columns on xs are `1fr auto auto` (left breadcrumb takes all remaining width, toggle hugs the right edge); on sm+ it's `1fr auto 1fr` with the block-comment tagline in the middle.

**Search affordance on mobile.** `plots.search()` is a plain text link (no pill, no ⌘K keycap) — on `/plots` it focuses the filter-bar search; elsewhere it routes there with `?focus=search`. Hidden on `xs` since the nav-row carries the entry point.

### 7.8 Search Affordance

Top-right of the nav, styled as an inline mono input that reads `❯ .find(_)` with a `⌘K` hint badge to its right. Borderless until hover. Clicking opens a command palette which expands the cursor and accepts typing — the user feels they're continuing the same line of code.

```
❯ .find(_▌)        ⌘K
```

Active palette state replaces the placeholder cursor with the user's typed query, still in mono. Results appear below the input as a list of `slug · library · tags` lines, each prefixed with `❯` to maintain the prompt continuity.

### 7.9 Agent Chat Window

The agent chat (`/agent`) is one terminal-style window on the page, since the v4 design of 2026-11-06 (`app/src/sections/agent-chat/ChatFrame.tsx`, styles in `styles.ts`: `frameSx`, `frameRuleSx`, `headerChipSx`). Inside it the chat convention holds: the person's messages on the right in light bubbles, the assistant's on the left without a box.

```
❯ agent · use with my data
                         // experimental AI · answers can be wrong ⓘ
┌─ ~/anyplot.ai/agent · ● quiet ───────────────────────────┐
│ Basic Scatter Plot  [seaborn ▾] [English ▾]              │
│ ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄ │
│ [▦▦▦] You came from Basic Scatter Plot. It needs         │
│ [▦▦▦] (x · numbers) (y · numbers) ⓘ                      │
│ [▦▦▦] drop a file or paste a table below ⓘ               │
│ ──────────────────────── # data ──────────────────────── │
│   the thread                                             │
│ ··· drawing your plot · second try · 0:42                │
│ ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄ │
│ # no data at hand? .example_data() · .open() a file      │
│ ❯ [message box                     ] [.create_plot() →]  │
│ >>> step 1 of 2 · check the data and… .stop() .feedback()│
└──────────────────────────────────────────────────────────┘
```

- **Frame**: §7.1's construction on the page colour (`--bg-page`), so the tab label punches through the top border. The border is `1px solid var(--rule)`, not the hero's `--ink-muted`: the window holds cards and a message box with borders of their own, and a strong outer line would compete with them. Frame and rules are decoration; every control inside keeps its own boundary. Radius 6px; padding 26px 24px 14px from `sm` up, 22px 12px 12px at phone width.
- **Tab label**: `~/anyplot.ai/agent` in mono at 13px (`smallText`), `--ink-soft`, hidden from screen readers, since the section's name ("Chat") says what it is. After the path stands the service's mood (since 2026-11-09, `LoadMood.tsx`, kit 5 option C): `· ● quiet`, `· ● busy`, `· ● resting until 01:00`, one word and a dot, the same for every visitor and for an admin, with no numbers. The word carries the state, in the label's `--ink-soft`; the dot is a status glyph beside it in the brand green `#009E73` (quiet), the warning amber `#DDCC77` (busy) or the error red `#AE3030` (resting), hidden from screen readers. Busy means turns wait in the run queue, or the own turn waits there; resting means the day budget is spent until its reset, on the visitor's own clock. At phone width the resting mood reads `· ● back at 01:00`, since `resting until 01:00 AM` ran past the frame's right edge at 390px; a screen reader still hears "the assistant is resting, back at 01:00". The mood is an element of its own beside the hidden path, a `role="status"` region that reads "the assistant is busy" when the mood changes; it comes with the first answer of `/status` and stays, and a failed first read shows none, never a guessed `quiet`. The page reads `/status` again after each run, when the tab becomes visible again and every 60 s while it is visible, and a `service_paused` refusal rests the mood at once. It replaced the pause note above the composer.
- **Working line** (since 2026-11-09, `WorkingLine.tsx`, `workingLine` in `steps.ts`): one line at the thread's foot, for every turn and on both lanes, where the reply will stand: the site's inline loader, then what the turn does now, in mono at 14px and `--ink-soft`, in the reply's line height. A plot reads `drawing your plot · 0:42`, from the second try on `drawing your plot · second try · 0:42`, or `try 2 of 2` when the server sends its round cap (`max_attempts`), never a cap the page assumes; on a phone `drawing · 0:42`, and from the second try on `drawing · second try · 0:42`, the try kept. The working line's clock and the status line's turn over on the same whole second. The own turn in the run queue reads `waiting · you are 3rd` without a clock (`you are next` at the queue's head). A turn without plot work keeps its words (`summarizing your data`, `making example data`, `working on your message`), and below a run's card the line reads `writing the reply`. A stop reads `leaving the queue…`, `stopping after this step…` or `stopping…`, a cut stream `connection lost · reconnecting…`. The reply, or an error that ends the turn, takes the line's place. The clock is `M:SS`, counted from the turn's start, or from the end of its wait in the queue, and computed from the clock time at every tick, so a background tab that throttled its timers shows the right time again; it is hidden from screen readers, since the thread's log reads the line's text changes. The line took the place of the thread's in-progress line, the progress timeline below the thread and the queue counter.
- **Header row**, in plain words, no command line: the spec's title as the link back in `--ink` (no `←`), the library and reply-language dropdowns (`seaborn ▾`, `English ▾`: the language in its own words; the language a library belongs to and how the reply language was set live in the accessible names only, which start with the words on screen, so a voice command finds them: WCAG 2.5.3), and in an admin's browser only the admin menu at the row's right end (see **One page for everyone** below). The dropdowns are 40px high from `sm` up and 44px at phone width, on `--bg-elevated` with a `--rule` border. At phone width the title takes the first line and the controls wrap below it. The thumbnail and both ⓘ stood in the row until the start item took them (2026-11-07).
- **Start item** (since 2026-11-07, `StartItem.tsx`): the thread's first item, a message like any other, so it stays first and scrolls up with the talk once data arrives; nothing vanishes. Three lines in the body text at 14px: `You came from **<the spec's title>**. It needs` in `--ink`; the spec's roles as chips in the words of someone with a table, not a dtype (`x · numbers`, `numbers or dates` for a role of two kinds, `y · numbers, one or more` for a family, `series · categories, optional`; the kinds read numbers, categories, dates, text, yes/no), mono in a pill with a `1px solid var(--rule)` edge, an optional role's pill dashed and in `--ink-soft`, with the columns ⓘ after the last chip (the role lines in the spec's words); and `drop a file or paste a table below` in `--ink-soft` with the how-to ⓘ. Beside them stands the catalogue plot's thumbnail in the library in use (`CataloguePreview.tsx`, 16:9, 144px wide from `sm` up; a click opens it large). The item repeats no control: `.example_data()` and `.open()` are the data line's, right above the box. At phone width it is compact: a 96px thumbnail beside the first line, the chips and the pointer below it at the full width, both in 13px, where the chips wrap.
- **Cards** (since 2026-11-07, `CardFrame.tsx`, `cardFrameSx` in `styles.ts`): the data card and every plot card are framed like the window, at a card's size: `1px solid var(--rule)`, radius 6px, on `--bg-page`, with the card's label on its top border in mono at 13px and `--ink-soft`, so it punches through the rule. The label says what the card holds: `data v3 · made long · 48 rows × 4 cols`, the data version's number in the chat (`DataSnapshot.n`, the server's number, which it gives every version of the session once), how it came about and its shape, and `plot v2 · matplotlib · title in German`, the version, its library and the request it answered, cut to 40 characters (`first plot` or `.start_over()` when no request asked for it). A label that is a button keeps the words on screen in its accessible name, in their order ("Plot v2, matplotlib, title in German", "Data v2, sheet "2026", 12 rows by 5 columns", the `·` as commas), and a voice command that says them finds it (WCAG 2.5.3); the live data card's label, which names no control, is read out in the same words, since `·` and `×` read badly. On the border the label keeps one line and ends in an ellipsis where the card is too narrow for it.
  - **Folding**: a plot card's label and an older data version's are toggles (`aria-expanded`). Every plot version but the latest, and every data version but the live one, folds to its label as one line in the flow, `▸ plot v1 · matplotlib · first plot`, `▸ data v2 · sheet "2026" · 12 rows × 5 cols`, a 44px target at phone width and 32px from `sm` up. It is the same button open and folded, so a click leaves the focus on it. The plot version's status (`ok`, `needs attention`, its dot in the status colour) stands in the theme row, before the run's line.
  - **Ready in** (since 2026-11-09): the run's line starts with how long the plot took, `ready in 1:12 · second try · 5 changes`, the working line's clock frozen as the version shipped. A version the page did not time (the late read of a cut turn) says no time, never a wrong one.
  - **Data versions** (since 2026-11-07, `FoldedData.tsx`): the live data card at the latest version stays open in both steps; the pinned header above the thread, with its `.show()` and `.hide()` for the card, is gone. An older version is an `article` named like a plot card ("Data version 2") and opens read-only: a line that says so (`# an earlier version, read-only · the open data card holds the latest`), its change lines, how it was read (`read as csv · from "sales.xlsx" · sheet "2026"`), its warnings and its preview, which shows at every width there, because an older version has no `.view_all()`; it has no other control. A version a turn makes puts the live card right after that turn's message, before its reply, as a plot card stands before its reply; the card arrives after the reply streamed in, and the thread scrolls by the card's height so the reply stays where the user reads it (`HoldReadingPosition.tsx`; the browser's own scroll anchoring moved it 240 px on a desktop, since it anchors on the message above the card). One of the card's own controls (`.undo()`, `.to_long()`, the pickers) moves the card to the thread's end, before and after a plot alike, after a plot as a new `# data` chapter, so each older version stays folded with its own summary under it (owner, 2026-11-07). The card moves under its own key, so it keeps what it had open. The keyboard focus follows it: back to the control the user pressed if it is still there and enabled, else onto the card's label (`tabIndex` -1, never in the tab order; its green ring shows on every focus, also after a mouse click, since it shows where the card went). The card's own lines name no version number (`# changed`, `# undone · back to the version before`), and neither does its full view, which says `data v3`: the label's number is the only one the page shows. Since 2026-11-08 that number is the server's, which the assistant names versions by too; an undo brings the restored version's own number back, and its label says so (`data v1 · back to v1`).
  - **Data card content**: the preview heads each column `name · type` on one line, the type in the card's words (`integer` reads `number`, `datetime` reads `date`). The bindings stand in one line under the preview, `x (across): month · y (up): revenue · color: region`: only `x` and `y` say which way they run, each column in `--ink`, a required role without a column as `—`, an optional one left open not at all. `.change()` at the line's end opens the dropdowns (every control they had stays) and becomes `.hide()`. Each `role: column` pair opens them too: a button in the line's own words with a dotted underline, green on hover, that puts the focus on its role's dropdown with the list open (a family's `+ y`), and Escape inside the dropdowns closes them and returns the focus to the pair. While the dropdowns would not answer (a step in flight, the fan-out's panel open), the pairs stay plain text. A pair is a 32px target at phone width and 24px from `sm` up, and a line that wraps keeps its rows from overlapping. They open by themselves while a required role has no column or the server refused the bindings, and stay open after the fix until `.hide()`, so the control under the focus never goes. While they are closed, a bound column's warning (negative values, a wide table's number column) stands under the line. The dropdowns and the start item's columns ⓘ name a role's kinds in the chips' words (`numbers or dates`).
  - **Phone**: the data card shows no preview table; its action line under the bindings holds `.view_all()` and `.change()`. A plot card's image actions leave the icons over the image's top right corner, which holds the plot's title there, and stand by their names on the action line right under the image (`.download()`, `.copy_png()`, `.open()`, `.interactive()` or `.preview()`), 44px targets.
  - **Kept decisions** (since 2026-11-08, `decisionsText` in `cardLabels.ts`): the label keeps what the version answered, also when it kept remembered decisions (owner, 2026-11-08: a folded version must still say what it answered; `first plot` and the fallback without a request stay as they are). What it kept and added stands on the open card's first line from `sm` up, `kept: y = 7 line · x label · new: log scale on y`, in mono at 13px and `--ink-soft`, each decision cut to 40 characters as a request is, in full for a screen reader; at phone width the same line stands under the image, above the card's action line. Since 2026-11-16 a remembered decision whose text the plot does not draw ends the line as `not used: title 'Q3'` instead of standing under `kept:`; it stays remembered. The lists are the server's (`plot.memory`), never the page's guess: a decision whose text no list named counts as `1 more`, and a version whose memory the server did not name, or whose lists are all empty, has no line. Nothing reads `kept 0`. The count of what carries stands on the chapter line (`3 decisions ▾`) and the switch line.
  - **View of the plot** (since 2026-11-15, `plotViewText` in `cardLabels.ts`): a plot that drew only some rows of the data says so on the open card's first line, above the kept decisions and in their type (mono, 13px, `--ink-soft`): `draws 10 of 248 rows · Jahr = 2024 · top 10 by Umsatz`, the server's counts and words (`plot.view`), shown in full and wrapping, in a sentence for a screen reader. On the newest plot, while that view is in force, the line ends with `.show_all()` (`actionButtonSx`, a 32px target), which clears the view and draws every row again; at phone width the line stands under the image and the action takes the row under the words, flush left with a 44px target, like the card's other action lines. The data card says the same under its bindings line, in the same type: `the plot draws 10 of these 248 rows · …`, with no action. A plot of every row has neither line.
- **Chapters** (since 2026-11-07, `ChapterLine.tsx`, `threadModel.ts`): the thread reads in chapters, each opened by a line `# data` or `# plot` in mono at 13px and `--ink-soft`, centred between two `1px solid var(--rule)` rules (kit 3, option C). The name is an `h3` heading, its `#` hidden from screen readers; the line around it is a row, and what a chapter counts stands beside the heading between the name and the right-hand rule, never inside the heading's name: first the remembered decisions on the line that holds them, then `· 2 questions`, nothing for none (`# plot · 3 decisions ▾ · full · 1 question`). Each count is an underlined word in the line's size, a 32px target at phone width and 24px from `sm` up, its extra height kept out of the line's (a negative margin into the thread's gaps), so a line keeps its height when its first count comes; none is read out by the thread's log as it comes (`aria-live="off"`). Where the words do not fit one line (a phone), they wrap between the rules, which stay beside the first row, the heading first and each count whole, the rows 12px apart, so two rows' targets meet and never overlap. A chapter starts where the talk turns: the first turn opens `# data`, the first plot turn after data opens `# plot`, and a change of the data after a plot (a request, a paste, a version of the card's own controls) opens `# data` again; a typed turn the server says changed the data or ran the plot opens its chapter also without a card. A question and a library switch stay in the chapter they fall in. A switch is a line of its own in `--ink-soft`, `· plotting in seaborn from here, 3 decisions kept`, without a count when it keeps none. The chapter lines carry ids (`agent-chapter-N`); the page's `scroll-padding-top`, the masthead's 56px (`MASTHEAD_CLEARANCE`), keeps a jump and the keyboard focus below the site's sticky masthead.
  - **Jumps**: the count of questions is a button, named "1 question in this chapter, go to it" ("2 questions in this chapter, go to the next"). A press moves the focus to the chapter's first question, each further press to the next, and after the last back to the first. The target is the question's bubble (`agent-turn-N`, `tabIndex` -1), scrolled to the middle of the window; it flashes for 1.6s (`JUMP_MS`) with a 2px ring and a 10% tint in the brand green `#009E73` (`jumpTargetSx`, the v4 mock's `.jump` and `.hl`): a line and a tint, never text, so the green needs no darker shade. Under `prefers-reduced-motion` the highlight shows at once, without its fade, and the scroll jumps instead of gliding.
- **Questions** (since 2026-11-08, `threadModel.ts`, `ChatThread.tsx`): a typed turn that changed nothing, by the server's word (`done.turn`) and by what the page saw in the turn's stream, is a question, the chat's third kind of turn. Its bubble gets a small round `?` at its left, 20px, a `1px solid var(--rule)` circle in `--ink-soft`, hidden from screen readers, and the bubble starts with a hidden "Question:". Its reply has no card and starts with `? answer · nothing changed` in mono at 13px and `--ink-muted` (the v4 mock's 12px is below the floor for muted text), its `?` hidden. Both come a moment after the reply's text, once the turn's `done` and the memory read after it settled that nothing changed, inside the elements already there, so the polite log reads the label alone and nothing remounts. "Nothing changed" must hold by both sources: a turn the server calls an answer while its stream showed a plot, a data version, a switch or a chosen language is that change, and a turn the memory read finds changed the decisions is no question. The note typed with an attachment is never one (its reply summarizes the data that just came), and nothing is read from the text: a trailing `?` makes no question.
- **Remembered decisions** (since 2026-11-08, `Remembered.tsx`): the plot memory's decisions stand on the latest `# plot` line (before the first plot, the latest chapter's line) as `3 decisions ▾`, a button in `--ink` with `aria-expanded` and `aria-controls`, with `· full` beside it once the memory has no room; nothing while the memory is empty or unknown, never `0 decisions`. It unfolds the list under the line, folded by default: each decision in `--ink-soft` at 13px with `.forget()`, then `.forget_all()` and an ⓘ with what the list does, centred and wrapping (the v4 mock). The list is the thread's row right after the line, so when a newer `# plot` line takes the decisions over, the row moves with its open state and a focus inside it, and a focus on the count follows to the new line. The list itself is no live region (`aria-live="off"`); what a removal did is announced by a hidden status region at the chat's foot, outside the thread's log, which stays mounted. After the last decision goes, the focus goes to the message box. The list above the composer, its `# remembered` heading and its `.hide()` and `.show()` are gone. After a paste that lacks a column the data before it was bound to (the paste answer's `columns_changed`, owner decision of 2026-11-08), the new `# data` line holds the decisions until the next plot: `# data · 3 earlier decisions ▾ · .forget_all()`, the `.forget_all()` a count of its own in the line's style, which wraps whole on a phone. It is the list's own forget-all, so a press unfolds the list, which shows its progress and a failure; the list's ⓘ starts with "made for your earlier data, which had other columns; the next plot still keeps them". Ignored, the line stays as it is and the next `# plot` line takes the decisions over as usual.
- **Language line** (since 2026-11-08, `LanguageOfferLine.tsx`): the page is English, and the reply-language dropdown changes it; when a message or pasted data is in another language, one quiet line in the thread offers it, once per language: `# German detected in your message · .switch()` (or `in your data`), mono at 13px in `--ink-muted`, its ⓘ after the words (`replies and plot labels in German`, `until then everything stays English`, `the menu at the top changes it any time`). `.switch()` is a quiet action (`statusActionSx`), named "Switch the replies and plot labels to German", which starts with the word on screen (WCAG 2.5.3); at phone width it stands on its own line below the words as a 44px target, from `sm` up it follows them after a `·` at 32px. Once pressed, the same line reads `# replies and plot labels: Deutsch` (the language in its own words, as in the dropdown), with `· the next plot version uses it` when a plot is on screen, and takes the focus the button held, with the green focus ring for a keyboard user. A pick in the dropdown, or a request in the chat for the replies' language, removes the button from every open line; the words stay. There is no other language line: a pick in the dropdown adds nothing to the thread.
- **Rules**: `1px dashed var(--rule)` under the header row, and between the thread and the composer (the thread always holds the start item).
- **Composer row** (since 2026-11-07, `Composer.tsx`): two fixed places, the message box and the plot button, under one quiet **data line** that is never gone. Nothing comes or goes and nothing moves; a state only changes how the data line reads, whether the plot button is filled (§7.4, from the moment data is stored) and which controls are inert. An inert control is `aria-disabled`, not `disabled`, so it keeps the keyboard focus, dims to 45% and ignores its click.
  - **Data line**, right above the box, mono at 13px: before the first data it is highlighted, `# no data at hand? .example_data() · .open() a file`, the words `# no data at hand?` in the green text shade (`--code-comment`: `#007A59` on the light page for 4.5:1, `#009E73` on the dark one), the two links in `--ink` underlined in the brand green `#009E73`, the rest in `--ink-muted`. After the first data the same line reads `# other data? .open() · .example_data()`, muted: `--ink-muted` words, the links in `--ink-soft` without underline, their hover the green text shade. `.example_data()` is inert there, since it would replace the data; it keeps its element, so a focus on it survives the change. The links are `<button>`s with the site's focus ring and a 44px target at phone width (28px from `sm` up); at phone width the line drops "at hand" and "a file".
  - **Plot button**, two lines, 14px mono at every width, its name over a 13px line on what one click does (`confirm data · plot it`, and under `.update_plot() →` `ask · edit data · change plot`, since that click sends the box's text as Enter does and so also answers a question or changes the data): a ghost, inert, before data, `.create_plot() →` with data, `.update_plot() →` once the library has a plot (it sends the box's text and is inert while the box is empty, except after a binding change or with a switch's carry offer, when it plots with an empty box too), `plot the new data` after a change to confirmed data or a new paste after a plot (since 2026-11-08 its own action, `plot_new_data`: the latest plot for the new data when it comes from the same paste with the same bindings, else the catalogue plot; its hidden description says both, and the plot's card label says which it was, `new data on v3` or `new data, new from the catalogue`), and `.plot_all()` with the admin fan-out on; after a library switch it keeps its name. Its minimum width is that of its longest line, name or hint (the hint under `.update_plot() →`), so a new name moves nothing.
  - **Message box**: there is no `.send()`: Enter sends, and on a touch screen (`pointer: coarse`) a small `↵` inside the box sends too, because a phone keyboard labels Enter "return". A `1px` border in the brand green `#009E73` in both themes (3.1:1 against the light page, so it meets the 3:1 a control's boundary needs; the green is a line here, never text) and a green `❯` before it from `sm` up. Empty, it is one line; it grows with its text. Before data the placeholder reads `paste a table or drop a file`. A placeholder too long for the line is cut, with an ellipsis on a desktop browser but without one on a phone (owner, 2026-11-08), so below `sm` the placeholders with data are short: `ask or say what to plot` before the library's first plot, `ask a question or a change` after it. The wider screen keeps its longer words.
  - **Width**: from `sm` up the box and the plot button share one line, the button at the right end, as wide as its longest name; a row too narrow for both wraps the button to a line of its own at the right end. Below `sm` (the page's phone width, `PHONE_QUERY`) the row stacks them (owner, 2026-11-07): the box takes the whole line, so its placeholder reads at 390px, and the plot button stands under it at the full width, in the same size. The order stays box first, then the button, on screen, in the DOM and for Tab.
- **Status line**: the frame's foot, `>>> step N of 2 · …`, in mono at 13px and `--ink-soft`; the `>>>` is a terminal prompt glyph in the one brand green `#009E73` in both themes (§4.4, item 9), as in the plot-of-the-day terminal, and hidden from screen readers. It replaces the step header and the step lines above the message box, and it is the plot button's description: after the step it names what the button waits for, the decisions a plot after a switch keeps, the plot that runs with the working line's clock (`drawing your plot · 0:42 · usually 1–3 min`, on a phone `drawing · 0:42 · usually 1–3 min`; the clock counts on past the usual time unchanged, runs only once the run left the queue, and is hidden from screen readers, so the button's description reads `drawing your plot · usually 1–3 min`), the line of the admin fan-out while it holds the box, or the confirmed data by its card's number and its shape (`data v3 fits · 48 rows · 4 columns`; the page never shows the server's version number, which starts over with every paste). At its right end stand the actions that are not the step's, as quiet buttons in the line's size (44px targets at phone width): `.stop()` while a run is in progress, framed in the error red with its words in `--ink-soft` (red text at 13px reads about 2.9:1 on the dark page; the red turns the words on hover), a button of its own that Tab reaches, `.start_over()` once the library has a plot (since 2026-11-08 also in step 1 beside `plot the new data`, which may change the latest plot instead), and `.feedback()` before the first plot, whose form opens above the line. When the run ends while `.stop()` holds the focus, the focus moves to the message box. A hidden polite region beside it announces the step when it changes.
- **Notice**: the experimental notice stands above the frame as one muted line, `// experimental AI · answers can be wrong ⓘ`, right-aligned from `sm` up and at the left at phone width, in `--ink-soft` at 13px, for every user (for an admin too since 2026-11-06). No coloured rule and no box: the words carry it, and the ⓘ keeps the details.
- **Not inside the frame**: the admin fan-out's panel (`.plot_all()`) stands below it, since its sessions are not this chat's.
- **One page for everyone** (owner, 2026-11-06): the admin's chat looks and behaves exactly like a visitor's, so the owner never misses what a visitor meets. The page detects the admin and only picks the API it calls; the limits differ on the server, and the fan-out to every library is the one admin feature. Every admin extra sits behind **one admin-only element**, the admin menu (`AdminMenu.tsx`): a dropdown chip like the library and language ones, `admin ▾` (`admin · as visitor ▾` in the visitor's view, `admin · expired ▾` after an expired admin session), at the header row's right end, where the `⋯` menu stood. Its popover holds `# heading` sections: the fan-out toggle `all 15 libraries` (on, the library chip reads `all 15 libraries ▾`), `.save()` with its data box, the toggle `view as visitor`, and the admin's diagnostics; after an expired session it holds the line that says so, with the link to `/debug`. Since 2026-11-09 two more sections join it, never elsewhere on the page: the running turn's progress grid (`ProgressTimeline.tsx`, the rounds and steps the working line sums up, also in the visitor's view), and on the admin lane only the meters, `now 2 runs · today 62 %` with a small bar for the share: the runs in flight from `/status`, and the share of the day budget's weighted tokens from `/budget`, the debug page's share too. Opening the menu reads both again, also during a run, when that answer feeds the meters alone and never the tab's mood. The notice, the feedback form's consent line, its unticked data box and every error text are the same for both; `AgentChatPage.parity.test.tsx` fails on any other difference.

---

## 8. Animation

Restrained. Five categories.

### 8.1 Page Load

Hero box rises from 8px below with opacity transition:

```css
@keyframes rise {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
```

Staggered via `animation-delay`:

- Eyebrow (`— by Markus Neusinger`, below `md` with `the open plot catalogue` on the line above): 0s
- H1 line 1 (`any.plot()`): 0.1s
- H1 line 2 (`— any library.` script): 0.1s
- Subtitle (`one spec · every library · always current.`): 0.15s
- Intro paragraph: 0.2s
- Tagline (TypewriterText, typed at ~68ms/char; cursor fades 2.5s after done): 0.25s
- CTAs: 0.3s
- Plot-of-the-day terminal panel (right column): 0.3s

Total initial cascade: ~0.8s, plus the tagline types for another ~1.4s. The TypewriterText effect on the tagline is what makes the hero feel like code being written out; no per-line triplet animation anymore.

### 8.2 Hero Cursor (Blinking)

The block cursor at the end of `make it yours._▌` blinks indefinitely:

```css
.hero .cursor {
  display: inline-block;
  width: 0.6em;
  height: 1em;
  background: var(--imprint-green);
  vertical-align: -0.1em;
  animation: blink 1s steps(2) infinite;
}
@keyframes blink { 50% { opacity: 0; } }
```

Use `steps(2)` rather than a smooth ease — terminal cursors are square-wave, not sinusoidal. A fading cursor reads as decorative; a square-blinking one reads as terminal.

### 8.3 Optional: Hero Typing Animation

For the page-load sequence, the triplet lines may type themselves character-by-character at ~40 chars/second, with the cursor following the typed character. Disable on `prefers-reduced-motion` and on subsequent visits (cookie-flag the first visit). If implemented, the staggered delays in §8.1 are replaced by sequential typing completion.

```css
@media (prefers-reduced-motion: reduce) {
  .hero .typed { animation: none !important; }
  .hero .cursor { animation: none; opacity: 1; }
}
```

### 8.4 Hover States

All transitions use 0.15–0.3s with `cubic-bezier(0.4, 0, 0.2, 1)`. Never use default `ease` — it's too linear for modern motion.

### 8.5 Side Plot Stacks (Ultrawide Hero)

The vertical plot stacks flanking the hero box on ultrawide viewports auto-scroll continuously:

```css
.hero-flank {
  display: none;            /* hidden by default */
  height: 100vh;
  overflow: hidden;
  mask-image: linear-gradient(to bottom, transparent, black 10%, black 90%, transparent);
}
@media (min-width: 1600px) {
  .hero-flank { display: block; }
}
.hero-flank__track {
  display: flex;
  flex-direction: column;
  gap: 16px;
  animation: flank-scroll 60s linear infinite;
}
@keyframes flank-scroll {
  from { transform: translateY(0); }
  to   { transform: translateY(-50%); }    /* track contains plots×2; loops seamlessly */
}
.hero-flank:hover .hero-flank__track { animation-play-state: paused; }
```

- Two stacks, one each side of the hero box
- Each stack: 8–12 plot thumbnails sampled randomly from the catalog at page load
- Top/bottom 10% fade to transparent (mask-image) so plots dissolve in/out rather than hard-cutting
- Hover anywhere on a stack pauses the scroll (so the user can click through to a plot)
- Disabled on `prefers-reduced-motion`

### 8.6 Palette Strip Interaction

The palette strip at the bottom responds to hover: normal state is even distribution; while a color is hovered, the strip shrinks the other colors to `flex: 0.6` and expands that color to `flex: 3` (`LabelledPaletteStrip` in `app/src/pages/LandingPage.tsx`). Playful detail that invites interaction without being necessary.

Each color's name sits in the same column as the color, so it moves with it. While one color is expanded, only that color's name shows, because a contracted column is narrower than most names. The columns have no minimum width (`min-width: 0`), so all eight fit a 320 px phone. Keyboard focus on a color expands it and shows its hex, as a hover does. On a touch screen the strip relies on the browser's hover emulation: where a tap leaves the tapped color hovered, as mobile browsers commonly do, it stays expanded until the next tap elsewhere. Under `prefers-reduced-motion` the strip changes without transitions.

```css
.palette-strip .sw { flex: 1; min-width: 0; transition: flex 0.3s cubic-bezier(0.4, 0, 0.2, 1); }
.palette-strip:is(:hover, :has(:focus-visible)) .sw { flex: 0.6; }
.palette-strip .sw:is(:hover, :has(:focus-visible)) { flex: 3; }
@media (prefers-reduced-motion: reduce) { .palette-strip .sw { transition: none; } }
```

---

## 9. Plot Style

### 9.1 Color Defaults

- **First series = brand color (`#009E73`)**. Always. This is the single most important consistency rule.
- **Neutral (semantic anchor)** is reserved for aggregates, totals, reference lines. Don't use it for a normal category — it sits outside the categorical pool by design.
- **WCAG caveat:** on the light plot surface `#FAF8F1`, lavender (2.70), cyan (2.15), lime (2.24), and amber (1.52) fall below WCAG 2.1 SC 1.4.11's 3:1 minimum, with ochre just above it (3.09). On the dark plot surface `#1A1A17`, matte red (2.71) and rose (2.80) fall below it, with blue just above (3.09). Add a 1px ink-color stroke on affected series when the chart is small or accessibility-strict — see the outline pattern in [palette-variants/v3/decision-rationale.md](palette-variants/v3/decision-rationale.md#contrast-caveats--the-outline-pattern), whose table was computed on other surfaces.

### 9.2 Non-categorical Data

imprint is a **categorical** palette — it's for distinct categories, not ordered or continuous data. For other data types, anyplot ships two palette-derived cmaps. Unlike the categorical hues, each has its own stops per theme and per use: **fields** for colored cells that fill the plot (heatmaps, spectrograms, filled contours, maps, tiles), and **marks** for colored points, lines, outlines, and bars that sit on the page. The stops are listed in [`prompts/default-style-guide.md`](../../prompts/default-style-guide.md) ("Continuous Data") and in `core/palette.py`.

- **`imprint_seq` (sequential)**: through brand green, with the hue turning from lime through green and blue to lavender from low to high values. Use for single-polarity continuous data (intensity, magnitude, density, single-polarity heatmaps). In both themes high values stand out from the page and low values recede into it, so the ramp runs light → dark on the light page and dark → bright on the dark page. The fields ramps span the wider lightness range; every color of the sequential marks ramps keeps 3:1 against its page, and on a dark map also against a land fill close to the page.
- **`imprint_div` (diverging)**: matte red ↔ midpoint ↔ blue. Use when the data has a meaningful midpoint (correlations, residuals, signed deviations). For fields the midpoint is the page — `#FAF8F1` on cream bg, `#1A1A17` on dark bg; for marks it is a grey that keeps at least 3:1 against the page, level with the poles — the `muted` anchor `#6B6A63` on cream bg, `#686762` on dark bg — so marks near the midpoint don't vanish against the page and the extremes lead. On dark bg the `muted` ink `#A8A79F` would outshine the poles; `#686762` is a stop of this ramp only, not a palette color.

Whatever a ramp colors is drawn opaque, unless the spec asks for the ground to show through. Where a spec asks for translucent lines, the opacity falls from 1 at the low end to the spec's alpha. Lines and points on a map take the marks ramp, and a dark map's land fill stays close to the page, so the ramp's low end stays visible against the land.

A label on a colored fill (a bar segment, a heatmap cell, a shaded region) takes whichever of the theme's two inks contrasts more with the fill as drawn, never the fill's own hue, or a halo carries it. In practice the light ink goes only on dark fills, and mid-tone fills such as brand green take the dark ink. [`prompts/default-style-guide.md`](../../prompts/default-style-guide.md) ("Continuous Data") holds the full rule.

Don't reach for the categorical palette on continuous data — a categorical palette on continuous data produces misleading banding artifacts. And don't substitute viridis/cividis/BrBG/jet/hsv/rainbow either; palette identity is part of the brand.

### 9.3 Plot Container Surfaces

Plot containers use `--bg-surface` with a 1px border (`rgba(0,0,0,0.08)` on light, `rgba(255,255,255,0.08)` on dark) and 12–24px border-radius depending on context. The subtle elevation differentiates plots from page content without harsh boundaries.

### 9.4 Validation

Every palette change should be validated against:

- **Deuteranopia** (red-green confusion, most common CVD, ~6% of men)
- **Protanopia** (red-weak, ~1% of men)
- **Tritanopia** (blue-yellow confusion, rare but important)

Recommended tools:

- [Viz Palette](https://projects.susielu.com/viz-palette) — interactive CVD simulator for palettes
- [Coblis](https://www.color-blindness.com/coblis-color-blindness-simulator/) — upload a plot image, see all three simulations
- [Sim Daltonism](https://michelf.ca/projects/sim-daltonism/) — macOS system-wide CVD simulator
- [Colour Science for Python](https://www.colour-science.org/) — programmatic access to Machado et al. (2009) simulation matrices

For algorithmic palette generation beyond imprint, see Petroff (2021) — a more recent palette optimized with numerical solvers in the CAM02-UCS perceptual color space.

### 9.5 Implementation Reference

The palette is exposed in the Python library as:

```python
from core.palette import palette, IMPRINT

# full categorical pool as list
IMPRINT                         # ["#009E73", "#C475FD", "#4467A3", "#BD8233", ...]

# by hue name
palette.green                   # "#009E73"  (slot 0, brand)
palette.lavender                # "#C475FD"  (slot 1)
palette.blue                    # "#4467A3"  (slot 2)
palette.red                     # "#AE3030"  (slot 4, deferred semantic anchor)
# ...

# semantic anchors outside the categorical pool
palette.amber                   # "#DDCC77"  (warning / caution)
palette.neutral("light")        # "#1A1A17"  (totals / baseline — adaptive)
palette.neutral("dark")         # "#F0EFE8"
palette.muted("light")          # "#6B6A63"  (other / rest — adaptive)
palette.muted("dark")           # "#A8A79F"

# semantic-role aliases
palette.semantic.bad            # → red
palette.semantic.warning        # → amber
palette.semantic.info           # → cyan

# continuous ramps — (position, hex) stops, low → high, per theme and per use
from core.palette import diverging, diverging_stops, register_with_matplotlib, sequential, sequential_stops
sequential_stops("dark", "marks")   # ((0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF"))
diverging_stops("light", "marks")   # ((0.0, "#AE3030"), (0.5, "#6B6A63"), (1.0, "#4467A3"))
sequential("light")                 # matplotlib cmap "imprint_seq_light" (fields)
diverging("dark", "marks")          # matplotlib cmap "imprint_div_marks_dark"
register_with_matplotlib()          # registers all eight by name, plus "imprint_seq" (light fields)
```

For CSS:

```css
:root {
  --imprint-green:    #009E73; /* slot 0 — brand */
  --imprint-lavender: #C475FD; /* slot 1 */
  --imprint-blue:     #4467A3; /* slot 2 */
  --imprint-ochre:    #BD8233; /* slot 3 */
  --imprint-red:      #AE3030; /* slot 4 — semantic anchor */
  --imprint-cyan:     #2ABCCD; /* slot 5 */
  --imprint-rose:     #954477; /* slot 6 */
  --imprint-lime:     #99B314; /* slot 7 */

  /* semantic anchors */
  --imprint-amber:    #DDCC77; /* warning (fixed) */
  /* neutral + muted are aliased to --ink and --ink-muted which flip per theme */
}
```

---

## 10. Anti-patterns

### 10.1 Visual

- **Gradients**: especially purple-to-blue SaaS gradients. The palette is categorical; continuous gradients would undermine its logic.
- **Glass morphism / backdrop-blur**: too trendy, breaks the paper metaphor.
- **Tech-startup illustrations**: isometric figures, 3D renders, hand-drawn doodles — all wrong register.
- **Parallax effects or hero videos**: too heavy for a content-first site. Layout should feel instantly complete.
- **Badge-heavy UI**: "NEW!" badges, notification dots, progress indicators competing for attention. Reserve attention for plots. The agent chat's mood dot on its tab (§7.9) is no notification dot: it is a status glyph beside the word that carries the state, in the label's own size, and it asks for nothing.
- **Pure white or pure black backgrounds**: harsh, removes the warmth, makes plots look awkward against them.
- **Branded loading spinners**: a plain loading indicator is fine. A branded animated logo is overkill. The site's own loader, `LoaderSpinner` (three dots: a resting pair in the warm gray of muted text, `--ink-muted`, which follows the theme, and a runner that turns imprint green while it travels across them and grows; green and ochre until 2026-11-04), is that plain indicator: the plots gallery shows it while it loads, and since 2026-11-04 the agent chat shows its inline size beside the words of a wait that takes seconds (the session's opening, the working line at the thread's foot, a parse or a file read); its dots stand still under `prefers-reduced-motion`, the runner green beside the gray pair.
- **Generic stock imagery**: no isometric illustrations, no people high-fiving, no laptop-on-desk hero shots. Plots are our imagery.
- **A second typeface**: no Space Grotesk, no Poppins, no Fraunces, no Inter. MonoLisa is the only face; italic + `ss01` is the only "second voice." Reaching for a serif for warmth or a sans for legal text undoes the single-face discipline.

### 10.2 Brand

- **Overclaiming**: "The best plotting catalogue." We're not. We're a plotting catalogue. Let readers decide if it's best.
- **Tech-hype vocabulary**: "Supercharge", "unlock", "revolutionary", "game-changing", "AI-powered." All out.
- **Fake urgency**: "Don't miss out!" "Get started today!" — we're not selling anything.
- **Inconsistent casing**: headings that alternate between Title Case and lowercase within the same context look like nobody decided.
- **Testimonials from non-existent users**: we don't need social proof theatre.
- **Cookie banners beyond what's legally required**: we don't track users. The privacy footer says so.

### 10.3 Color

- **Lavender (`#C475FD`), cyan (`#2ABCCD`), rose (`#954477`), or lime (`#99B314`) in UI chrome.** These are plot-only colors. Using them in navigation or buttons breaks the color hierarchy.
- **Brand green in backgrounds, body text emphasis, or non-logo icons.** Reserve the green for the approved contexts (§4.4).
- **Categorical palettes on continuous data.** Use `imprint_seq` (single-polarity) or `imprint_div` (diverging) instead — see §9.2.

---

## 11. Reference Files & Implementation

The design system is implemented across:

- **HTML reference (full mockup)**: `mockups/landing.html` — single-file reference with all sections, SVG plots, and animations
- **Theme tokens (frontend)**: `app/src/theme/tokens.ts` (design tokens: colors, statusInk, typography, spacing, headingStyle, subheadingStyle, textStyle, tableStyle, codeBlockStyle) and `app/src/theme/create-theme.ts` (MUI theme composition), both re-exported via `src/theme`; `app/src/theme/palette.ts` (MUI's light and dark palette)
- **Palette (Python library)**: `anyplot.palette` — see §9.5

**Reference CSS skeleton:**

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>anyplot.ai — any library. one plot.</title>
  <link rel="preconnect" href="https://storage.googleapis.com" crossorigin>
  <!-- MonoLisa Code preloads, as in app/index.html: Basic Latin upright, Basic Latin italic (the script voice, ss01), Latin-1 Supplement (ä ö ü ß) -->
  <link rel="preload" href="https://storage.googleapis.com/anyplot-static/fonts/v3/code/0-MonoLisaCode-normal.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="https://storage.googleapis.com/anyplot-static/fonts/v3/code/1-MonoLisaCode-italic.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="https://storage.googleapis.com/anyplot-static/fonts/v3/code/2-MonoLisaCode-normal.woff2" as="font" type="font/woff2" crossorigin>
  <style>
    :root {
      /* imprint palette — 8 categorical hues + 3 semantic anchors */
      --imprint-green:    #009E73; /* slot 0 — brand */
      --imprint-lavender: #C475FD; /* slot 1 */
      --imprint-blue:     #4467A3; /* slot 2 */
      --imprint-ochre:    #BD8233; /* slot 3 */
      --imprint-red:      #AE3030; /* slot 4 — semantic anchor */
      --imprint-cyan:     #2ABCCD; /* slot 5 */
      --imprint-rose:     #954477; /* slot 6 */
      --imprint-lime:     #99B314; /* slot 7 */
      --imprint-amber:    #DDCC77; /* warning anchor (fixed) */

      /* Surfaces — warm off-white, not pure #fff */
      --bg-page:     #F5F3EC;
      --bg-surface:  #FAF8F1;
      --bg-elevated: #FFFDF6;

      /* Warm-tinted grays — all pass WCAG 2.1 AA on the surfaces above */
      --ink:         #1A1A17;
      --ink-soft:    #4A4A44;
      --ink-muted:   #6B6A63;
      /* Status inks: words and glyphs. The palette hexes are fills. */
      --ink-success: #007A59;
      --ink-warning: #7A5C10;
      --ink-error:   #AE3030;
      --rule:        rgba(26, 26, 23, 0.15);

      /* Typography — MonoLisa Code only. serif/sans aliased for compatibility. */
      --serif: 'MonoLisa Code', 'MonoLisa Fallback', Consolas, Menlo, Monaco, monospace;
      --sans:  'MonoLisa Code', 'MonoLisa Fallback', Consolas, Menlo, Monaco, monospace;
      --mono:  'MonoLisa Code', 'MonoLisa Fallback', 'JetBrains Mono', Consolas, monospace;

      /* Layout */
      --gutter: 24px;
      --max: 1240px;
    }

    /* Dark theme — toggled by .theme-dark on <body> */
    .theme-dark {
      --bg-page:     #121210;
      --bg-surface:  #1A1A17;
      --bg-elevated: #242420;
      --ink:         #F0EFE8;
      --ink-soft:    #B8B7B0;
      --ink-muted:   #A8A79F;
      --ink-success: #009E73;
      --ink-warning: #DDCC77;
      --ink-error:   #E57373;
      --rule:        rgba(240, 239, 232, 0.15);
    }

    /* Global: enable ss01 so any italic text renders as the script variant. */
    html { font-feature-settings: "ss01"; }

    body {
      font-family: var(--mono);
      background: var(--bg-page);
      color: var(--ink);
      font-size: 16px;
      line-height: 1.5;
      transition: background 0.3s, color 0.3s;
    }
  </style>
</head>
<body>
  <!-- Content goes here. See full reference file for complete markup. -->
</body>
</html>
```

---

## 12. Channels & Voice Adaptation

**Website.** Voice as described in §3.4–3.6 — precise, understated, lowercase default. The landing page reads more like a journal essay than a product pitch.

**GitHub README.** Slightly more technical. Use lowercase headings for a consistent feel. Include: logo at top (SVG), one-paragraph description, installation instructions (first thing below the description), quick-start code example, link to documentation, license and citation. Do not include badges for every CI status; that's noise. Only include badges that carry real information.

**Documentation (docs.anyplot.ai).** More formal than the marketing site. Follow the same visual style but with denser information layouts. Code blocks dominate. Each function has: one-line description, parameters table, at least one example, related functions (see-also).

**Social media.** Rare. We're not a company that needs to post daily. Use social channels for: announcing new library support, pointing to particularly interesting examples, linking to related technical writing. Tone: informational, not promotional. Include a plot image whenever possible. Avoid self-reference ("check out our new...") — state the thing itself ("matplotlib now supports...").

**Academic citation:**

```
anyplot.ai. (2026). A catalogue of Python plotting examples
across multiple libraries. https://anyplot.ai
```

Eventually, once the project is mature, consider writing a JOSS (Journal of Open Source Software) paper so there's a formal citation target.

**Non-web visual identity:**

- **GitHub profile images**: square variant of the logo: `any.plot()` in MonoLisa Bold, centered, on warm off-white background (`#FAF8F1`). Green dot at `#009E73`. Maintain 1em padding from edges.
- **OG / Twitter card images**: 1200×630px. Top-left: `anyplot.ai` logo in MonoLisa Bold. Center-left: page title in MonoLisa — bold upright for the subject, italic + ss01 script for one accent word. Center-right: representative plot screenshot or palette strip. Bottom: minimal meta in mono.
- **Presentations**: black or warm off-white backgrounds. MonoLisa throughout — upright for body, italic-script for section dividers. Brand green only for emphasis. Every plot in the deck uses imprint.
- **T-shirts / merch (if ever)**: dark t-shirt, `any.plot()` in white with green dot, centered on chest. No taglines, no URLs, no GitHub handles. One variant only.

---

## 13. Reference Points

Aesthetic directions we drew from:

- **observablehq.com** — scientific, plot-centered, monospace details
- **arXiv preprints** — the "considered paper" feel we're targeting
- **Wes Anderson film posters** — for the principle of warm neutrals with sparing, saturated color accents
- **The New York Times' interactive features** — for the editorial layout rhythm
- **Vercel's documentation** — for the clean monospace-heavy technical pages

What we explicitly didn't borrow from:

- Generic SaaS landing pages (Stripe, Linear, Notion)
- AI startup aesthetics (Anthropic site, OpenAI site, HuggingFace)
- Tech-product marketing pages (Vercel's homepage, specifically — too dense with features)

---

## 14. Academic References

1. Okabe, M. & Ito, K. (2008). *Color Universal Design (CUD): How to make figures and presentations that are friendly to colorblind people.* Jikei Medical School / University of Tokyo. [https://jfly.uni-koeln.de/color/](https://jfly.uni-koeln.de/color/)

2. Wong, B. (2011). *Points of view: Color blindness.* Nature Methods 8, 441. [https://doi.org/10.1038/nmeth.1618](https://doi.org/10.1038/nmeth.1618) — extends Okabe-Ito with publication-specific usage guidelines.

3. Machado, G. M., Oliveira, M. M. & Fernandes, L. A. F. (2009). *A physiologically-based model for simulation of color vision deficiency.* IEEE Transactions on Visualization and Computer Graphics 15(6), 1291–1298. — the simulation model used by most modern CVD validators.

4. Petroff, M. A. (2021). *Accessible Color Sequences for Data Visualization.* arXiv:2107.02270. — modern alternative using CAM02-UCS optimization; relevant if green is not a required anchor.

5. Brewer, C. A. (2003). *ColorBrewer in Print: A Catalog of Color Schemes for Maps.* Cartography and Geographic Information Science 30(1). [https://colorbrewer2.org](https://colorbrewer2.org) — the gold standard for cartographic color schemes, useful for reference beyond categorical palettes.

6. van der Walt, S. & Smith, N. (2015). *A Better Default Colormap for Matplotlib.* SciPy 2015. — the paper behind `viridis`, the recommended sequential colormap.

---

## Maintenance

This document is the canonical design system reference. Deviations should be discussed and either:

1. Rejected (system holds)
2. Accepted as one-off exceptions (documented inline in code with a comment)
3. Accepted as new standards (this document is updated)

Option 3 is the healthy path for small refinements. This is a living document, not a contract.

*Last updated: 2026.*
