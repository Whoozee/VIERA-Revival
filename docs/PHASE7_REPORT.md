# Phase 7 — offline channel catalog and compatibility planner

Date: 2026-12-30. Parent Phase 6 commit 8246d23. Phase 6 CI runs [52652822963](https://github.com/Whoozee/VIERA-Revival/actions/runs/52652822963) and [52652804877](https://github.com/Whoozee/VIERA-Revival/actions/runs/52652804877) succeeded. PRs #1 and #2 remain open. No TV access.

## Scope / acceptance

R05b is preparation, not R05. Build a local JSON catalog (up to 500 entries, 1 MiB file limit), validate IDs, names, HTTP(S) syntax and operator-confirmed authorization with a recorded basis. No live sources are included. Example uses example.invalid and pending authorization. The planner must not use a network, perform DNS, launch a player, call FFmpeg or write firmware. URL/authorization notes stay out of output; channel IDs/names are intentionally included, so never put secrets in these fields. Local configurations and M3U files are ignored by Git. This is not a secret store.

## Compatibility gate

The input evidence is manually reported, not automatically verified by the planner. For each of h264-aac, h264-ac3 and mpeg2-mp2, require successful video and audio in the matching LAN TS clip and 900 uninterrupted seconds of matching Phase 6 live video and audio on TX-P50ST30E. Record actual observations only. Do not copy positive results from the host CI. See TEST_PROTOCOL.md and PHASE6_REPORT.md. A false/missing observation keeps the profile unavailable; wrong-model and malformed evidence are rejected.

Prefer a verified matching codec pair when operator-provided source metadata is available; otherwise prefer h264-aac, then h264-ac3, then mpeg2-mp2 among verified profiles. Matching codec names alone do not prove direct play: container, level, bitrate, dimensions, transport, TLS and provider authorization remain separate requirements. No automatic stream probing or transcoding is attempted. Status review-ready means ready for a future engineering/rights review only; streaming_enabled remains false.

## Use

Copy examples/channels.example.json and examples/tv-evidence.example.json to local/; edit them locally after testing. Run python tools/channel_plan.py --catalog local/channels.json --evidence local/tv-evidence.json. Exit 0: at least one entry and all entries review-ready; exit 2: invalid/empty/blocked input. stdout is JSON on a valid input (including blocked catalogs). stderr is a validation error for malformed input. No URL is fetched. Do not publish local files.

## Verification

15 new unit tests: missing evidence, pending rights, preference, fallback, duration, audio/video/interruption, model, input types, URL syntax, IDs, authorization basis, redaction/offline planning, schema, example and size limit. Existing 24 test methods retained. CI pending for this revision; no local run claimed.

## Next gate

Complete physical R04 and the matching 30 s/900 s Phase 6 stream rehearsal. Before a real source experiment, verify its access conditions separately, define the source transport/security handling and validate a local input transcode. An authorization status is an operator declaration, not proof of legal rights. Never add protected service URLs, credentials or copyrighted Panasonic code to the public repository. No real IPTV, HLS client, YouTube, DVB-T2 or HEVC support claimed.
