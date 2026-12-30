# VIERA Revival — Phase 2 (historical research summary)

Inputs: user-supplied P112_1323.zip (ST30E) and P112_1224.zip (ST30B). Both ZIP CRC checks passed in the prior audit. No write to TV or original archives.

- UFS2 big endian, 16 KiB block, 2 KiB fragment, 256-byte inodes. Mounts: fma4 root, fma5 /usr, fma6 /lsidata.
- Regular files: 1600 in 1323, 1728 in 1224. Common 1544, identical SHA256 1430, changed 114; only 1323: 56; only 1224: 184.
- 99 and 107 ELF files respectively, ELF32 big endian, FreeBSD OSABI, e_machine=0x1040.
- with-dvb-t2 occurs in seven files in each image. The LISP files play-market.lsp and timer-fun.lsp have identical hashes. Strings do not establish hardware support.
- UK-only /usr/local/bin/hls_player (143964 bytes): contains .m3u8, EXTM3U, HTTP(S), references to curl and openssl. Both ajaxceplay binaries contain hls_player and .m3u8 references. Runtime not verified.
- Both /usr/target/startrc files are identical: automountd, fifosh, initcfg, pied, tvsh.

## Archive SHA-256
- P112_1323.zip: 0f73a0e840c31712b2381559a9eeb7a48514de810072fa2e5e1b691c677d824e
- P112_1224.zip: 36275d8f6651ad723658d55d08e3b6cf660ab59d3038afe05ed8f550e3eb8a36

Full historical report and inventories retained in local archive; this summary is not a new verification.
