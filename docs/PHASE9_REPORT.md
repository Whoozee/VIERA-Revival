# Phase 9 — desktop control panel

Date: 2026-12-30. Parent 997d33b. Phase 8 CI succeeded: https://github.com/Whoozee/VIERA-Revival/actions/runs/52737259738 and https://github.com/Whoozee/VIERA-Revival/actions/runs/52737239751.

## Design and scope
Tkinter/ttk desktop UI, Ukrainian labels, left navigation and right workspace. Standard library only, no browser server or extra Python packages. Overview, media server, local transcode, offline catalog. Default loopback bind; explicit private IPv4 for TV, optional SSDP and finite synthetic stream. Generate original clips only in an empty dedicated folder; existing generation commands now have timeouts. All prior hardware/authorization gates remain. No automatic LAN exposure, real IPTV connection, native TV software, credentials, or firmware writing.

Headless Controller wraps existing functions; one long task at a time in a worker thread, queue for UI events, Tk updates on main thread. Close waits for server shutdown; active tasks must finish before closing. No cancellation yet. Routine exceptions report type rather than file paths or URLs; detailed server logs remain on console. CPU percentage uses deltas from /proc/stat (Linux) or GetSystemTimes (Windows), not process-specific CPU utilization. Missing samples display unavailable. No persistence of settings yet; catalog is validated but not edited in UI.

## Verification
Eight new controller tests: CPU calculation, generation guard, HTTP lifecycle and probe, private binding, worker results, error redaction, catalog and transcode delegation. Linux CI adds virtual-display GUI construction smoke check (requires Tk and Xvfb); Windows controller tests do not establish GUI behavior. Existing 49 methods retained; CI pending. No local execution claimed, no visual screenshot or physical TV results.

## Next gate
Use the desktop UI to complete TEST_PROTOCOL.md, record actual LAN clip results and run the matching Phase 6 30/900-second synthetic channel. A successful GUI launch is not a successful TV test. Before expanding real IPTV, review the stacked PRs and integrate their verified changes in dependency order. Native firmware/recovery remains HOLD.
