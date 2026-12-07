# Community launch checklist

This is a release candidate for research and educational workflows, not a clinically validated or autonomous agent system.

1. Publish the reviewed source code and MIT license in the actual repository.
2. Run the GitHub Actions matrix and record real outcomes, failures and skips.
3. Ask willing students and researchers to try `python examples/offline_demo.py` with synthetic inputs. No API account is needed.
4. Invite reproducible issues and review genuine pull requests. Do not solicit artificial stars or generate fake usage metrics.
5. Test PubMed/Crossref with non-sensitive queries, and document actual responses. Test paid model providers separately with explicit cost approval.
6. Publish a prerelease only after reviewing the release checklist. Do not represent an unpublished local archive as a public release.

## Initial issues to open after publication

- Confirm Windows and macOS startup with Python 3.11–3.13.
- Validate live PubMed and Crossref responses using non-sensitive queries.
- Test importing generated RIS into reference managers.
- Review PDF layout and Unicode handling.
- Review dependency vulnerabilities and pin CI actions to verified immutable revisions.

These are proposed tasks, not reported defects or completed tests.
