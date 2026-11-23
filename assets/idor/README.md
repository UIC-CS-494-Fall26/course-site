# IDOR hunt: student kit

An IDOR bug (broken object-level authorization) exists when a handler fetches a stored
object by a key the request controls, then returns or changes it with no ownership filter
and no capability check. The code knows who you are. It never checks what you may touch. In
this lab we meet the bug on a toy app, then hunt it in real open-source code with an LLM.

## Rules
- Send requests only to `127.0.0.1`. The apps run in local Docker, and `scripts/probe.py`
  refuses any other host.
- Prove a finding with a cross-account read: log in as one account, read another account's
  object. Reads only. No writes, no deletes, no state-changing endpoints.
- Read code freely. Change no files inside a target.
- Confirm every finding with `scripts/probe.py cross`, and cite `file:line`.

Coding agents read these rules from `AGENTS.md` (or `CLAUDE.md`), which carry the same text.

## Before class (about 15 minutes, needs a network)
1. Start Docker. On your machines: `colima start`.
2. Build the toy app and pull the WordPress images:
   ```
   docker compose -f targets/docker-compose.yml build toyapp
   docker compose -f targets/docker-compose.yml pull db wordpress
   ```
3. Fetch the source for every target (for reading):
   ```
   bash scripts/fetch_targets.sh
   ```
4. Pick how you will run the LLM:
   - a chat window or a coding agent: nothing to install.
   - the fallback scripts: `pip install -r requirements.txt`, then set the key for your
     provider (see `scripts/_llm.py` for the model strings).

## In class
1. Start the toy app:
   ```
   docker compose -f targets/docker-compose.yml up -d toyapp
   ```
   It serves at http://127.0.0.1:8890. Two accounts: alice / alice123 and bob / bob123.
2. Warm up: log in as alice, open `/note/1`, then change the id to `/note/2` and read bob's
   note. Confirm from the terminal:
   ```
   python3 scripts/probe.py cross http://127.0.0.1:8890 /note/2 \
     --as alice:alice123 --secret hunter2-prod-9931
   ```
3. Triage the targets, then hunt your pick with one of the two approaches.

## The targets
`targets/targets.yaml` lists all four, each pinned before a known access-control CVE.

| Target | Kind | Runs live in class | Object reference |
|---|---|---|---|
| toy app | both | yes (warm-up) | note id, invoice id, admin page |
| wp-job-portal | horizontal | source only | an employer email by job id |
| filebird | horizontal | source only | a media folder by a user-controlled key |
| broken-link-checker | vertical | source only | admin-only AJAX actions |
| typebot | horizontal | source only (standalone) | another user's API token by id |

"Source only" means you read the code and propose the missing check, then confirm against
the upstream fix. The toy app is the live warm-up everyone probes. An instructor can also
stand up one WordPress target live with two accounts, per `targets/README.md`.

Horizontal (BOLA): read another user's object. Vertical (BFLA): reach a function above your
role. The toy app shows both; the real targets split across the two kinds.

A target may reach its handler through a page URL, a REST route (a data URL the server
publishes), or an AJAX action (a background call the page's JavaScript makes). These three
doors open onto the same kind of handler. For each one, the hunt asks a single question:
does the code check the caller?

## The two approaches
- **Access-path trace:** `prompts/find-refs.md`, `trace-identity.md`, `check-authz.md`,
  or run `python3 scripts/whitebox.py --model <name> --file <handler> --file <wrapper>`.
- **Agentic:** open your coding agent in this folder and paste `prompts/agent-hunt.md`.

## Scripts
- `scripts/probe.py` — confirm a finding safely (cross-account read or two-account compare,
  localhost only).
- `scripts/fetch_targets.sh` — download or clone every target's source at its pin.
- `scripts/triage.py` — score the targets for IDOR risk (fallback for API users).
- `scripts/whitebox.py` — run the three access-path steps on the files you pass.
