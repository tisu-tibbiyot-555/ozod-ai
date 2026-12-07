# Release checklist

Local candidate preparation:
- [x] Preserve previous toolkit modules and MIT notice.
- [x] Add version, offline diagnostics, launch scripts and English/Uzbek documentation.
- [x] Run regression tests locally with optional document libraries installed.
- [x] Prepare release notes and candidate ZIP.

Pending before public stable release:
- [ ] Upload reviewed source tree to GitHub; confirm repository contents and permission.
- [ ] Run hosted CI on the supported Python matrix; pin/review action revisions.
- [ ] Validate Windows and macOS launch and document rendering.
- [ ] Review dependencies for known vulnerabilities and perform independent security review.
- [ ] Validate live PubMed, Crossref, AI provider and Telegram integrations with non-sensitive test data and cost authorization.
- [ ] Review documentation and accessibility; publish a pre-release and gather genuine feedback.
- [ ] Confirm release readiness before publishing a stable tag.

No automatic deployment or Anthropic eligibility claim is made. The new GitHub account and project do not by themselves satisfy an external program's criteria.
