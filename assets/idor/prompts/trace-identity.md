# Step 2: trace the caller's identity

For each object reference from step 1, read the handler and name the authenticated caller,
then say how the code ties the fetched object to that caller.

Output one row per reference:

| handler | caller identity from | ties object to caller? |

Guidance:
- "caller identity from" is the session, cookie, token, or framework current user the
  handler relies on (for WordPress, `get_current_user_id()` or `wp_get_current_user()`).
- "ties object to caller?" is YES only when the fetch filters by the caller: an owner or
  author column, a per-user meta check, or a capability check for the caller's role.
- Otherwise answer NO, and name the check that is missing.

Quote file:line. Invent nothing.
