# Phase 6 — finite synthetic MPEG-TS experiment

Date: 2026-12-30. Parent Phase 5 commit c984ef1. Both Phase 5 CI runs passed: https://github.com/Whoozee/VIERA-Revival/actions/runs/52651150711 and https://github.com/Whoozee/VIERA-Revival/actions/runs/52651129972. The Phase 5 PR is still open; this is a stacked development branch.

## Acceptance and scope

Host-only prerequisite R05a, not R05. Build opt-in finite synthetic stream with generated 720p25 video and 48 kHz stereo tone; no remote sources or credentials. Fixed codec profiles h264-aac, h264-ac3 and mpeg2-mp2. Expose one DLNA item, no claimed length or seek ability. HEAD requests must not launch FFmpeg. Reject ranges; permit at most one encoder. Bound stream length to 1–900 s, watchdog to length + 30 s; stop subprocess on disconnect or server close. Preserve Phase 5 tests.

Host checks: nine new unit tests with mocked encoders and one real integration test with three profile subtests, using FFmpeg plus ffprobe; Linux CI requires tools, Windows may skip real encoder test if unavailable. CI is the source of actual outcomes; no local run claimed.

## Physical test gate (still pending)

1. Complete R04 from TEST_PROTOCOL.md; at least one TS clip must play with sound.
2. Select its matching profile. Start dlna_lab.py with --live-seconds 30 --live-profile PROFILE. Open VIERA Live Test in Media Server. A probe checks only metadata/HEAD, not real playback.
3. Record whether listed, opened, video, audio, uninterrupted time, error and server log summary. If 30 seconds plays, repeat with 900 seconds. No private IPs/MACs in public logs.
4. If TV demands Content-Length, byte ranges, DLNA profile ID or time-seek, do not fake these values; investigate compatibility or finite-file fallback. DLNA live behavior is not guaranteed on 2011 devices.
5. Authorized IPTV and real-time transcoding of input channels are separate future tasks after R04/R05 acceptance. No firmware, DRM or subscription changes.

A generated stream is not a broadcaster or actual IPTV. There is no channel playlist, shared real-time broadcast, transcoding of an external input, HLS client, or YouTube support yet. All streams are generated on the PC. No hardware verification.
