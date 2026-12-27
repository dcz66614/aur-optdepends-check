# P146 Main Protocol (frozen 2026-12-27, after pilot GO, before main outcomes are inspected)

Pilot result (separate, not pooled): F 3/36, N 33, U 0,
conclusive 36/36, additional pool 1,849, controls 12/12,
replay 6/6. GO gates all passed exactly at the F threshold.

Main sample: ranks 37-276 (next 240) of the same frozen
declarant hash order from the same snapshot files as the pilot
(AUR metadata + core/extra/multilib DBs, SHA-256 in
../summary.json). No overlap with pilot, no pooling. The pilot
script computed classes in memory for all declarants while
selecting; only pilot outcomes were printed or persisted, and no
main outcome was inspected before this freeze. That is disclosed
here rather than hidden.

Definitions, supported-entry parsing, inventory, exclusions, and
disclosures are identical to ../PILOT_PROTOCOL.md.

Gates (all required): eligible 240/240 classified from snapshot;
conclusive (F+N) >= 228/240; confirmed F >= 12/240; controls
12/12; replay of first 6 main units from saved snapshot files
exact (class + unresolved list); audit of every F unit by an
independent recount path (separate parsing code re-deriving
inventory membership per unresolved name, arm by arm) with
100% agreement; HTTP 429 count = 0 (no live requests in main).

Reporting: F/240 with Wilson 95% interval labelled as
model-based reordering uncertainty over the frozen frame, not
AUR-wide prevalence and not sampling error of a census.
Finite-pool context: 240 of 1,849 additional declarants.
Bounds [F/240, (F+U)/240]. Pilot reported separately.
