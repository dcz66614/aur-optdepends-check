# P146 Pilot Protocol (frozen 2026-12-27, before any outcome)

Mechanism: an orphaned AUR package (Maintainer null in the AUR
metadata snapshot) declares an `optdepends` entry whose package
name resolves nowhere: not an AUR package name, not in any AUR
`provides`, not an official core/extra/multilib package name, and
not in any official `provides`. Optional dependencies are never
validated when the declaring package is built or installed, so a
renamed/deleted optional dependency rots silently; the advertised
optional feature becomes uninstallable and no maintainer remains
to notice. Static metadata only; no package code executed, no
PKGBUILD fetched.

Frame: one snapshot of https://aur.archlinux.org/packages-meta-ext-v1.json.gz
plus official core.db / extra.db / multilib.db from
https://geo.mirror.pkgbuild.com/<repo>/os/x86_64/<repo>.db, all
downloaded once, SHA-256 recorded, and reused for classification
and replay. Estimand is this frozen snapshot only.

Declarant: Maintainer is null, and OptDepends contains >=1
supported entry. Supported entry: after stripping, the head
(text before the first ": " description separator, or the whole
string) matches ^[a-z0-9][a-z0-9@._+-]*((>=|<=|=|>|<)[^:\s]+)?$
(name plus optional version constraint; presence of the name is
the estimand, constraint satisfiability is not assessed).
Unsupported entries are ignored and counted.

Exclusions: every package name in the P129/P130/P131/P132 pilot
unit files and the P132 main unit files (prior AUR pilots), so no
unit is reused across studies.

Selection: declarants in SHA-256 hash order of
"p146-aur-orphan-optdepends-v1:<name>@<version>"; pilot = first
36; additional pool = remaining declarants (must be >=240 for GO).

Classification per pilot unit:
- F (confirmed): >=1 supported optdepend name absent from the
  full inventory (AUR names + AUR provides names + official
  names + official provides names; provides entries reduced to
  their name part the same way).
- N: every supported optdepend name resolves in the inventory.
- U: unit record cannot be parsed/classified from the snapshot.

Gates (all required for GO): F >= 3/36; conclusive (F+N) >= 33/36;
additional pool >= 240; synthetic controls all pass; replay of
the first 6 pilot units from the saved snapshot files reproduces
class and unresolved-name list exactly. No pooling of pilot into
any main study; no rescue, no rule changes after outcomes.
Amendments only if outcome-blind and recorded in AMENDMENTS.md.

Disclosure: a name available only in an unofficial repository
counts as unresolved; self-references resolve (own name is in
AUR names). Version constraints on optdepends are not assessed.
