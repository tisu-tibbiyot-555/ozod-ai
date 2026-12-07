# Security policy

Development preview only. No production security certification, public hosting, multi-user authentication, or processing of real patient data is supported.

Report vulnerabilities privately through GitHub private vulnerability reporting if enabled; otherwise contact a maintainer privately before disclosing technical details. Never include real secrets, patient information, or exploit data in a public issue. Rotate any exposed API token with the issuing service.

Use the dashboard on loopback only; never expose its port through a tunnel, reverse proxy or network interface. Keep the SQLite database and exports private: storage is not encrypted by the application. Do not commit API keys or generated data. Paid model calls require explicit CLI authorization and estimated costs are not hard caps. External providers receive queries only through the selected online features. Unit tests use synthetic responses, not production service keys.

Known gaps: live endpoint interoperability, dependency vulnerability scanning, cross-platform testing and independent penetration testing have not been established. CI configuration uses version tags rather than immutable SHA pins; review and pin before production use. Dependabot is configured but not verified on GitHub.
