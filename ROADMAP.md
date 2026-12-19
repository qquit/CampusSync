# Roadmap

These are proposed improvements, not released features. Open issues for work
you can genuinely implement and test.

## v0.1 — Initial release
- Local dashboard, demo data, ICS parser and import
- Private environment-based feed configuration
- Course/date filtering and local completion tracking
- Unit tests and CI

## v0.2 — Calendar reliability
- Improve ICS compatibility using synthetic fixtures
- Better handling of repeated events and timezones
- Add more integration tests and a screenshot to the README

## v0.3 — Student workflow
- Optional local reminders and configurable upcoming interval
- Multiple calendar feeds and event labels
- Accessibility audit and keyboard navigation improvements

## v0.4 — Distribution
- Package installation and cross-platform launch instructions
- Optional local encrypted settings, with a documented threat model
- Contributor feedback and release notes

## Sustainable maintenance
Review issues weekly, pick one useful fix or feature, write tests, open a pull
request and summarize finished work in the changelog. Release only when
meaningful improvements are ready. Do not commit private calendar feeds,
identifying assignment details or fabricated activity.
