# Phase 4 — HLS capability evidence and LAN test prototype

Date: 2026-12-30. Prior offline read-only analysis and loopback tests; no TV access.

325 file/term checks across 13 selected files, 66 positive pairs. EU ajaxceplay offsets: hls_player_parse_playlist 0xc4e8c, hls_player_connect 0xc4f50, #EXT-X-TARGETDURATION: 0xd6e94, #EXT-X-STREAM-INF: 0xd713c, H264 0xdd094. UK standalone hls_player also contains HLS tags. Absence of the standalone binary from EU update inventory is not proof of absence on the television.

Modern HLS, TLS and HEVC functionality remain unverified. Both packages have read-only /usr and /lsidata, tmpfs /tmp and writable JFFS2 /work. No writes or executable transplant.

Four generated 8-second clips: H.264/AAC MP4, H.264/AAC TS, MPEG-2/MP2 TS and H.264/AC3 TS. Experimental local server supports UPnP description, Browse SOAP, HTTP Range and SSDP reply formatting. Seven prior tests passed on Linux loopback; real multicast, Windows and TV playback unverified.

Reproduce: python tools/make_media.py media; python -m unittest discover -s tests -v. Physical test procedure: TEST_PROTOCOL.md.

Full report and CSV evidence remain in local archive; firmware remains HOLD pending recovery, ABI and compatibility.
