# P146 r2 audit (post r1 REVISE, read-only on frozen snapshot)

Script: scripts/audit_r2.py (attached). Raw output: AUDIT_R2.json
in the establishment folder. No outcome, gate, or claim changed.

## 1. Reconcile 1,885 vs 1,936
- Orphan records (Maintainer null): 15,416
- Orphaned optdepends declarants, all: 1,936 (F 182, N 1754) = CLI census 182/1,936 (9.4%)
- Excluded prior-study names: 384, of which orphaned declarants in this snapshot: 51 (F 3, N 48, 3/51)
- Study frame declarants: 1,885 (frame census F 179, N 1706, 179/1,885 = 9.5%)
- Identity: 1,885 + 51 = 1,936 exactly. Pilot 36 + additional 1,849 = 1,885; main hash-order positions 37-276 drawn from the additional pool. The 182 census is descriptive, not the estimand (22/240).

## 2. Groups / provider universe check
Strict study universe: AUR names 131,842, AUR provides 49,804, official names 15,846, official provides 7,440.
Expanded arms checked: official groups 106 (%GROUPS% in core/extra/multilib desc), AUR groups 876, loosely parsed provides (uppercase virtuals, epoch versions, .so forms: AUR 50,310, official 7,537), AUR PackageBase names 123,828.
Result: none of the 26 distinct unresolved pilot/main names (union of pilot 3 and main 24; python-pymic in both — r2 originally miscounted 27 by concatenation, corrected r3; list in AUDIT_R2.json unresolved_names_all_distinct) appears in any expanded arm, and expanding the universe by official groups, AUR groups, loose provides, PackageBase, or all together flips **zero** of the 276 sampled units. Group-named or virtual-provides optdepends therefore do not explain any F.

## 3. Negative-unit audit
All 251 pilot/main N units recounted from raw snapshot entries (not just a sample): 604 supported entries, each resolving in at least one of the four arms, **zero** entries failing all arms. Maintainer-null and version pin re-asserted per unit. A deterministic every-8th sample of 30 N units with their optdepends names is listed in AUDIT_R2.json / RECORDS.md for eyeball checking. This complements the original F-only audit (22/22 agree).

## 4. Unsupported entries
5 unsupported entries in non-excluded orphan records (matches summary.json): fdpp-git `COMMAND.COM` and proton-cachyos-native-msgwaitall `NTSYNC-MODULE` are declarants via other entries; owasp-threat-dragon `hunspell-en_US`, ponysay-free `util-say:`, python-pyxmpp2-git `python-dnspython:` are non-declarants. **No sampled pilot/main unit contains an unsupported entry**, so no sampled class can flip on parsing. `NTSYNC-MODULE` would resolve under loose provides; it is in no sampled unit.

## 5. Freeze provenance (hashes recomputed in r2, all match)
- aur-meta.json.gz: 15,678,603 B, SHA-256 424a305035023f230c486b02e077d4b909adf65aa7f1e3484a159ad9d28bd7c4
- core.db: 131,635 B, SHA-256 0afbb43cfc04b4d676e626015756d2f7af6dc87c418e4f00c5d622859e9396c2
- extra.db: 9,188,987 B, SHA-256 a24b44097c1a33ba489af1baf26b1558426cf0107edcb5832fb70df85b6ca0ad
- multilib.db: 86,436 B, SHA-256 b3084b83f29a348824fb7d66eae7be1283485bef7710042b9b4109a836fd0567
- PILOT_PROTOCOL.md: 2,676 B, SHA-256 0e2e7aa7791b2ba9fe8365b57b4f3199e14dca3faf9f1896d2b0cebbf31ae80a
- NOVELTY.md: 1,548 B, SHA-256 93fb21d931c3bbc78c534c6d5365f35530f1f3854f94036a34511365ec8f17d9
- main/MAIN_PROTOCOL.md: 1,549 B, SHA-256 cd8bd68c0fd6f713334a83eb0627441bfdc9baa6c1ba5c7700596306ae5c5a64

Timeline (filesystem mtimes, UTC 2026-12-27): PILOT_PROTOCOL.md and
NOVELTY.md 15:25:48, snapshot files 15:26:18-15:26:26, pilot
units/summary 15:31:46, MAIN_PROTOCOL.md 15:32:14, main units/
audit/summary 15:36:02. Protocol hashes match PROTOCOL_SHA256.txt
(0e2e7aa7...) and MAIN_PROTOCOL_SHA256.txt (cd8bd68c...), and the
snapshot hashes match summary.json sources. Disclosure stands:
the pilot script computed declarant classes in memory during
selection; only pilot outcomes were printed/persisted before the
main protocol freeze. r2 audit is post-hoc and changed no class.

## 6. r3 corrections (post r2 REVISE, audit_r2.py rerun)
- Distinct unresolved names: 26 (set union), not 27.
- PackageBase clustering: pilot 36 units/36 bases, F 3/3;
  main 240/239 bases (duplicate base beats-oss only), F 22 units/
  22 bases, rate 22/239 = 9.2%; pilot+main 276/275, 25/275.
- Loose provides dropped by strict ENTRY_RE: 603 (506 AUR +
  97 official); expansion flips 0/276 (section 2). CLI gained
  --loose-provides + docstring disclosure; exit 0 for F/N, 2 for
  input errors; %REPLACES% not a provider.
- Audit independence: main_run.audit_recount rebuilds arm sets
  with a separate regex but reuses run.parse_entry for OptDepends
  heads — disclosed in RESULTS.md/paper; audit_r2.py parses
  entries with its own parser.
- prior_names frozen: 384 names verbatim in run.py, SHA-256
  91f5e18432ad2cbe2da0c9faa548047dc91f842383dc31e335f109c5c86f47b0
  (sorted, newline-joined; prior_excluded_names.txt).
- Terminology: hash-order positions, not ranks.
