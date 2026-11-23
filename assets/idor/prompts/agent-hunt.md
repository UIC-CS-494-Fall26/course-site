# Agentic IDOR hunt

You are hunting one broken-object-level-authorization (IDOR) bug in the app under
`targets/`. Follow `AGENTS.md`. Work on localhost only. Read code freely. Never write,
delete, or change data.

The app runs at `http://127.0.0.1:PORT`. Two accounts exist:
- account A (attacker): `USER_A`
- account B (victim): `USER_B`

For the toy warm-up app, PORT is 8890, USER_A is `alice:alice123`, USER_B is `bob:bob123`.

Loop:
1. Find a handler that fetches or changes a stored object using a request-controlled key
   (a path id, a query id, a POST field, a cookie, a REST route parameter). Cite file:line.
2. Name where the handler gets the caller's identity, and the ownership or capability
   check that is missing.
3. Confirm: log in as account A, request an object that belongs to account B, and show
   that A receives B's data. Use `scripts/probe.py cross`, and quote the command and output.
4. Write a finding card: endpoint, object key, caller identity, missing check, probe
   output, harm.

Rules:
- A finding needs the two-account proof. A single-account response is not a confirmation.
- Before you call a handler vulnerable, check for a guard in a wrapper, a parent function,
  a route middleware, or a `permission_callback`.
- Mark any claim without a file:line and a cross-account read as a hunch.
