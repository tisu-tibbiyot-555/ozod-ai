# OZOD AI — v1.0.0 release candidate package

A Python 3.11+ research and medical education toolkit with no third-party dependencies for core commands (optional document dependencies below). Uzbek/English keyword routing, offline DOI syntax checks, PICO worksheets, and opt-in online bibliographic lookup.

## Quick start

This archive is a local release candidate, not a published GitHub release. It is tested on Linux with Python 3.13.5; Windows and macOS verification is pending. No credentials are needed for the offline features.

Windows: extract the ZIP, run `start-dashboard.cmd`, then open `http://127.0.0.1:8765/` in your browser. For optional document support, run `install-documents.cmd` first (downloads dependencies from PyPI). Both scripts use a local virtual environment. On Linux/macOS, use `sh start-dashboard.sh` or `sh install-documents.sh`. To stop the dashboard, press Ctrl+C. Python 3.11+ must be installed first. See [Uzbek quick start](docs/QUICKSTART_UZ.md) and [release checklist](docs/RELEASE_CHECKLIST.md).

```sh
python cli.py --version
python cli.py doctor
```

The diagnostic command reports Python compatibility and optional dependency availability without printing environment secrets or contacting external APIs.

## Run locally

```sh
python cli.py plan "Klinik tadqiqot va DOI manba"
python cli.py doi "10.1234/example"
python cli.py pico --population "Adults" --intervention "A" --comparator "B" --outcome "C"
python cli.py pubmed "ischemic stroke rehabilitation" --limit 10 --ris stroke.ris
python cli.py crossref "ischemic stroke rehabilitation" --limit 10
python cli.py verify-doi "10.1038/nature14539"
python -m unittest discover -s tests -v
```

Online commands send the supplied search query or DOI to the selected public API. Do not include patient information, secrets, or confidential manuscript text. JSON output records the source and retrieval timestamp for search results. RIS export writes a new file only, for import into reference managers (review imported fields). Set `OZOD_CONTACT_EMAIL` in your environment for provider contact identification; optionally set `NCBI_API_KEY` for NCBI. Keep keys out of repositories. Use sequential requests and respect provider rate limits; there is no bulk downloader or automatic retry. Searches return up to 100 records, not exhaustive systematic-review results.

## Interpretation

- `syntax_only`: DOI syntax plausible, not verified.
- `crossref_metadata_found`: matching DOI metadata returned by Crossref.
- `not_found_in_crossref`: no matching Crossref record; the DOI may belong to another registration agency.
- Network and provider errors are reported as failures, not as negative search results.
- Missing bibliographic fields remain missing; no generated citations or claims.

Metadata is not proof of study quality, clinical validity, retraction status, Scopus indexing or full-text access. This is not a medical decision system. The planner does not execute autonomous agents or call language models. Offline unit tests use synthetic provider responses; live calls require internet access.

## API documentation

