# Lab rules for coding agents

These rules apply to any coding agent (Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot, OpenHands) in this lab.

- Send requests only to 127.0.0.1 or localhost. Never contact any other host.
- Test only the apps in targets/, at their pinned versions, running in local Docker.
- Read code freely. Modify no files inside the target repositories.
- Confirm every finding with a cross-account read (scripts/probe.py cross): log in as one account, read another account's object, and quote the command and the output.
- Reads only. Never write, delete, change data, or call a state-changing endpoint.
- A finding needs the two-account proof. Mark any claim without a file:line citation or a cross-account read as a hunch.
- Before you call a handler vulnerable, check for a guard in a wrapper, a parent function, a route middleware, or a permission_callback.
- Stop and report if a request could change or delete data in or outside the container.
