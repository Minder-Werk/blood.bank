# blood.bank

## Draw Blood

Explore independent names and ideas or locate a declaration. The native CLI is written in Blood 0.0.26. It needs no Python, SQLite, model or server. Build and run from this directory with Blood and a compatible Clang installed.

```sh
blood check
blood test --engine native
blood build bank.main --release -o draw
./draw draw
./draw draw context 0 clot 0
./draw ideas heartbeat 0
./draw names pulse 1
./draw find std.Map.get_view
printf 'get_view\nswap_remove\n' | ./draw serve
```

**Draw** returns one candidate and one independent idea. There is no stored relation, reservation or usage log. The 2,888 [name candidates](pools/names.txt) are a snapshot of unused short names against the bundled index. The 192 [ideas](pools/ideas.tsv) cover 24 topics from local inference to reproducible testing. They are possibilities inspired by engineering work, not product claims. The name snapshot is unaware of live reservations. Check actual availability before adopting a name.

Use `draw [idea-filter] [idea-offset] [name-filter] [name-offset]`. Omit offsets for random exploration. Supply both for reproducible selection. Offsets wrap independently. Use a quoted '*' for any value. Filters match case-sensitive substrings, with exact names preferred. A miss returns a dash. The standalone names and ideas commands take one filter and one offset.

**Find** accepts a short or qualified name and an optional trusted inventory TSV path. **Serve** takes an optional TSV path and accepts one UTF-8 name per line on stdin (256 bytes maximum). It caches the index for the process lifetime. Output is a space-separated list of file:line locations. A trailing + indicates omitted matches. A dash means no indexed match. Restart after refreshing the TSV. Confirm hits against the current source, especially after edits. Use plain paths without whitespace and the seven-column registry/std.tsv layout. The index includes private declarations. A location does not imply a callable public API.

[Benchmark and counterexamples](bench/README.md)

---

## Legacy local registry (Python and SQLite)

The previous agent protocol below remains separate. It manages claims and its original vocabulary includes purpose hints. Draw Blood reads neither those hints nor the legacy database.


