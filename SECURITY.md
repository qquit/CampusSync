# Security

CampusSync runs on loopback only. Do not expose its port to other machines or
deploy it as a public service: it does not implement user authentication.

Only configure feeds you trust. Calendar URLs are secrets. Never include
real feeds or credentials in commits, logs, issues, screenshots, or demos.
If one is exposed, remove it and contact your institution or Canvas support
for a replacement or revocation.

Report security issues privately through GitHub's private vulnerability
reporting feature when available. Otherwise contact the repository maintainer
without posting sensitive details publicly.
