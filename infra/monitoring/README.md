# Monitoring: how an outage or a failed deploy reaches the owner

> **Status (2027-01-01):** written, not set up yet. `setup.sh` was rehearsed with
> the real `gcloud` against a stand-in for the Monitoring API. The checks and
> alerts exist in Google Cloud only once the owner has run it.

## What sends a mail

| What went wrong | Who notices | How fast |
|---|---|---|
| The site doesn't answer | uptime check on `https://anyplot.ai/index.html` | 10 to 15 minutes |
| The API is down, or its database is | uptime check on `https://api.anyplot.ai/health/ready` | 10 to 15 minutes |
| The chat's service is down | uptime check on `https://api.anyplot.ai/agent/status` | 10 to 15 minutes |
| Pages load, but requests fail with a 5xx | alert on Cloud Run's request count: more than ten errors of one service in ten minutes | a few minutes |
| A merge didn't reach production | `.github/workflows/deploy-watch.yml`, which opens an issue assigned to the owner | when the last build ends, after 45 minutes if one never starts, or after 110 if one never ends |
| Crawlers get a broken page | `.github/workflows/bot-serving-check.yml`, the same way | once a day |
| A live picture doesn't match its code | `.github/workflows/render-match-check.yml`, the same way | once a week |

`setup.sh` sets up the first four, which send a second mail when the trouble is
over. The three issues close themselves.

All three uptime checks go through Cloudflare like a visitor, so they also see a
broken edge or an origin gate that refuses everybody. They ask from three
regions every five minutes. An alert needs two regions to fail, and to fail again
in the next round, so a lost packet, a restart, or a deploy sends nothing.

The count of server errors can't tell visitors from machines. The smoke test of a
failed deploy asks a revision that nobody else gets, and while the database is
gone the uptime checks' own 503s count too. One cause can therefore send two mails.

The checks aren't counted as readers: the machine-read lines leave them out by
path and user agent ([When a line is written](../../docs/reference/machine-readers.md#when-a-line-is-written)).

## Set it up

You need to do this once, after `/health/ready` is live. The script checks that
before it changes anything.

1. Open [Cloud Shell](https://shell.cloud.google.com/?project=anyplot) and run the
   script with a test mail. Replace `COMMIT` with the full ID of the newest commit
   in the [history of this folder](https://github.com/MarkusNeusinger/anyplot/commits/main/infra/monitoring),
   so that what runs with your login is the version you looked at:

   ```bash
   curl -fsSO https://raw.githubusercontent.com/MarkusNeusinger/anyplot/COMMIT/infra/monitoring/setup.sh
   bash setup.sh --test-mail
   ```

   The mails go to the account that runs the script. To use another address, add
   it as the last argument on every run: a run without it moves all alerts back to
   the account.
2. Wait for the mail from `alerting-noreply@google.com`, up to about 15 minutes.
   Google has no other way to try a mail address out, so the flag adds an alert
   that fires at once.
3. Remove the test alert with the command that the script printed at its end. It
   is the same one without the flag:

   ```bash
   bash setup.sh
   ```

4. Look at the [uptime checks](https://console.cloud.google.com/monitoring/uptime?project=anyplot).
   Every region should be green.

If a check fails while the page opens in your browser:

- A `403` is Cloudflare. **Security > Events** names the rule. Google's checks
  always come as `GoogleStackdriverMonitoring-UptimeChecks`, which the zone let
  through on 2027-01-01.
- An SSL handshake error is the certificate check. Google documents that it can
  refuse valid certificates of a certain kind (AIA), and doesn't say whether this
  site's is one. Clear **Validate SSL certificates** in the checks and delete each
  `--validate-ssl=true` in the script. Don't write `--validate-ssl=false`: `gcloud`
  594 reads any value as true.

### Try the GitHub alarm

The issues need no setup, but one test, because the mail depends on the account's
own settings.

1. Start [Deploy Watch](https://github.com/MarkusNeusinger/anyplot/actions/workflows/deploy-watch.yml)
   by hand with `4cf9ba3`, a deploy of the site that failed on 2026-12-22. It
   opens the issue, and the mail should follow within minutes.
2. Start it again with `main`, which closes the issue.

If no mail arrives, check two settings. In the
[notification settings](https://github.com/settings/notifications), **Email** has
to be on under **Participating, @mentions and custom**, and the repository's
**Watch** menu must not be set to **Ignore**.

## Change a threshold

Change it in `setup.sh`, not in the console: each run overwrites what it finds
under the same name. After the change is merged, repeat step 1 without the flag.
`gcloud` can't change the host of a check, so the script stops when that differs:
delete the check and its alert in the console first.

## When a mail comes

1. Open the site and <https://api.anyplot.ai/health>. If `/health` answers and
   `/health/ready` doesn't, the API runs and the database is missing: look at the
   Cloud SQL instance, which kurrentschrift.ink uses too.
2. Look for an open issue named "A deploy to production failed". The way back is
   the previous revision: in Cloud Run, open the service, then **Revisions >
   Manage traffic**.
3. Otherwise, read the logs of the service that the mail names, with the severity
   set to Error.

## What the deploy alarm covers

`tools/deploywatch` waits for the Cloud Build checks of the newest commit that
touches each of the four services: the site, the API, the chat, and the chat's
renderer. It finds those commits by the paths each trigger builds from, because the
plot pipeline puts more commits on `main` in a day than a look back would cover.

It runs after each merge that deploys something, and every morning. The morning
run catches a merge whose message carries `[skip ci]`, which starts no build and no
workflow. A pull request's description becomes that message, so quoted release
notes are enough.

The trigger filters themselves live in Cloud Build. When you add a path to one,
add it to `SERVICES` in `tools/deploywatch/__init__.py` and to the `paths:` of
`deploy-watch.yml` as well, or a build that only this path starts isn't watched.

To ask the same question without waiting or writing anything, run:

```bash
uv run --no-project python -m tools.deploywatch
```

## What it costs

Nothing until September 2027. Three checks from three regions are about 78,000
runs a month, and a project has one million free. Google starts to charge for
alert policies in September 2027 at the earliest. From then on, the three on
uptime checks stay free, and the one on server errors costs less than a dollar a
month ([Google's prices](https://cloud.google.com/products/observability/pricing),
read on 2027-01-01).

## What it doesn't see

- A page that loads and is broken in the browser. The check reads the HTML and
  runs no script; `scripts/site-smoke.mjs` does that after each merge.
- The chat's renderer. The chat's status answers without it, so at most the count
  of server errors notices a renderer that fails.
- That the chat was switched off on purpose. Its status then answers 404, which
  sends a mail. Before you switch the chat off for longer, disable the alert
  "anyplot: the chat is down" in the console, not the check. Once the chat is back,
  run `setup.sh` again: it enables the alert, but would leave a paused check paused.
- A service that can't start, in the count of server errors: Cloud Run counts only
  requests that reached a container. The uptime checks cover that.
- An origin that can't be reached while Cloudflare's Always Online answers with an
  archived copy. That setting must stay off (**Caching > Configuration**).
