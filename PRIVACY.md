# Privacy

This page says what the pack sends off your machine, to whom, and how to have it removed. The pack has no telemetry: it never sends usage data, analytics or anything about your projects on its own.

## What leaves your machine

### The update check

At session start, at most once a day (once an hour after a failed check), `scripts/update-check.sh` asks the GitHub API for the pack's latest release (`api.github.com/repos/michtio/craftcms-claude-skills/releases/latest`). Project setup's inventory (`scripts/skills_inventory.py`) makes the same request. The request carries no user or project data: only a fixed client name and the normal network details any request has, such as your IP address, which GitHub receives under the [GitHub General Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Without `curl` or a network, nothing is sent.

### Learning reports, only on your yes

When the pack's agents hit a gap in its rules, they note a learning. At the end of a build or review, Claude shows you the full text of each report and asks whether to post it. Only after your explicit yes is it posted, as a public issue or comment on the pack's GitHub repository, under your own GitHub account (through `gh`, or a prefilled link you submit yourself). It is then public and GitHub's privacy statement applies. No answer, a non-interactive session or a no posts nothing. Answering "never", or `Pack learnings: off` in your project's `CLAUDE.md`, turns reporting off.

Before a learning is stored, paths, domains, email addresses and token-like strings are removed. Read the preview anyway: you decide what is posted.

### The local queue

Learnings wait in `.ai/pack-learnings.jsonl` in your project, which setup adds to `.gitignore`. The queue is never sent without your yes, and it is emptied once its reports are posted. Delete the file at any time.

## Removal

You can edit or delete your own comments on GitHub yourself. To have a report removed that you posted as an issue, open a new issue asking for the removal of that issue number (no need to repeat its content), or contact the maintainer through the GitHub profile [michtio](https://github.com/michtio). The maintainer deletes it within one month.

## Who is responsible

The maintainer of the pack is Michael Thomas. The maintainer receives nothing until you post a report; what you post is public on GitHub.
