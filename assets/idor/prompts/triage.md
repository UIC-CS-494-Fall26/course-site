# Triage prompt: rank the targets for broken-access-control risk

For each repository below, read its request handlers and the objects they fetch, then
score it from 0 to 10 for broken-object-level-authorization (IDOR) risk.

A high score means a handler fetches a stored object by a request-controlled key (a path
id, a query parameter, a POST field, a cookie, a REST route parameter, an AJAX action
argument) and returns or changes it with no ownership filter and no capability check.

Signals to weigh:
1. A handler that fetches by a request id.
2. No ownership filter in the query (no owner, user, or author column tied to the caller).
3. A REST route with `permission_callback => __return_true`.
4. An AJAX action (`wp_ajax_...`) with no `current_user_can`.
5. A role check that is missing, or enforced only in the client.

Output one table row per repository:

| repo | score | strongest signal | file:line of the best example |

Quote file paths and lines that exist in the evidence below. For each top row, name the
check you expected to find and did not. If you cannot find evidence for a signal, say
"none found". Invent no file:line.
