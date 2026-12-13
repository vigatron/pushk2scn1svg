## 11. Data limits and invariants

| Limit | Value | Where |
|---|---|---|
| Minimum source size | `-wndsz` bytes (default 128) | `VHSrcDataArray::LoadSource` |
| Maximum source size | 65 536 bytes (64 KiB) | `VHSrcDataArray::MAX_SOURCE_SIZE` |
| Minimum scan size | 2 bytes | `VHWideRangeScan::scanabs/scanrel` |
| Maximum scan size | 65 536 bytes (64 KiB) | `VHKeyFingerPrint::MAX_RANGE` |
| Position type | `size_t` | `VHKeyFingerPrint` |
| Values tracked | 256 | `VHWideRangeScan::MAX_ELMS` |
| Fingerprint memory | 8192 bytes each, ~2 MB per scan | `VHKeyFingerPrint` |
| Window block sizes | 64, 128, 256, 512 bytes | `VHDocWnd::kBaseChunkSize` |
| Window sheet canvas | 3200 x 2400 px | `VHDocWnd` |
| DNA sheet canvas | 2800 x 2600 px | `VHDocDNA` |
| DNA rows | 256 | `VHDocDNA::Gen256Stat` |

The maximum source size for processing is 65 536 bytes (64 KiB). The cap is
the size of the per-value bit set in `VHKeyFingerPrint` (`MAX_RANGE`); the two
constants (`MAX_SOURCE_SIZE` and `MAX_RANGE`) must be kept equal. Positions
themselves are `size_t`, so the limit is no longer a 16-bit index floor:
raising it is a matter of the two constants plus the matching documentation.
Larger files are rejected by `VHAppCoreCfg::ParseArgs()` before the output
folder is created (exit code `1`) and re-checked by
`VHSrcDataArray::LoadSource()` (exit code `3`) in case the file grows between
the two phases. A source of exactly 65 536 bytes is accepted and covers
positions `0..65535`.
