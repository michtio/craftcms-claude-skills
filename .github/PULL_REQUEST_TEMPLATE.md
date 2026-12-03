## Summary

What this PR changes and why, in a few bullets.

## Spec

- Spec: `specs/YYYY-MM-DD-<slug>/` or `internal-docs/specs/...` (a one-line fix or chore may skip it, say so)
- Slice: slice id from `plan.md`
- R ids: the requirements this PR covers, for example R1, R4

## Type

- [ ] New skill
- [ ] New or changed reference file
- [ ] New plugin reference
- [ ] Skill or reference content fix
- [ ] Agent or project-setup change
- [ ] Scripts, checks and evals
- [ ] Hosting (Cloud, Servd, fortrabbit)
- [ ] Documentation or README
- [ ] CI or repo maintenance

## Checklist

- [ ] Gate tests for the slice are committed first and pass
- [ ] `sh scripts/check.sh` is green
- [ ] Every claim is verified for the current Craft release against the source or the official docs
- [ ] New skills and agents are added to the issue form dropdowns in `.github/ISSUE_TEMPLATE/`
- [ ] Placeholder names (`YourVendor`, `plugin-handle`, `my-module`), no real vendor names
- [ ] `CHANGELOG.md` entry follows the changelog rules, if users of the pack see the change

## Notes

Anything else reviewers should know.
