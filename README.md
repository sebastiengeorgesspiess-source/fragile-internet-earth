# Fragile Internet Earth

## What does an empty cable field mean?

A landing point can have an explicit zero, an empty list or no reported count. The parser now preserves the first two values and falls back to the alternate count only for a missing or null field. These entries alone cannot establish an outage.

[Open the related dashboard or methods page](https://sebastienspiess.ch/internet/methods/)

### Local check · 18 December 2026

From the repository root, use the Python standard library to check missing values, empty lists, zero counts and longitude order without starting the live updater.

~~~sh
python test_landing_points.py
~~~

### Background map

The source copy starts without a background tile layer. To enable one, configure **window.observatoryTiles.dark** with an authorised dark tile URL template before the map script runs. Keep provider credentials on the server and check the required attribution when changing providers.

Earlier release manifests and citations refer to their dated snapshots. The local check covers the source in this branch.

## Deployment history · 9 September 2026

The deployed observatory was updated to **2.0.0**. See [CHANGELOG.md](CHANGELOG.md) for cable-count corrections, dated source provenance, complete zero-based IODA pagination, Atlas timestamp/packet checks, per-source failures, searchable tables and versioned snapshots.

**Repository boundary:** this update documents the live changes; it does not synchronize the application files below with live 2.0.0. Do not assume the repository code reproduces those corrections. No upstream data, credentials or new archival release are included.


An independent scientific web observatory for exploring the physical and measured geography of internet infrastructure.

The project keeps four evidence classes separate:

- published submarine-cable and landing-point geography;
- public interconnection-facility records;
- RIPE Atlas latency and packet-loss observations;
- RIPE RIS routing visibility and IODA disruption history.

It does **not** calculate an opaque fragility score, predict outages, expose private traffic engineering, or convert geographic proximity into causation.

## Live observatory

https://sebastienspiess.ch/internet/

## Methods

https://sebastienspiess.ch/internet/methods/

## Repository contents

- `app.py` — read-only web API and application routes
- `update_internet.py` — reproducible public-source update pipeline
- `templates/` — interface and methods documentation
- `static/` — presentation assets

Public-source snapshots are intentionally excluded from GitHub. Run the updater to retrieve current material under each upstream publisher's terms.

## Scientific boundary

Physical topology ≠ traffic ≠ measured quality ≠ resilience ≠ outage probability.

Published route geometry can be generalized. RIPE measurement coverage is uneven. Routing visibility depends on collectors. IODA anomalies require external causal verification.

## Author

Sebastien Spiess — independent data visualisation and scientific observatories, Switzerland.
