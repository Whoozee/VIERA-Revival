# Repository import

2026-12-30: core Phase 4 LAN lab, all five analysis/media tools, tests, CI and research summaries imported. The complete historical reports, large inventories, offsets and other generated evidence in the local 30-file VIERA-Revival-GitHub.zip package have not all been uploaded.

## Offline audit reproduction
- Phase 2: tools/ufs_audit.py expects local unpacked tools/1323/ and tools/1224/ directories with fma4/5/6 images. It writes local inventories into these directories.
- Phase 3: tools/phase3_audit.py expects the same images plus fma3 and the inventories from Phase 2.
- Phase 4: python tools/audit_phase4.py /path/to/phase3 evidence expects separately extracted selected files.

No firmware or extracted system binaries should be committed. The initial local package passed seven loopback tests on Linux; the three runtime Python files and CI match the original package by Git blob hash. Physical TV and real LAN playback remain pending. Do not infer native playback from static evidence.

## Import remaining evidence

The repository is no longer empty. Clone the existing repository, create an evidence-import branch, copy the remaining reviewed files from the local archive, inspect the diff and open a PR. Do not overwrite newer changes, force push or commit closed firmware. Only add the full historical reports and non-proprietary generated audit evidence.
