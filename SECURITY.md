# Security Policy

## Local Architecture

ChronoPlay PC binds its local web UI server strictly to `127.0.0.1:8765` (loopback only) and enforces same-origin `Host` / `Origin` / `Referer` validation on POST API endpoints. All library, session, and Config Vault data is stored locally next to the executable.

## Reporting a Vulnerability

If you discover a security issue (such as a local API bypass, unsafe path handling, or dependency vulnerability):

1. Please **do not** open a public issue with exploit details.
2. Reach out privately to the maintainer (`KingPlutoRequiem` on GitHub) or open a private GitHub Security Advisory on the repository if enabled.
3. Include steps to reproduce and any relevant environment details (Windows version, Python version).
