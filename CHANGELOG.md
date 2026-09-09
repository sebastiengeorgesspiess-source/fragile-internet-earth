# Fragile Internet Earth — operational changes

This changelog documents the deployed observatory. This documentation update does not synchronize this repository's application code with the live 2.0.0 deployment. Public upstream data are not included.

## 2.0.1 — 2026-09-09

- Restore the existing CARTO basemap key accidentally omitted in 2.0.0 and bump the frontend asset version. No new credential or provider was introduced; measurement data are unchanged.
- Three authenticated tiles returned valid PNGs. A downloaded tile was visually checked without the API-key watermark; frontend regression checks passed.

## 2.0.0 — 2026-09-09

- Count 690 distinct cable IDs rather than 708 geometry features; expose source-labelled active/planned states and the 2026-03-12 source revision separately from retrieval time.
- Replace nearest-endpoint cable inference with explicit published cable/landing associations. Mapped coordinate coverage remains distinct from association coverage.
- Correct IODA's zero-based pagination (page 0, then all needed pages), window-filter and deduplicate exact signal records; expose 20-country selection and per-country retrieval outcomes. Signals are not unique outages.
- Restrict Atlas measurement 1001 to validated K-root IPv4 ping results, connected located probes, one latest result per probe, ≤24-hour age and ≤5-minute future tolerance. Reject impossible packet counts; distinguish all accepted probes from responding RTT samples. Explain anycast, packet-weighted loss and sparse samples.
- Server NTP synchronization confirmed. Future-dated observations were present in upstream responses; no established root cause or provider confirmation. Exclude/record anomalies rather than reinterpret their times.
- Correct the RIPEstat documentation link and show per-source/country dates and preservation status. Country ASN registration is not physical geography or uptime.
- Search and pagination expose every table row. Preserve independent sections on a failed layer request and allow request retries. Escape source text in tables/popups.
- Publish immutable versioned data snapshots with an atomic current pointer. API version parameters pin a release; provide a full snapshot and checksums for each named file.
- Preserve existing raw snapshots and daily refresh schedule. No original data or backups deleted.
- Validation: 12 Python tests, frontend mock tests, real-source rebuild and named-file checksum/API checks. Not a claim of independent verification of every upstream observation.

### Remaining source limitations

The cable mirror remains a dated March snapshot; daily download does not imply a current inventory. Active/planned labels are as reported in that snapshot, not independently verified operations. IODA covers selected countries and detector visibility, not all outages. Atlas timestamps and ICMP behavior can be unreliable; the filtering thresholds are operational safeguards, not universal scientific standards. Contacting providers or changing cable licensing arrangements was not required for this release and has not been done.

### Verified deployment snapshot

On 2026-09-09, the validated snapshot contained 690 cable systems (596 source-labelled active, 94 planned), 708 geometry features and 3,796 IODA signal records across the 20 selected countries. These counts describe that snapshot, not permanent live totals or unique outages.

The public HTTPS completion check encountered a Cloudflare managed challenge (403). Origin/application tests and local frontend tests passed; no claim is made that the challenged public automated check passed. No access-control rules were changed.
