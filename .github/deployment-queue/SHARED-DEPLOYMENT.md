# Shared website deployment queue

Dave's ChatGPT and Hermes use the same canonical GitHub `main` branch for each
site. GitHub is the editable source of record; hosting output is built from it.

| Site | Canonical repository | Production host |
| --- | --- | --- |
| MP Law | shankarappan/hermes-mplaw-live | Cloudflare Pages: meridian-partners |
| DaveTaxNZ | shankarappan/dave-tax-nz-redesign | GitHub Pages, behind Cloudflare |
| Consulate | shankarappan/hermes-consulate-live | Cloudflare Pages: timor-leste-consulate-auckland |

## For both editors

1. Fetch the latest canonical `main` and inspect current source. Retain unrelated
   changes. Apply only the requested delta, run the site's established checks and
   use a normal fast-forward push or merge. Never force-push or replace the tree
   using an old local/chat snapshot. A GitHub API ref update must use `force:false`.
2. A push to `main` enters `Website release`, which routes an exact source commit
   to `Protected website production queue`. Do not deploy directly with Wrangler,
   Cloudflare upload APIs or a separate GitHub Pages workflow. No new deployment
   credential is needed in either assistant. To retry current `main`, dispatch
   `deploy.yml` with `publish:true`; never dispatch an older source snapshot.
3. Wait for the protected workflow's build, deployment and complete public-content
   verification. A successful Git push or upload acknowledgement is not proof
   the website is live. Inspect workflow failures; don't conceal them or invent
   a success. The scheduled router recovers missed events with bounded retries.
4. A newer queued commit may include an older approved delta. Hermes confirms it
   only after proving ancestry, the complete newer live output, and that reapplying
   the older requested delta changes nothing. It does not publish an older tree
   merely to make an older marker match.

## While a Telegram approval is waiting

Hermes preserves the saved request, verifies the newer source, reapplies its delta,
runs validation and replaces the stale card. The original approval never moves
to a different candidate. Review is optional; exact native Approve & publish is
still required for Telegram publication. A genuine same-content conflict needs
one focused choice; unrelated edits should survive automatically.

## Undo

Reverse only the selected change on the latest canonical source and submit that
new commit through the same queue. Do not redeploy a whole historical artifact
to undo one change: that could remove later work. Keep the complete history and
the existing native approval for the tested undo candidate.

## Operator controls

Each repository has one production concurrency group, retains pending events,
uses exact `queue-release-<commit>` refs, and rechecks the current head before
upload. Builds have no Cloudflare publishing credential. Cloudflare deployment
secrets belong to the protected queue environment. Public build artifacts are
retained on `queue-artifacts/<commit>` refs; they contain no provider credentials.
Don't edit/delete/rewrite those refs as part of ordinary maintenance.

Changing workflows, environment restrictions or publishing credentials is operator
maintenance. Direct hosting-only releases bypass source history and the queue and
are outside the supported editing workflow. Account owners can still change their
own hosting settings; no automation can guarantee preservation if its controls
are deliberately bypassed. An unavailable provider/build service pauses the queue
with recorded diagnostics; it does not authorize an unsafe overwrite.
