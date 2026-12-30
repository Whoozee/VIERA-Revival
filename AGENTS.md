# VIERA Revival — agent instructions

Read README.md, docs/ROADMAP.md, docs/PHASE4_REPORT.md and docs/TEST_PROTOCOL.md before changing anything. Treat Phase 2–4 as historical evidence, not proof of actual TV operation.

## Scope and gates
- Primary target: Panasonic TX-P50ST30E, firmware 1.323. Compare ST30B 1.224 offline only.
- Prioritize local LAN/DLNA testing using generated clips and authorized content. Do not promise live channels or YouTube before actual playback tests.
- Never cross-flash, change EEPROM, write firmware, or deploy native code without separately established hardware compatibility, recovery and owner approval. Do not advise unqualified live plasma-TV electrical work.
- Do not bypass DRM, subscription or provider access controls. Never commit proprietary firmware, extracted system files, keys, credentials, personal network details or serial numbers.
- Distinguish static evidence, hypotheses, host test results and hardware-verified results. Preserve original evidence and append corrections with source and date. Record exact file offsets for static results.

## Working method
1. Select the next unblocked roadmap item and document acceptance criteria.
2. Make small changes with focused tests; do not overwrite historical reports.
3. Run python -m unittest discover -s tests -v. Record OS, command and actual result. Do not claim CI success without checking GitHub Actions.
4. Update roadmap and add a phase report describing results, limitations, and next gate.
5. Prefer a feature branch and a pull request. Never force-push or merge unreviewed hardware experiments.

No release license has been selected for original code yet; preserve third-party notices and do not redistribute Panasonic binaries.
