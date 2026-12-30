# Phase 8 — local-file transcoding and host speed screen

Date: 2026-12-30. Parent 44723ba. Both Phase 7 CI runs succeeded: [52654435184](https://github.com/Whoozee/VIERA-Revival/actions/runs/52654435184), [52654419647](https://github.com/Whoozee/VIERA-Revival/actions/runs/52654419647). Stacked PR; no hardware access.

## Scope and acceptance
R05c is host-only. A bounded local-file conversion using FFmpeg with explicit video and audio mapping, MPEG-TS, 1280x720 at 25 FPS, square pixels, 48 kHz stereo. Input aspect ratio preserved with padding; H.264 Main L3.1 or MPEG-2. Profiles match Phase 6. Only regular, trusted, locally authorized unencrypted files with allowed container extensions. No playlists, URL sources, network protocols, shell or credentials. Limit input to 8 GiB, requested output to 120 seconds, FFmpeg output to 128 MiB, and threads to 1–4 (codec-internal thread use can differ). A timeout bounds the encoder; verify output using ffprobe, then exclusively create destination. No overwrite; incomplete temporary output removed. Source files are not changed.

## Measurement
speed_x = FFmpeg output timestamp seconds / elapsed wall seconds. CPU core equivalents = FFmpeg (user + system CPU seconds) / elapsed wall seconds, when benchmark fields are available. This is not whole-system CPU utilization. Average total bitrate is file size times 8 divided by measured duration. Thresholds for screening: below 1x slower than real time; 1–1.25x marginal; 1.25x or above provisional headroom. These are engineering heuristics, not TV or live IPTV acceptance criteria. Short samples can underestimate or overestimate sustainable performance. No automatic hardware acceleration or network playback. Report requested vs actual duration (short sources may end early).

## Tests and follow-up
Nine unit test methods and one real integration method with three subtests. The latter generates an original 2-second HEVC/AAC fixture and converts it to all three profiles, verifying dimensions and codecs. Linux CI requires FFmpeg/ffprobe and libx265/libx264; Windows runs the test if tools exist. CI pending; no local execution claimed. No physical test or speed measurement on the user's own computer yet.

For older PCs compare the same 30–120-second trusted input under identical conditions with 1, 2 and 4 threads and both presets. Save local results and verify output via USB. Do not equate codec compatibility with acceptance of DLNA live streams. Complete R04/R05a before exposing real IPTV. This tool produces files, not a continuous external-source streaming service, and does not change firmware.
