# Function location benchmark

Linux x86_64, Blood 0.0.26 release build, Clang 19, ripgrep 15.2.0. One shared host. 31 shuffled repetitions per method per case after warm-up. [Raw summary](measurements.json) gives median and nearest-rank p95 in microseconds. The external Python measurement harness is separate from the native tool.

| Query | rg -j1 ms | Fresh Blood ms | Resident Blood ms | Tokens: source line / compact rg / Blood |
|---|---:|---:|---:|---:|
| swap_remove | 17.75 | 6.40 | 0.158 | 42 / 8 / 7 |
| swap_remove, file known to rg | 10.03 | 5.74 | 0.147 | 42 / 8 / 7 |
| get_view, six hits | 18.14 | 6.32 | 0.100 | 227 / 50 / 44 |
| absent_draw_xyz | 17.98 | 8.67 | 0.045 | 0 / 0 / 1 |
| new, truncated | 16.43 | 5.76 | 0.045 | 1371 / 434 / 50 |

**What changes the conclusion**

* A preloaded in-process dictionary took 4–9 microseconds median, beating pipe transport. If a caller already owns an index, reuse it. Direct Python reading of one known file took 263 microseconds median and beat the resident process at p95 (440 vs 4,056 microseconds).
* A new process pays for loading the TSV. The first resident request took 4.59 ms. Process startup, IPC and scheduling matter. The file cache was not flushed. The cost of creating the TSV is excluded.
* All 1,820 qualified lookups matched the index used to build the map. This checks transport fidelity only. Source scans independently checked five short-name cases. For new, only six of 46 locations fit. Do not count omitted results as savings. A newly added fixture function was visible to rg and absent from the static index.
* Tokens use o200k_base on stripped stdout, excluding requests and tool envelopes. Full source lines carry additional information. Compact rg is a closer comparison, including its trailing separator. Formatting the same location identically eliminates the difference. No end-to-end model savings are established.

## Reproduce

Build draw as described in the root README. Prepare a clean directory containing only the 102 std files listed in column three of registry/std.tsv, retaining their paths. Use anomalyco/blood revision 6dd66d6154a1513bfb869f224e97d36e70cdfd83. Install tiktoken for the benchmark environment and put rg on PATH. From the project root run:

```sh
python3 bench/lookup.py /path/to/corpus
```

The script writes measurements.json in the current directory. Keys are fast (single thread), rg (path sorted), fresh (new process), pipe (resident process), dict (in-process control), direct (one known file) and lines (unabridged rg output).
