### Changed

- **The site's deploy check lives in its own script.** The probes that decide whether a new
  frontend revision gets traffic moved unchanged from `app/cloudbuild.yaml` to
  `app/deploy_smoke.sh`. Written inline, they filled 9,956 of the 10,000 characters that Cloud Build
  allows for one step argument, so the next small addition would have stopped every frontend deploy
  before its first step. The step now takes 2,114 characters, and new tests run the script against
  a stand-in for the site: a healthy one passes, and 13 different faults each refuse the promotion (#24799).