An English vocabulary and local function registry for [blood.work](https://github.com/Minder-Werk/blood.work). Look for reusable work before reserving a new name.

## Start

Python 3.9+ with SQLite 3.24+. No external dependencies.

```sh
python3 test_bank.py
python3 bank.py --scope fabric
python3 bank.py --ready heartbeat
python3 bank.py --build names.sqlite
python3 bank.py --db names.sqlite --serve
```

The last command reads one JSON object per line and writes one reply per line. Multiple local processes may use the same file. Each reply has either `ok` and `result`, or `ok: false` and `error`.

## Agent workflow

1. Use `lookup` to find existing claims and registrations by purpose, path or signature. Reuse an existing function if its contract fits.
2. Use `search` to find vocabulary by meaning or name. These are suggestions. Check the actual package and standard library before implementing.
3. Claim one qualified path with a short description of the behavior. Keep the receipt private.
4. Renew during work, release abandoned work or register the signature and source after verification. Include an immutable source revision where possible.

```jsonl
{"op":"lookup","query":"heartbeat"}
{"op":"search","query":"heartbeat"}
{"op":"claim","path":"blood.trace.pulse_gap","agent":"worker-a","description":"Measure milliseconds since the last heartbeat.","ttl":1800}
{"op":"status","path":"blood.trace.pulse_gap"}
{"op":"register","path":"blood.trace.pulse_gap","agent":"worker-a","receipt":"REPLACE_WITH_CLAIM_RECEIPT","signature":"pub fn pulse_gap() -> u64","source":"example/src/trace.blood#pulse_gap"}
{"op":"history","path":"blood.trace.pulse_gap"}
```

The source and signature above are illustrative. Renew and release take the same path, agent and receipt as registration. Renew accepts a fresh TTL of 1 to 86,400 seconds. The default is 1,800 seconds. Expiry frees the path even before another writer arrives. Registration is permanent in this prototype. The history view keeps one row per claim, including expired and released attempts. It does not record individual renewals.

## Names and scope

The seed has 2,992 entries. Of the 2,973 function candidates, 2,428 have suggested uses and 545 are unassigned roots. Generated pairs need review. The fabric view contains only the original shortlist, the project and the registry.

| Registry label | Proposed path | Meaning |
| --- | --- | --- |
| BloodPulseGap | `blood.trace.pulse_gap` | Measure time since the last heartbeat |
| BloodClot | `blood.stream.clot` | Coalesce pending writes |
| BloodLineBreak | `blood.trace.line_break` | Detect a missing parent revision |
| BloodGetView | `blood.bank.get_view` | Borrow a matching value when present |

Catalog symbols are stable lookup keys. Use the vocabulary view's function_name for code. Repository dots are a project convention. For Blood code, follow `blood guide naming`, `blood guide language` and `blood guide packages`. Use snake_case, avoid repeating the namespace and respect ownership verbs. Use the compiler's lexicon lint and inspect real signatures with `blood map --sig`. The prototype covers lowercase module functions under blood.* and does not model type methods or overloads.

## Boundaries

This is a trusted local prototype. Agent labels are self-reported. Receipts protect API operations, while a process with file access can modify the database directly. Keep the database on a local disk, restrict access and never commit receipts or live data. There is no network listener, independent identity verification or cross-host coordination. A registration records a declaration. It does not prove that the source exists, compiles or passes tests.

Version 3 changes the schema. Build a fresh file. Retain any earlier database and review its bindings before manually importing them with descriptions, signatures and source references. Building never overwrites a file. Separate databases do not coordinate claims.

## Evidence boundary

Every claim and registration returns `evidence: "unverified"`. Two descriptions can be identical. Paths are exclusive, behavior is not. A successful claim gives no guarantee about which concurrent agent wins.

For a reproducible contract, record the exact revision and toolchain, compiler-reported signature, ownership and effects, units, fixtures, seed and replay evidence. Keep sampled checks separate from proofs. Use Blood's existing verification tools. Never grant a passing verdict from an agent declaration alone.

## Source inventory (v3)

Start with `resolve` on an exact path or a short name. The indexed SQLite snapshot is the local cache. No model or network call is required. Keep the process open, store details by record ID and send a known ID on later exact requests.

```jsonl
{"op":"resolve","query":"std.Map.get_view"}
{"op":"resolve","query":"std.Map.get_view","known":"cf4f2ddbd6d97182"}
{"op":"detail","query":"cf4f2ddbd6d97182"}
{"op":"rule","query":"What goes in a name"}
{"op":"suggest","query":"heartbeat"}
```

Resolve returns up to three [path, ID prefix, visibility] rows within 320 serialized result bytes. Null indicates an unchanged single hit. An empty list means no hit. Detail requires an unambiguous prefix. Private declarations are for discovery only. No behavioral equivalence is inferred.

* lexicon stores the introductory section and six topics from [Blood naming](https://github.com/anomalyco/blood/blob/6dd66d6154a1513bfb869f224e97d36e70cdfd83/docs/guide/naming.md).
* observed stores 1,820 static declarations in 102 selected std files at that revision. See registry/LICENSE.upstream. This is a partial index. No compiler or build confirmation is implied.
* proposals excludes observed short names and live claims or registrations. This conservative filter is scoped to the loaded snapshot. The same short name may still be reused under another namespace. Legacy search covers the entire vocabulary.
* history records agent declarations separately. Use lookup for active claims and registrations.

The five internal modules are line (source extraction), type (declared effects), proof (record fingerprint only), guard (response budget) and test (regressions). All share this release. No external submodule checkout is required.

### Refresh locally

Run from the bank checkout. Use a clean, trusted revision and capture each source project separately. Check that the project and revision you supply describe the files on disk. A revision label is not independently attested.

```sh
python3 registry/line.py /path/to/checkout project_name FULL_COMMIT_SHA > /private/project.tsv
python3 bank.py --build /private/new.sqlite --inventory /private/project.tsv
```

Repeat --inventory for multiple projects. Existing project IDs are replaced in the new build. Rebuild with the same seed and inventories for stable IDs. Retain the previous database and reconcile live claims separately before switching. Never commit private inventories. The scanner recognizes line-leading fn, pub fn and priv fn declarations and common multiline signatures. Attributes on the same line, nested declarations, macros and unusual grammar can require compiler inspection. Unknown contracts, test results and units are not fabricated.
