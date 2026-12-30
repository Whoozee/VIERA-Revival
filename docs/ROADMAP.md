# Roadmap

| ID | Task | Gate / evidence | Status |
|---|---|---|---|
| R01 | Compare official images | hashes, file inventory | Completed in prior phases |
| R02 | Identify HLS-related components | phase4_literals.csv | Static evidence only |
| R03 | Build a local media test prototype | 7 automated tests | Local tests passed |
| R04 | Test USB and DLNA playback | completed TEST_PROTOCOL.md | Hardware pending |
| R05 | Validate authorized H.264 live stream | actual playback, no stalls for 15 minutes | Blocked by R04 |
| R06 | Trace regional config | compatible disassembler, verified call graph | Research |
| R07 | Verify DVB-T2/HEVC hardware | exact BOM and physical board from technician | Hardware pending |
| R08 | Determine safe recovery | documented and validated restore route | Blocker |
| R09 | Native player experiment | R06/R08 and proven ABI | HOLD |
| R10 | YouTube | official supported client or authorized integration | Unverified |
| R04a | Host LAN diagnostics and byte-range compatibility | Phase 5 probe and regression tests | CI passed (Windows/Linux); physical LAN pending |
| R05a | Finite synthetic MPEG-TS rehearsal (host only) | Phase 6 tests, FFmpeg and ffprobe | CI passed; physical TV pending |
| R05b | Offline channel catalog and profile planner | Phase 7 validation tests; manual TV evidence | CI passed; no source access |
| R05c | Bounded local-file transcode and host speed screen | Phase 8 real HEVC input integration test | CI passed; physical playback pending |
| R05d | Lightweight desktop control panel | Phase 9 controller tests and GUI smoke check | Implemented; CI and physical testing pending |

## Rules for agents

Work incrementally; preserve original firmware. Cite source and exact file offset for reverse-engineering conclusions. Never mark hardware success from string evidence alone. Run tests and record failures. Do not copy regional executables to the TV or flash any package before R08. Do not bypass subscription, DRM or provider access controls. Prefer local authorized sources. Keep all proprietary images outside Git. Every phase should end with evidence, limitations, and next gate.
