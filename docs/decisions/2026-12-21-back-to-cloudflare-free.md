# The zone goes back to Cloudflare Free when the paid year ends

- Date: 2026-12-21
- Proposed: the zone had been on the Pro plan since 2026-11-09, paid for a year. He asked to check
  first, on the sibling project's zone, which is on Free, what that plan can do, and to decide then.
- Decided: anyplot.ai goes back to Free on 2027-11-08. His condition was that everything anyplot needs
  can also be set on a Free zone. In the test there, the two challenges against the crawler farm and
  the other rules that were tried could be saved, and Cloudflare's verified bot category was filled.
  The test did not cover what the Free plan's own managed rules do with the pages nginx fetches for
  crawlers through Cloudflare; that is checked on the day of the move. What goes with Pro is its
  managed rules, the overview of security events and Super Bot Fight Mode. He booked the downgrade
  himself. He also asked to switch off at once what is no loss anyway, and to let the crawlers of
  Yandex and Baidu through.
- Where: `infra/cloudflare/README.md`
