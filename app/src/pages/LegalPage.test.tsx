import { fireEvent, render as rtlRender } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

import { ThemeProvider } from '@mui/material/styles';

import { MAX_QUERY_LENGTH, normalizeQuery } from 'src/hooks/useAnalytics';
import { LegalPage } from 'src/pages/LegalPage';
import { FEEDBACK_CONSENT } from 'src/sections/agent-chat/lane';
import { UNVERIFIED_HINT } from 'src/sections/stats/sharedLinks';
import { render, screen, within } from 'src/test-utils';
import { theme } from 'src/theme';

const trackEvent = vi.fn();
vi.mock('src/hooks', () => ({
  useAnalytics: () => ({
    trackEvent: (...args: unknown[]) => trackEvent(...args),
  }),
}));

/** The about page's stand-in: the address the redirect lands on. */
function Where() {
  const { pathname, hash } = useLocation();
  return <output data-testid="where">{`${pathname}${hash}`}</output>;
}

describe('LegalPage', () => {
  it('renders all section headings', () => {
    render(<LegalPage />);

    const headings = screen.getAllByRole('heading');
    const headingTexts = headings.map(h => h.textContent);

    expect(headingTexts).toContain('legal notice');
    expect(headingTexts).toContain('privacy policy');
    // The stack, the source and the running costs moved to the about page (AboutPage.test.tsx).
    expect(headingTexts).not.toContain('transparency');
    expect(document.getElementById('transparency')).toBeNull();
  });

  it('keeps the legal notice to operator, contact and disclaimer', () => {
    render(<LegalPage />);

    // The photo and the other projects moved to the about page's "who built it".
    expect(document.querySelector('img')).toBeNull();
    expect(screen.queryByText('other projects')).not.toBeInTheDocument();
    expect(screen.getByText('operator')).toBeInTheDocument();
    expect(screen.getByText('contact')).toBeInTheDocument();
    expect(screen.getByText('disclaimer')).toBeInTheDocument();
  });

  it('leads an in-app link to /legal#transparency on to the about page', async () => {
    rtlRender(
      <ThemeProvider theme={theme}>
        <MemoryRouter initialEntries={['/legal#transparency']}>
          <Routes>
            <Route path="/legal" element={<LegalPage />} />
            <Route path="/about" element={<Where />} />
          </Routes>
        </MemoryRouter>
      </ThemeProvider>
    );

    expect(await screen.findByTestId('where')).toHaveTextContent(/^\/about#transparency$/);
  });

  it('renders operator information', () => {
    render(<LegalPage />);

    const nameMatches = screen.getAllByText(/Markus Neusinger/);
    expect(nameMatches.length).toBeGreaterThan(0);
    expect(screen.getByText(/Visp, Switzerland/)).toBeInTheDocument();
  });

  it('renders contact email link', () => {
    render(<LegalPage />);

    const emailLinks = screen.getAllByRole('link', { name: 'admin@anyplot.ai' });
    expect(emailLinks[0]).toHaveAttribute('href', 'mailto:admin@anyplot.ai');
  });

  it('renders Plausible as analytics provider', () => {
    render(<LegalPage />);

    const plausibleLinks = screen.getAllByText(/Plausible/);
    expect(plausibleLinks.length).toBeGreaterThan(0);
  });

  // The privacy section's load-bearing claims, each pinned where it is true.
  // A shortening pass is exactly what drops a qualifier — "30 days" silently
  // spreading over a store that has no timer, or the objection right losing
  // the condition that makes it one.
  it('names who is responsible, why the processing is allowed and the whole set of rights', () => {
    render(<LegalPage />);

    expect(screen.getByText('who is responsible')).toBeInTheDocument();
    expect(screen.getByText('Markus Neusinger (see above).')).toBeInTheDocument();
    // Each basis named in words with what it covers, one point each; consent given at the send
    // and withdrawable. Anchored, so no point and no qualifier can fall off. The search list's
    // purpose has its basis there: the interest in seeing what the catalogue lacks.
    expect(screen.getByText('why this is allowed')).toBeInTheDocument();
    expect(screen.getByText(/a legitimate interest in protecting the site/)).toHaveTextContent(
      /^• a legitimate interest in protecting the site, counting its readers, seeing what its catalogue lacks, and the assistant's telemetry and limits\s*• your request: making the plot you ask the data assistant for\s*• your consent to a feedback case: you give it when you send it and can withdraw it at any time by asking$/
    );
    // Every right, the objection with the condition that makes it one, the address to write to,
    // that a feedback case can go early, what lets me find an entry, that a log line cannot be
    // deleted one by one and when it expires, and how long the database's automatic backups keep
    // a deleted entry: the whole paragraph, so no clause can fall off its end. The log periods are
    // the ones the server logs' row and the machine readers' and telemetry rows give; the backups'
    // "about 30 days" are the Cloud SQL retention of 30 daily backups in
    // docs/reference/database.md ("Automated backups"), which counts backups, not days.
    const rights = screen.getByText(/you can ask what is stored about you/);
    expect(rights).toHaveTextContent(
      /^you can ask what is stored about you and have it corrected, erased or restricted, object to the processing for a reason specific to your situation, and complain to a data protection authority\. a few lines to admin@anyplot\.ai are enough, also to have a feedback case deleted early\. tell me what you sent and roughly when, or the contact you typed, so I can find it\. log lines cannot be deleted one by one: they expire after 30 days \(server logs\) or 180 days \(machine reads, assistant telemetry\)\. the database's automatic backups keep a deleted entry for about 30 days\.$/
    );
    expect(within(rights).getByRole('link', { name: 'admin@anyplot.ai' })).toHaveAttribute(
      'href',
      'mailto:admin@anyplot.ai'
    );
    // Plain words, without the wording or the article numbers of legal texts, and without naming
    // the laws themselves.
    const privacy = document.getElementById('privacy') as HTMLElement;
    for (const term of [
      /Art\.\s*\d/,
      /legal bases/,
      /controller/,
      /supervisory/,
      /particular situation/,
      /on grounds relating/,
      /GDPR/,
      /data protection law/,
    ]) {
      expect(privacy.textContent, String(term)).not.toMatch(term);
    }
  });

  it('says in short what the site does not do right after who is responsible, then what the browser keeps', () => {
    render(<LegalPage />);

    // The block stands directly under "who is responsible", before the first row of what is
    // processed. Its heading is neutral because every point under it starts with "no": a heading
    // that negates too would read as the opposite.
    const who = screen.getByText('who is responsible');
    expect(screen.queryByText('what I do not do')).toBeNull();
    const notDone = screen.getByText('in short');
    expect(who.nextElementSibling?.nextElementSibling).toBe(notDone);
    // Three short points and nothing else in them.
    const points = notDone.nextElementSibling as HTMLElement;
    expect(points).toHaveTextContent(
      /^• no cookies for visitors unless Cloudflare's bot check stops you first\s*• no accounts, and no name or email unless you type one\s*• no ai training on what you send$/
    );
    // What the browser keeps and which cookies there can be stand in a paragraph of their own
    // below the points, every item of the storage list included. A visitor's come from a
    // Cloudflare challenge (infra/cloudflare/README.md, "Precursor and Speed Brain"), the
    // exception the first point names. cf_clearance is an example and not a count, because
    // what else a challenge page sets was not measured.
    const storage = points.nextElementSibling as HTMLElement;
    expect(storage).toHaveTextContent(
      /^the browser's storage keeps UI settings, your plot votes, a release number, the random ids named here and Cloudflare Turnstile's own item\. if Cloudflare asks you to pass a bot check before a page opens, it sets its own strictly necessary security cookies, such as cf_clearance, which remembers that you passed\. I sign in through Cloudflare Access, which sets its own login cookie\.$/
    );
    expect(storage.nextElementSibling).toBe(screen.getByText('what is processed'));
    expect(document.getElementById('privacy')?.textContent).not.toMatch(/admins sign in/);
  });

  it('points from the disclaimer to the about page for how the examples are made', () => {
    render(<LegalPage />);

    const disclaimer = screen.getByText('disclaimer').nextElementSibling as HTMLElement;
    expect(disclaimer).toHaveTextContent(
      /^a personal portfolio project\. the plot examples are generated and maintained by ai workflows and meant as a starting point for your own data\. how that works, and my part in it: see about\. the code is provided "as is" under the MIT License; review it before production use\.$/
    );
    expect(within(disclaimer).getByRole('link', { name: 'about' })).toHaveAttribute(
      'href',
      '/about'
    );
  });

  it('gives each kind of data its own period and place, in its own row', () => {
    render(<LegalPage />);

    // Each row closes with one line on how long its data is kept and where it runs, so a reader
    // never meets the data in one place and its period much further down. The whole line is
    // pinned per row: the 30 days belong to the server logs only, the feedback entries and the
    // case rows have no timer at all, and the feedback IP hash is cleared only when the next
    // feedback arrives (api/routers/feedback.py `_clear_expired_ip_hashes`), not after a flat
    // "ten minutes". The machine-read lines and the share counters share a row, so their line
    // ties each period to its own store: up to 180 days in Logging and BigQuery, no time limit in
    // SQL. Cloudflare's place stands once, on its own row. `feedback` labels two rows, the
    // site's and the data assistant's.
    const keptLines: [string, number, string][] = [
      ['analytics', 0, 'where: Plausible Analytics (EU, proxied)'],
      [
        'server logs',
        0,
        'kept: 30 days · where: Google Cloud (Logging) in the Netherlands (europe-west4)',
      ],
      [
        'machine readers, shared links',
        0,
        'machine reads: up to 180 days (Logging, BigQuery) · shares: no time limit (SQL) · where: Google Cloud in the Netherlands (europe-west4)',
      ],
      ['cloudflare', 0, 'where: global, EU data centers for EU visitors'],
      [
        'feedback',
        0,
        'entries: until you ask to delete them · IP hash: cleared by the next feedback after ten minutes; its salt dies with the server instance · where: Google Cloud (SQL) in the Netherlands (europe-west4)',
      ],
      [
        'logs',
        0,
        'telemetry: up to 180 days · where: Google Cloud (Logging, BigQuery) in the Netherlands (europe-west4)',
      ],
      [
        'feedback',
        1,
        'case files: 180 days · case rows: until you ask to delete them · where: Google Cloud (Storage, SQL) in the Netherlands (europe-west4)',
      ],
      // The search list's period is `RETENTION_DAYS` in api/search_misses.py, which a Python test
      // reads off this page.
      [
        'searches without a hit',
        0,
        'kept: 180 days · where: Google Cloud (SQL) in the Netherlands (europe-west4)',
      ],
    ];
    const keptLineOf = (label: string, nth: number) =>
      (
        screen.getAllByRole('rowheader', { name: label })[nth].closest('tr') as HTMLElement
      ).querySelector('[data-kept-line]')?.textContent;
    // A no-break space ties each separator to the pair before it, so no wrap starts a line with
    // the dot.
    const tiedSeparator = `${String.fromCharCode(0xa0)}· `;
    for (const [label, nth, line] of keptLines) {
      expect(keptLineOf(label, nth), label).toBe(line.split(' · ').join(tiedSeparator));
    }
    // No other row carries such a line, so no period is borrowed by a row it does not belong
    // to; github states neither a period nor a place.
    expect(document.querySelectorAll('[data-kept-line]')).toHaveLength(keptLines.length);
    expect(keptLineOf('github', 0)).toBeUndefined();
    // Instead it says what can be undone: the username sits in the spec's `suggested` field, which
    // a pull request empties, while the issue and the git history stay public. The whole row, so
    // neither half can fall off.
    expect(screen.getByRole('row', { name: /^github\s/ })).toHaveTextContent(
      /^github\s*suggest a plot type there and your public username may be credited in its spec\. ask and I remove it; the public history keeps it\.$/
    );
    // The separate period and place tables are gone, their figures moved into the rows.
    expect(screen.queryByText('how long it stays')).not.toBeInTheDocument();
    expect(screen.queryByText('where it runs')).not.toBeInTheDocument();
    // The hosting place that holds for the whole site stays, word for word, as the sentence
    // before the transfers: it also places what no row does, such as the servers that hold a
    // session in memory. The transfers sentence itself stays word for word.
    expect(screen.getByText(/transfers outside Switzerland and the EU/)).toHaveTextContent(
      'hosting: Google Cloud (Run, SQL, Storage, Logging, BigQuery) in the Netherlands (europe-west4). Google Cloud and Cloudflare process data under their data processing terms, including their safeguards for transfers outside Switzerland and the EU.'
    );
    // Cloudflare's three roles (cdn, DDoS, the check) stand in its own row, not in the hosting
    // sentence, and its place stands once.
    expect(screen.getByRole('row', { name: /^cloudflare\s/ })).toHaveTextContent(
      /as the cdn, Cloudflare uses your IP address to rate-limit, filter bots and absorb DDoS attacks\./
    );
    expect(document.getElementById('privacy')?.textContent).not.toMatch(/cdn \/ ddos/);
    expect(screen.getAllByText(/EU data centers for EU visitors/)).toHaveLength(1);
    // The page states the current state only: no notes on what older entries still carry.
    expect(screen.queryByText(/before the move/)).not.toBeInTheDocument();
    expect(screen.queryByText(/unsalted/)).not.toBeInTheDocument();
  });

  // The private list of searches without a hit, each clause where the code bears it: the text is
  // normalised and cut (`normalizeQuery`, `normalize_query`), a row is a day, a text and a count
  // (`search_misses`), the list is the admin's (`/debug/search-misses`, with its delete), and the
  // period is `RETENTION_DAYS` (tests/unit/api/test_search_misses.py holds the page to it).
  it('describes the list of searches without a hit by what the code does', () => {
    render(<LegalPage />);

    const misses = document.getElementById('search-misses');
    // When a text is taken: no key sends it. The pause is `MISS_PAUSE_MS` (pinned to the two
    // seconds in searchMiss.test.ts), the other moment is the field's blur.
    expect(misses).toHaveTextContent(
      /when a gallery search finds nothing, two seconds after you stop typing or when you leave the field, its text \(lowercase, first 40 characters\)/
    );
    // Its case and cut held to the function that applies them before the text is sent.
    expect(misses).toHaveTextContent(`(lowercase, first ${MAX_QUERY_LENGTH} characters)`);
    expect(normalizeQuery('Scatter Plot')).toBe('scatter plot');
    expect(misses).toHaveTextContent(/is counted per day, so I see what the catalogue lacks/);
    // What the shared rule refuses is an `@` and a `:`, so an e-mail address and a link with its
    // scheme; a host name or a street address stays, and the row says so and asks.
    expect(misses).toHaveTextContent(
      /an e-mail address or a link with http:\/\/ is not kept; anything else you type may be, so please type no personal data\./
    );
    // "no IP address", as the other rows say it: a typed text can itself be a street address.
    expect(misses).toHaveTextContent(/a row holds no IP address and no time of day/);
    expect(misses).toHaveTextContent(/only timestamps could match one to the 30-day server logs/);
    expect(misses).toHaveTextContent(/so it is pseudonymous/);
    expect(misses).toHaveTextContent(/only I read the list, and I delete an entry on request/);
    // Its period and place stand on the row's own line, as on every other row (the kept-line
    // test pins the whole line).
    expect(misses?.querySelector('[data-kept-line]')).toHaveTextContent(
      /^kept: 180 days\s·\swhere: Google Cloud \(SQL\) in the Netherlands \(europe-west4\)$/
    );
    // The rule keeps out an e-mail address and a link with its scheme, not every address or link:
    // the row claims neither.
    expect(misses).not.toHaveTextContent(/nothing that looks like an address or a link/);
    // The search texts the app sent before the change are still stored at Plausible, but the
    // property that carried them is no longer shown on the public dashboard. The change shipped
    // within November 2026, so the month is included.
    expect(
      screen.getByText(
        /search texts sent up to and including november 2026 are still stored by Plausible, no longer shown/
      )
    ).toBeInTheDocument();
    expect(screen.queryByText(/still show there/)).not.toBeInTheDocument();
  });

  it('does not claim more privacy than the code delivers', () => {
    render(<LegalPage />);

    // The feedback widget asks for "Name or email (optional)", so the old
    // blanket "no personal data" was false — and so is any restatement of it:
    // an IP address, an IP hash and the feedback session id are personal data
    // whether or not you typed them, so the bullet promises only name/email.
    expect(
      screen.getByText(/no accounts, and no name or email unless you type one/)
    ).toBeInTheDocument();
    // Everything the feedback record actually holds, each field by its name, so a later trim
    // cannot quietly drop one, least of all the two identifiers a reader would care about most.
    // Then who reads it: the admin page's "copy prompt for Claude Code" button hands the message,
    // the page and the reaction to the coding assistant (src/utils/claudePrompt.ts), so the row
    // names that recipient, and #privacy must not claim a sole reader ("read only by").
    expect(screen.getAllByRole('row', { name: /^feedback\s/ })[0]).toHaveTextContent(
      /message, reaction, optional contact, page, your window size, user-agent and a random id that ties your own submissions together\. I read them, and when I work on one, its message, page and reaction can go to an ai coding assistant \(such as Claude Code by Anthropic\), which processes it under its provider.s own terms, outside the EU hosting named above, with training on what I send switched off\. a salted IP hash limits spam\./
    );
    expect(document.getElementById('privacy')?.textContent).not.toMatch(/read only by/);
    // The feedback's IP hash is salted; when it goes stands on the feedback row's second line.
    expect(screen.getByText(/a salted IP hash limits spam/)).toBeInTheDocument();
    // Plausible's real property is cookieless and identifier-free; that its script is only
    // served from this domain stands on the row's second line as "proxied".
    expect(
      screen.getByText(/no cookies, no cross-site id, no IP address kept/)
    ).toBeInTheDocument();
    // No event carries what a visitor typed any more (docs/reference/plausible.md, "Search"): the
    // gallery search's text goes to the private list instead. The search texts sent before the
    // change are still stored at Plausible and hidden from the public dashboard, so the row says
    // that, and no longer that a text is sent. The whole row, so neither can fall off its end.
    const analytics = screen.getByRole('row', { name: /^analytics\s/ });
    expect(analytics).toHaveTextContent(
      /^analytics\s*Plausible counts page views, searches, clicks, copies and downloads, only in aggregate, on a public dashboard: no cookies, no cross-site id, no IP address kept\. search texts sent up to and including november 2026 are still stored by Plausible, no longer shown\.\s*where: Plausible Analytics \(EU, proxied\)$/
    );
    expect(analytics).not.toHaveTextContent(/is sent too/);
    // The browser's storage is named, not hidden behind "no cookies".
    expect(screen.getByText(/your plot\s+votes, a release number/)).toBeInTheDocument();
    // Cloudflare's two uses stay apart: the cdn's use of your IP address, and the check that runs
    // only on the three actions. Turnstile, per Cloudflare's privacy addendum: what it reads, its
    // storage item, no cookie, and that Cloudflare uses the signals for itself, to improve the
    // check.
    const cloudflare = screen.getByRole('row', { name: /^cloudflare\s/ });
    expect(cloudflare).toHaveTextContent(
      /its Turnstile runs when you send feedback, rate a plot or open the data assistant, and checks that a browser, not a script, is asking\. for that it reads your IP address, user-agent and TLS fingerprint and keeps an item in your browser.s storage, with no cookie\. anyplot learns only whether the check passed\./
    );
    expect(cloudflare).toHaveTextContent(/user-agent and TLS fingerprint/);
    expect(cloudflare).toHaveTextContent(/keeps an item in your browser.s storage, with no cookie/);
    expect(cloudflare).toHaveTextContent(/anyplot learns only whether the check passed/);
    expect(cloudflare).toHaveTextContent(/on its own behalf, to improve the check/);
    expect(screen.getByText(/and Cloudflare Turnstile.s own\s+item/)).toBeInTheDocument();
    // The machine-read lines and the share counters share a row, and each tile on /stats links
    // its own anchor in it. #machine-readers wraps the whole cell; #shared-links is a block that
    // starts with its own name and runs to the end. So each anchor holds its own text, the
    // negative both kinds share, both periods and the place. Every request is a line, verified or
    // not, so the row claims no "verified only". What a line or a counter holds beyond that holds
    // nothing about a person and lives in docs/reference/machine-readers.md and
    // docs/reference/plausible.md.
    const machineReaders = document.getElementById('machine-readers') as HTMLElement;
    const sharedLinks = document.getElementById('shared-links') as HTMLElement;
    expect(machineReaders).toContainElement(sharedLinks);
    expect(machineReaders).toHaveTextContent(
      /^crawlers, ai assistants and mcp clients: one line per request\.\s*shared links:/
    );
    // What a share is (the tile's header says the legal page explains it) and what neither store
    // ever holds.
    expect(sharedLinks).toHaveTextContent(
      /^shared links: counts of the link previews that messengers and social networks fetch\. neither holds an IP address or a user-agent\./
    );
    for (const anchor of [machineReaders, sharedLinks]) {
      expect(anchor).toHaveTextContent(/neither holds an IP address or a user-agent\./);
      expect(anchor).toHaveTextContent(/machine reads: up to 180 days \(Logging, BigQuery\)/);
      expect(anchor).toHaveTextContent(/shares: no time limit \(SQL\)/);
      expect(anchor).toHaveTextContent(/where: Google Cloud in the Netherlands \(europe-west4\)/);
    }
    // The shares' "no time of day" is not stretched over the machine-read lines, which carry a
    // timestamp: it went with the other fields.
    expect(machineReaders).not.toHaveTextContent(/time of day/);
    // The page does not say why an unverified share is no verdict on it; the tile's hint on the
    // word "unverified" does, so it has to keep saying it.
    expect(UNVERIFIED_HINT).toMatch(
      /no verdict on a share: WhatsApp and Signal fetch the preview from the sender.s own phone/
    );
  });

  // The data assistant's section, each claim pinned with the qualifier that
  // makes it true: experimental (the heading), its terms of use on the
  // assistant's own page, training excluded under Google Cloud's terms, the ids
  // pseudonymous (not anonymous), and the data file unticked by default.
  it('describes the experimental data assistant without overclaiming', () => {
    render(<LegalPage />);

    // The chat's notice links "how the assistant works" here, so the row says what it does; its
    // terms of use (status, limits, the code's licence) stand on its own page, which the row names
    // and links.
    const whatItIs = screen.getByRole('row', { name: /^what it is\s/ });
    expect(whatItIs).toHaveTextContent(
      /^what it is\s*it adapts a catalogue plot to your data\. status, limits and your code: see the data assistant.s page\.$/
    );
    expect(
      within(whatItIs).getByRole('link', { name: "the data assistant's page" })
    ).toHaveAttribute('href', '/agent');
    // The terms that moved are gone from the privacy section, and so are their two rows. What
    // touches personal data stays: what the limits count on, the tab id and your IP address (the
    // ids row), what not to paste (the model row) and the limits as a reason in the bases sentence.
    const privacySection = document.getElementById('privacy') as HTMLElement;
    for (const moved of [
      /without warranty/,
      /results can be wrong/,
      /nobody checks them by hand/,
      /may pause it at any time/,
      /use it only with data you may share/,
      /unlawful content/,
      /automated requests/,
      /daily limits apply/,
      /a misuse can pause you/,
      /yours to use/,
      /Highcharts/,
      /Highsoft/,
    ]) {
      expect(privacySection.textContent, String(moved)).not.toMatch(moved);
    }
    expect(screen.queryByRole('rowheader', { name: 'limits' })).not.toBeInTheDocument();
    expect(screen.queryByRole('rowheader', { name: 'your code' })).not.toBeInTheDocument();
    // The per-tab limits and the pause after misuse count on the salted tab id, the per-network
    // limits on the salted address: both uses of an identifier, so the ids row names them while
    // the sentences that state the limits stand on the assistant's page.
    expect(screen.getByRole('row', { name: /^ids\s/ })).toHaveTextContent(
      /^ids\s*a random tab id stands in for you\. the per-tab limits and a pause after misuse go by that id, the per-network limits by your IP address\. both ids are salted with a value/
    );
    expect(
      screen.getByText(
        /served through Google Cloud Vertex AI in the EU under Google Cloud.s data processing terms/
      )
    ).toBeInTheDocument();
    expect(screen.getByText(/your prompts are not used for training/)).toBeInTheDocument();
    expect(
      screen.getByText(/don.t paste personal data you are not allowed to share/)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/lives in server memory only and is cleared after an hour idle/)
    ).toBeInTheDocument();
    // The renderer's answer cache has no idle timer of its own.
    expect(screen.getByText(/keeps its last 16 results in memory/)).toBeInTheDocument();
    expect(
      screen.getByText(/no content: never your text, data, column or file names\./)
    ).toBeInTheDocument();
    // Every kind of field by its name: event types, plot type and library record what a visitor
    // did and chose, so no category of "technical details" covers them. The language only as a
    // code, with rare ones folded into "other".
    expect(screen.getByRole('row', { name: /^logs\s/ })).toHaveTextContent(
      /telemetry holds event types, formats, sizes, plot type, library, language code \(rare ones as "other"\), attempts, defect ids, statuses, latencies and token counts\./
    );
    // A telemetry line holds no id of the request, yet for the 30 days the request's own log
    // lines are kept it can be matched to them: by its time, and exactly by its token counts,
    // which are the sums of that request's lines (docs/reference/agent-telemetry.md). The row
    // says so rather than leaving the match to the ids row's "only timestamps".
    expect(screen.getByRole('row', { name: /^logs\s/ })).toHaveTextContent(
      /for 30 days, the time or the token counts of a telemetry line could match it to the request that wrote it\./
    );
    // A public user's id is a salted random tab id that dies with the instance; only admins get the HMAC.
    expect(
      screen.getByText(
        /salted with a value that lives only as long as the server instance, in memory, never written down/
      )
    ).toBeInTheDocument();
    expect(screen.getByText(/keyed hash \(HMAC\)/)).toBeInTheDocument();
    // The 30-day server logs could only be joined by timestamp: pseudonymous, not anonymous.
    expect(
      screen.getByText(/only timestamps could match them to the 30-day server logs/)
    ).toBeInTheDocument();
    expect(screen.getByText(/so they are pseudonymous/)).toBeInTheDocument();
    // Nothing is kept without feedback: the condition opens the row, and "then" carries it into
    // both the bucket and the triage row. The box starts unticked, and leaving it so drops
    // data.csv only, while the profile sample stays. The triage row names both hashes it stores,
    // the tab id's and the session id's (api/agent_cases.py `build_case`, `session_hash`). The
    // cases are read in a session with the coding assistant (.claude/skills/triage-agent-cases,
    // "Read each case"), so the row names that recipient and what it reads, the run's details
    // (the row's pipeline fields, the config, the session and the turn records) included, and the
    // two hashes too: the listed rows and each case's manifest.json hold them
    // (.claude/skills/triage-agent-cases/casedb.py, api/agent_cases.py `build_case`).
    const caseRow = screen.getAllByRole('row', { name: /^feedback\s/ })[1];
    expect(caseRow).toHaveTextContent(
      /^feedback\s*only when you send feedback\. a private bucket then keeps the conversation, a profile of your data with its first 5 rows, and the plot.s code and images\. it keeps the whole data file only if you tick "# include data\.csv"; the box starts unticked, which leaves out that file only\. a triage row then keeps your reaction, message, hashes of your tab id and of the session id, and the run.s details\. I read the cases to fix what went wrong, also with ai coding assistants \(such as Claude Code by Anthropic\) and in test runs on other ai models: your reaction and message, the conversation, the data sample or file, the plot and its code, the run.s details and the two hashes\. those tools process a case under their providers. own terms, outside the EU route named above, with training on what I send switched off\./
    );
    // "No cookies" names its one exception for a visitor, Cloudflare's bot check; the one admin gets
    // Cloudflare Access's login cookie.
    expect(
      screen.getByText(/no cookies for visitors unless Cloudflare's bot check stops you first/)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/I sign in through Cloudflare Access, which sets its own login cookie\./)
    ).toBeInTheDocument();
    // Scope: the assistant's processing touches only the people who use it; the chat links here.
    // The heading says it, so no sentence repeats it under it.
    const heading = screen.getByText('only if you use the data assistant (experimental)');
    expect(heading).toHaveAttribute('id', 'assistant');
    // Where the assistant's model runs stands in its own row, under the heading that limits it
    // to those who use the assistant.
    expect(
      screen.getByRole('row', {
        name: /^the model\s*what you paste and write goes to Claude by Anthropic, served through Google Cloud Vertex AI in the EU/,
      })
    ).toBeInTheDocument();
    // The transfers.
    expect(screen.getByText(/transfers outside Switzerland and the EU/)).toBeInTheDocument();
    // Nothing sent trains a model. One person runs the site, so the list speaks in the first
    // person singular.
    expect(screen.getByText('in short')).toBeInTheDocument();
    expect(screen.queryByText(/what we do not do/)).not.toBeInTheDocument();
    expect(screen.getByText('no ai training')).toBeInTheDocument();
    expect(screen.getByText(/on what you send/)).toBeInTheDocument();
    // The server logs' purpose stands beside the data they hold.
    expect(screen.getByRole('row', { name: /^server logs\s/ })).toHaveTextContent(
      /IP address, URL and user-agent of each request, for security and debugging\./
    );
  });

  // The consent line under the chat's feedback form is where a visitor agrees, so it is pinned
  // whole, and it names the readers, the purpose and the period this page's row names: a change to
  // one without the other fails here.
  it("says in the chat's consent line what the data assistant's feedback row says", () => {
    render(<LegalPage />);

    expect(FEEDBACK_CONSENT).toBe(
      'sending stores this chat, its plots and a 5-row sample of your data for 180 days, and your message and reaction until you ask to delete them. the operator reads it to fix what went wrong, also with ai coding assistants and in tests with other ai models; tick the box to add the whole data file.'
    );
    const caseRow = screen.getAllByRole('row', { name: /^feedback\s/ })[1];
    for (const shared of [
      // Both periods: the case's files, and the triage row with the message and the reaction.
      'until you ask to delete them',
      'to fix what went wrong',
      'ai coding assistants',
      'other ai models',
      '180 days',
    ]) {
      expect(FEEDBACK_CONSENT).toContain(shared);
      expect(caseRow).toHaveTextContent(shared);
    }
  });

  // The chat links #assistant, the two tiles on /stats link #machine-readers and #shared-links.
  it.each(['assistant', 'machine-readers', 'shared-links'])(
    'opens a fresh load of /legal#%s at its place',
    anchor => {
      // The route is lazy, so the browser's own jump to the fragment finds nothing; the page
      // scrolls itself.
      const original = Element.prototype.scrollIntoView;
      const scrollIntoView = vi.fn();
      Element.prototype.scrollIntoView = scrollIntoView;
      try {
        rtlRender(
          <ThemeProvider theme={theme}>
            <MemoryRouter initialEntries={[`/legal#${anchor}`]}>
              <LegalPage />
            </MemoryRouter>
          </ThemeProvider>
        );
        expect(scrollIntoView).toHaveBeenCalledTimes(1);
        expect(scrollIntoView.mock.contexts[0]).toHaveAttribute('id', anchor);
      } finally {
        Element.prototype.scrollIntoView = original;
      }
    }
  );

  it('sends no event for an outbound link: the tracker script counts those itself', () => {
    const plausible = vi.fn();
    vi.stubGlobal('plausible', plausible);
    try {
      render(<LegalPage />);

      for (const name of ['markus-neusinger', '@MarkusNeusinger', 'MarkusNeusinger']) {
        const link = screen.getByRole('link', { name });
        expect(link).toHaveAttribute('href', expect.stringMatching(/^https:\/\//));
        fireEvent.click(link);
      }

      expect(plausible).not.toHaveBeenCalled();
    } finally {
      vi.unstubAllGlobals();
    }
  });
});
