# Phase 5 — LAN compatibility and diagnostics

Date: 2026-12-30. Baseline main commit a4878d4; its GitHub Actions run 52649791889 succeeded.

## Scope and acceptance
- Preserve the original four synthetic test clips and all firmware safety gates.
- Provide a diagnostic client targeting only the explicitly selected private IPv4 server, with optional one-interface SSDP search; avoid HTTP proxies and redirects.
- Expose a machine-readable result for device description, catalog, HEAD and byte-range access. Exit nonzero on failure.
- Return DLNA byte-range capability and streaming mode when requested; no invented DLNA profile or time seeking support. Add sanitized server request logs and SSDP error visibility.
- Extend the existing seven loopback tests with seven regression tests. Run CI on Windows and Linux.

## Limitations
No live IPTV source, continuous stream, TV runtime, multicast between physical devices, event subscription, DLNA certification or HEVC support is established. This stage is a prerequisite for R04, not proof of R05. Test clip filenames remain allowlisted. Use only a trusted local network; this lab is not a production server.

## Physical test
1. Follow TEST_PROTOCOL.md; ensure the computer and TV are on the same regular LAN (not isolated IPTV VLAN).
2. Generate clips and start the server; run lan_probe.py from the server PC, then another PC if available. Optionally add --ssdp-interface with that client's local IPv4.
3. On TV open Media Server. Inspect server log for SSDP, description, control, media requests. Report the first failing step and actual TV error; do not share private network identifiers.
4. Only after a playable clip is confirmed, select that format for a finite 15-minute synthetic stream rehearsal. Authorized live sources follow separately.

Host tests: submitted to CI, outcome recorded in the PR check status. No local execution claimed for this revision.
