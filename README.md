# Backstage Repair Desk

Backstage Repair Desk is a work-in-progress reference app for a fictional touring production company. It helps a crew turn messy equipment incident reports into traceable repair work orders, even when the same report arrives twice or a venue sends a correction after load-out.

The project demonstrates Snowflake SQL and ELT, intake quality and review, and a Streamlit operations interface. Its schema, code, fixtures, and branding are original to this project. All demo records will be fictional.

## Start here

- [Requirements](docs/requirements.md) — MVP scope and acceptance criteria
- [Roadmap and future features](docs/roadmap.md) — dated development targets, dependencies, and deferred work
- [Changelog](CHANGELOG.md) — changes actually delivered

**Current status:** Planning baseline only. No runnable app, deployment, or test results yet.

## Planned demo

Upload a fictional CSV that contains a clean incident, a missing asset reference, and a duplicate. Review the flags, resolve the duplicate, and link the accepted incident to its asset, venue, and work order. Upload a corrected file and then repeat it. The first correction should take effect once, and the replay should add no new operational records. Finish by checking the open-work-order report.
