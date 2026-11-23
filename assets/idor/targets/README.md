# Standing up a live WordPress target (optional, instructor)

The toy app is the live warm-up for the class: it ships two accounts and `probe.py`
confirms a cross-account read against the running container. The four CVE targets are
source-read. Students propose the missing check from the code, then confirm against the
upstream fix diff recorded in `../../idor-key/`.

This file is for an instructor who wants one WordPress target running live, so a team can
perform the two-account read against real plugin code. **wp-job-portal** (CVE-2026-12397)
is the clearest horizontal case to demonstrate.

## Bring up WordPress and the database
```
docker compose -f docker-compose.yml up -d db wordpress
```
WordPress serves at http://127.0.0.1:8891. Finish the five-minute install in the browser,
then install and activate the vulnerable plugin from `src/`:
```
# copy the pinned vulnerable source into the running container
docker compose -f docker-compose.yml cp \
  src/wp-job-portal/wp-job-portal <wordpress-container>:/var/www/html/wp-content/plugins/wp-job-portal
```
Activate "WP Job Portal" in wp-admin, and let it create its tables.

## Reproduce the horizontal read (two accounts)
1. Register two self-service accounts, A and B. In WP Job Portal, let each become an
   employer and post one job. Note each job's id.
2. Log in as account A. Open the apply or email flow for **account B's** job id.
3. The vulnerable handler (`modules/jobapply/model.php`, `getEmailFields()`, line 2124,
   see the key) returns account B's employer contact email, because it fetches the email
   for the given job id with no ownership check.
4. Install the fixed plugin (2.5.5) and repeat. The fix calls `getIfJobOwner($jobid)` and
   returns an empty value to a non-owner.

## Confirming without the live stack
Every target's bug is pinned to a handler and a fix diff in `../../idor-key/`. The fix diff
is the confirmation used in class: it names the exact check the vulnerable version lacks.
A live reproduction is a bonus, not a requirement.
