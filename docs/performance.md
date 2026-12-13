## 9. Performance

Measured on a desktop x86-64 machine, release build, two samples:

- 16 384 bytes (`data/backobjs_recombo.cells`);
- 65 536 bytes — the four-times repetition of the same file, i.e. the current
  upper limit.

| Metric | 16 KiB | 64 KiB |
|---|---|---|
| Wall time, all three documents | ~0.14 s | ~0.86 s |
| Peak RSS | ~10.6 MB | ~18.3 MB |
| Window sheet | ~319 KB | ~1.2 MB |
| DNA ABS sheet | ~1.38 MB | ~5.36 MB |
| DNA REL sheet | ~1.36 MB | ~5.35 MB |
| DNA ABS line elements | 16 384 | 65 536 |

The algorithm is linear in input size, and the output size is linear as well:
each recorded position becomes one `<line>` element, so the DNA sheets grow
proportionally to the source. With the 64 KiB cap the documents stay in the
5 MB range and the whole run stays below a second on a desktop machine.
Random data is heavier than structured data (more distinct values per block
drawn in the window sheet): 64 KiB of `/dev/urandom` takes about 2 s and peaks
at ~31 MB RSS with a ~14.8 MB window sheet.

If the cap is lifted further, the first bottlenecks will be the
`std::vector<std::string>` accumulation inside `VHSVG` (one heap string per SVG
element, flushed with `std::endl`), one `<line>` per marked position without
coordinate deduplication, and two independent full passes for ABS and REL.
