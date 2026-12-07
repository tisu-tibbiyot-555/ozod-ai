# Targeted security review — v0.9.0

Baseline: v0.8.0 local package, 24 files. Scope: planner/research helpers, bibliographic and model adapters, SQLite storage, CLI, document generation, Telegram interface and localhost dashboard. This is a limited source review and regression suite, not a penetration test or security certification.

| Finding | Remediation | Local check |
| --- | --- | --- |
| Bibliographic transport followed redirects | Disable redirects and allow only approved HTTPS hosts | Endpoint rejection and redirect tests |
| Bibliographic HTTP/network errors could retain request details | Suppress exception chaining in displayed tracebacks and replace HTTP URL/message | Redaction tests with synthetic secrets |
| Unexpected metadata schemas could raise low-level errors | Normalize common schema errors to ServiceError; restrict PubMed IDs | Malformed response tests |
| AI transport accepted arbitrary URL when called directly | Allow only configured provider endpoints | Rejection before network call |
| Non-boolean paid consent could be truthy | Reject non-boolean consent | No transport call in test |
| Duplicate Origin and empty Transfer-Encoding could pass checks | Require exactly one matching Origin; reject any Transfer-Encoding | Actual local HTTP regression test |
| Large or non-text input to helpers | Bound search/task/DOI inputs | Size and type tests |

Additional review: existing parameterized SQLite queries, local-only HTTP binding, CSRF, no-store, escaped HTML, owner-only Telegram checks, no paid model calls from web/Telegram, and exclusive file creation were retained. SQLite is not encrypted; filesystem permissions remain the user's responsibility. No actual patient data or production credentials were used.

Results: 110 baseline tests, 14 new test methods, 124 total passing on local Python 3.13.5. The new tests include multiple subcases. No live provider calls, hosted CI runs, dependency CVE scan, independent penetration test, or Windows/macOS execution were conducted. GitHub workflow uses major-version action tags; pin audited full commit SHAs before production. No CD deployment is configured. Dependencies retain bounded version ranges, not a hash-locked environment.

Source guidance: https://docs.github.com/en/actions/tutorials/build-and-test-code/python and https://docs.github.com/en/actions/reference/security/secure-use .