- [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25499/)
- [Crossref REST API](https://api.crossref.org/swagger-ui/index.html)

See [CONTRIBUTING.md](CONTRIBUTING.md), [roadmap](docs/ROADMAP.md), and [LICENSE](LICENSE). The license notice matches the existing GitHub repository.

## Optional AI text generation (v0.4.0)

Create a UTF-8 text file `prompt.txt` containing a non-confidential educational task. Choose an available model identifier from the provider console; `YOUR_MODEL_ID` is a placeholder. Preview only (no API key or network call required):

```sh
python cli.py ai claude --model YOUR_MODEL_ID --prompt-file prompt.txt --max-tokens 512
```

Supported adapters: `openai` (Responses API), `claude` (Messages API), `gemini` (generateContent). Set the corresponding `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` in your local process environment. Never commit a key or paste it into a chat. `.env` files are ignored by Git but are not automatically loaded. Set actual current input and output rates in USD per million tokens from your provider's pricing page. Add `--input-rate RATE --output-rate RATE --budget USD --allow-paid` only when you accept the charges. The dry-run estimates cost using UTF-8 byte count plus fixed overhead and requested output tokens; this is **not a hard cap or an exact token count**. Cached tokens, thinking tokens, model-specific fees and taxes can affect the bill. The reported usage cost is a simplified estimate, not an invoice. Set provider-side spending controls too. No retries or provider fallback occur automatically. Requests that time out may still be billed. Chat subscriptions and API billing are separate products.

The prompt is sent to the selected provider only with explicit `--allow-paid`. Do not send patient identifiers, confidential research, or secrets. The adapter returns text and available usage metadata; no automatic tools, file access or autonomous agents are executed. Review model output and source claims independently. OpenAI requests set `store: false`, which does not guarantee zero provider retention. Claude uses API version `2023-06-01`; model availability and version compatibility must be checked with a live test. Unit tests use synthetic responses; no live authenticated requests were performed in this release.

API references: [OpenAI Responses](https://platform.openai.com/docs/api-reference/responses/create), [Claude Messages](https://platform.claude.com/docs/en/api/messages), [Gemini generateContent](https://ai.google.dev/api/generate-content).

## Local project memory (v0.5.0)

Project records are stored in SQLite, by default in `~/.ozod-ai/projects.sqlite3`. They are not ChatGPT memory and are not automatically sent to AI providers. Use an explicit local database path when needed. Example for a new database (replace IDs with values returned by the commands):

```sh
python cli.py memory create "Medical research"
python cli.py memory list
python cli.py memory task 1 "Verify references"
python cli.py memory status 1 1 IN_PROGRESS
python cli.py memory note 1 DECISIONS "Use verified primary sources"
python cli.py memory status 1 1 DONE
python cli.py memory note 1 QUALITY_CONTROL "Manually reviewed the citations"
python cli.py memory note 1 NEXT_ACTION "Review the manuscript"
python cli.py memory report 1 --export project-report.json
```

Task states: `TODO`, `IN_PROGRESS`, `DONE`, `BLOCKED`. Decision, quality control and next-action notes do not count as tasks. Completion is DONE / total tasks × 100; no tasks means a null percentage. Status history records UTC timestamps and status changes, not independent proof of task completion. Reports contain user-entered information and are explicitly labeled unverified. Export will not overwrite an existing file. No automatic synchronization, autonomous memory retrieval by AI models, encryption, authentication, or immutable audit trail is implemented. Use synthetic/non-sensitive inputs only: databases and exports are readable on the local filesystem. Do not store identifiable patient data, credentials, or confidential material. Avoid committing databases and reports; `.gitignore` cannot protect exports with arbitrary filenames. Keep local backups in a secure location. To remove local data, close the application and delete the chosen database and any backups/exports yourself. This version has no per-record deletion interface.

Run all local tests: `python -m unittest discover -s tests -v`.

## Document export (v0.6.0)

Install optional dependencies: `python -m pip install -r requirements-documents.txt`.

Use the included UTF-8 example, or provide your own JSON with `title` and `sections`; each section contains `heading` and a list of `paragraphs`.

```sh
python cli.py document docs/example-document.json report.docx
python cli.py document docs/example-document.json report.pdf
python cli.py document docs/example-document.json report.pptx
python cli.py document docs/example-document.json report.xlsx
```

Exports preserve user-supplied text; they do not generate scientific claims, citations or chapters. No network requests. Existing output files are not overwritten. XLSX stores text literally, without executing spreadsheet formulas; long text may require manual row adjustment. PDF uses the ReportLab bundled Vera font and rejects unsupported characters. PPTX splits long sections across slides using approximate wrapping; check layout before publication. These are basic exports, not a publication-ready typesetting system, table/chart generator, or automatic manuscript authoring system. Do not store patient identifiers or confidential material in public repositories.


## Private Telegram interface (v0.7.0)

This is an owner-only long-polling prototype using the Python standard library for Telegram requests. No public group access, paid AI calls, webhooks or autonomous agents. Telegram and bibliographic services require internet access. For documents, install the optional document requirements as above.

1. Create a separate test bot through the official [BotFather](https://t.me/BotFather) and obtain its token. Do not paste the token into a chat, commit it, or share screenshots containing it.
2. Set `TELEGRAM_BOT_TOKEN` and `OZOD_TELEGRAM_OWNER_ID` in the process environment. The owner ID is your numeric Telegram user ID, not your username or phone number; verify it independently. The program refuses to start without valid settings. Optional `OZOD_TELEGRAM_DB` selects a local SQLite database (default `~/.ozod-ai/projects.sqlite3`). Use a separate non-sensitive test database first.
3. Start `python telegram_bot.py` in the project directory. Only one poller may run for this bot; use a bot without an active webhook. Stop with Ctrl+C. The bot is online only while the process and network are available.
4. Open the bot in Telegram and send `/start` or `/help` from the configured owner's private chat.

Commands (plain text, no uploads required):

| Command | Behavior |
| --- | --- |
| `/plan clinical research` | Rule-based workflow plan |
| `/pubmed ischemic stroke` | Up to five public records |
| `/crossref lipid metabolism` | Up to five public records |
| `/doi 10.1038/nature14539` | Crossref DOI lookup |
| `/projects` | Read local project list |
| `/report 1` | Read project report (replace 1 with the returned ID) |
| `/document docx clinical research` | Export and send a workflow plan; formats: docx/pdf/pptx/xlsx |
| `/ai claude YOUR_MODEL_ID clinical research` | Offline request-size preview, no provider call; use CLI for cost estimates |

The owner check requires matching sender and private-chat IDs and a non-bot sender. Other chats are ignored. API tokens are read from the environment, redirects are refused on Telegram requests, message length and file sizes are bounded, output is plain text and user input cannot specify a local file path. Generated files are temporary. No automatic retries on network failure; polling offsets are in memory, so an unconfirmed message may be repeated on restart. Project commands are read-only, except initial local database creation. Telegram transport and provider responses are tested with local fixtures; live Bot API authentication, delivery and deployment are not verified. Telegram chats are not end-to-end encrypted bot conversations: never send patient identifiers, confidential research or API secrets. The bot sends queries to public metadata services and may return local project data via Telegram. Keep the bot private and use synthetic data. The document engine is unchanged and has the limitations above.

Run `python -m unittest discover -s tests -v` after installing optional document dependencies. See [Telegram Bot API](https://core.telegram.org/bots/api) and [Bots FAQ](https://core.telegram.org/bots/faq).

## Local web dashboard (v0.8.0)

Start a private, single-user local dashboard (no web framework or additional dependencies for the core features). First use a separate test database with synthetic data:

```sh
python web_dashboard.py --db demo.sqlite3
```

Open `http://127.0.0.1:8765/` in a modern browser on the same computer. Use `--port 8766` if necessary. Do not use `localhost` as the host alias; the server validates the exact loopback Host and Origin. Stop with Ctrl+C. Omitting `--db` shares the existing local project database used by the CLI. Optional document dependencies: `python -m pip install -r requirements-documents.txt`.

The dashboard provides task routing, offline DOI checks, PICO worksheets, opt-in PubMed/Crossref searches (1–20 records per search), Crossref DOI metadata lookup, project creation, task status updates, notes and project progress, basic document downloads and AI cost dry-runs. All actions are submitted using POST. The AI page never sends paid requests, even if an unexpected paid-request field is supplied. Online metadata lookups transmit the search query or DOI to the selected provider only after explicit consent. Results are displayed as escaped JSON; the project progress bar is based on user-reported task statuses, not independently verified progress. The document export accepts one section and uses a temporary file for the download.

Security scope: loopback-only IPv4 binding, exact Host and Origin validation, per-process CSRF token, bounded form bodies, escaped HTML, no JavaScript, no external assets, no CORS, a restrictive content security policy, no request logging, and no arbitrary file paths for exports. These are defensive measures, not a comprehensive security audit. There is no login, TLS, encryption, multi-user isolation, durable request deduplication or public-hosting support. A local process or person with local access can access the dashboard and data; do not expose the server through a proxy, tunnel or port forwarding. Re-submitting a POST may repeat an update. The single-threaded server blocks during online lookups; no background jobs. Do not enter secrets, identifiable patient data or confidential research. The browser and downloads can retain local information; close the dashboard after use. Real provider access is not tested by the local suite.

Run the regression suite, including actual loopback HTTP requests and mocked bibliographic responses:

```sh
python -m unittest discover -s tests -v
```

## Security and release preparation (v0.9.0)

Bibliographic requests are restricted to approved HTTPS endpoints and cannot follow redirects. Request errors suppress URL and secret-bearing exception details. The dashboard rejects duplicate Origin headers and any Transfer-Encoding header. Paid model calls require actual boolean consent. Search, DOI, and task inputs have size limits. See [SECURITY.md](SECURITY.md) and [the audit record](docs/SECURITY_AUDIT.md).

Run the full local test suite after installing optional document dependencies: `python -m unittest discover -s tests -v`. GitHub Actions CI is configured for Python 3.11, 3.12 and 3.13 on Ubuntu, with read-only repository permissions and no persisted checkout credentials. Dependabot is configured for weekly updates. These configurations have not been run on GitHub. Action tags still require review and immutable SHA pinning before production use. No deployment/CD pipeline is enabled.

This is a local development preview, not a production-certified or clinically validated tool. Do not expose the dashboard to the public internet or store real patient data.


See [CHANGELOG.md](CHANGELOG.md) for version history and [release notes](docs/RELEASE_NOTES.md) for the candidate release text.
