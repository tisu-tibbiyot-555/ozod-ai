# Roadmap

- v0.1.0: rule-based planning (local prototype).
- v0.2.0: offline research utilities (local prototype).
- v0.3.0: PubMed and Crossref metadata lookup, RIS export (local prototype; live integration validation pending).
- v0.4.0: optional language-model providers, explicit consent and cost controls.
- v0.5.0: local SQLite project state, task history, notes, JSON export (local prototype).
- v0.6.0: local structured text exports to DOCX, PDF, PPTX and XLSX (local prototype).
- v0.7.0: Telegram interface.
- v0.8.0: web interface.
- v0.9.0: security and comprehensive testing.
- v1.0.0: local release candidate; public stable release awaits validation.

No release or deployment is claimed merely by preparing a local archive.

v0.4.0: optional text-generation adapters and request-level estimated cost checks implemented locally. Live provider authentication and billing verification remain pending. Next: local project state, then export and application integrations.

v0.5.0: project state is locally persisted and manually updated. Automatic AI context retrieval, encrypted storage, synchronization and per-record deletion are not implemented. Next: document tools.

v0.6.0: optional document export dependencies; no automatic content generation. Next: Telegram interface.

v0.7.0: private owner-only Telegram long polling, read-only project reports, metadata lookup, temporary document export and AI request-size preview. Live bot authentication/delivery pending. Next: local web interface.

v0.8.0: local browser dashboard with loopback-only HTTP, CSRF and origin checks, local project updates, progress bar, document downloads and opt-in metadata lookup; no paid AI calls or public hosting. Next: security and release audit.

 v0.9.0: targeted source review, endpoint and consent restrictions, redacted bibliographic errors, request-header validation, 14 new regression tests, CI and Dependabot configuration, license and security policy. Live API and hosted CI validation, independent security review, and deployment remain pending. Next: v1.0.0 reviewed release preparation.

 v1.0.0: local candidate package, version command, environment diagnostics, launch scripts, bilingual quick-start and release checklist. Public publication, live API tests and independent security validation remain pending.
