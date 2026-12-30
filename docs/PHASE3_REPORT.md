# VIERA Revival — Phase 3 (historical research summary)

Prior read-only audit verified 15 selected files against the Phase 2 inventory and recorded 161 literal/regex matches including kernels.

- Kernel strings: mn10300 only supports RELA relocations; sys/mn10300/mn10300/nand_base.c; sys/mn10300/dtv/piedrv.c. Strong evidence for MN10300 family; exact core, ISA and toolchain unverified. initcfg and tvsh are ELF32 big endian, statically linked, stripped, FreeBSD 8.1 ABI.
- initcfg references outer_model_id, inner_model_id, ext_model_id, /tmp/MODEL_CONFIG and /work/fake_eeprom. tvsh contains model IDs, COUNTRY and /dev/dtv/ttuner0. Runtime configuration path remains a hypothesis.
- E model data pe50st30e.dat: 4255 bytes; B pe50st30b.dat: 15166 bytes. Do not transplant.
- Correction: IC6700 is the candidate demodulator in related models (C1AB00003273); IC6750 is associated with power regulation. Exact ST30E population unconfirmed. Technician inspection only if necessary.
- UK hls_player: static ELF, socket parameter, H264/MPEG2/MPEG4/HEAAC/AAC-LC literals. No runtime tests or confirmed HEVC.

Sources: https://www.manualslib.com/manual/2483043/Panasonic-Tx-P42st30b.html?page=34 and https://www.manualslib.com/manual/4249133/Panasonic-Tx-P42gt30b.html?page=107

Full historical report and offsets retained in local archive; no new firmware created.
