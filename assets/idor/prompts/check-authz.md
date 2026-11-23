# Step 3: check the guard

For each object reference, decide the guard that protects it: an ownership filter, a role
or capability check, or none. Report the gaps.

Output one row per reference:

| handler | guard | gap |

Guidance:
- "guard" is one of "ownership", "role", or "none".
- "gap" describes what an attacker reads or changes when the guard is absent, for example
  "any logged-in user reads any user's record by id", or "a subscriber calls an admin-only
  export".
- Before you answer "none", check for a guard outside the handler: a wrapper, a parent
  function, a route middleware, or a `permission_callback`.

A reference is a candidate IDOR when the guard is "none". Confirm each candidate with a
cross-account read (`scripts/probe.py cross`) against the running app, or against the
upstream fix at the debrief. Quote file:line. Invent nothing.
