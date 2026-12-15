# EngAIn Master Handoff

**Updated:** 2026-11-25 (reconciled with `docs/continuity/`) · **EngAIn HEAD:** `e75923c1` (pushed) · **Trixel 3.2D HEAD:** `ccb3bf4` (pushed) · **godotnew HEAD:** `28d8c2a` (pushed)
*Previous update: 2026-10-28 at EngAIn `8f4bdf21`. §1–§5 below keep that text as history. Lines tagged **[2026-11-25]** were added or corrected during reconciliation.*

> **[2026-12-02] Direction change: EngAIn is now the engine under Ob-Scene, a game creation system.** The manuscript, Mettaext, semantics and Lexicon are no longer required before engine work continues. Read [`docs/architecture/OB_SCENE_DIRECTION_2026-12-02.md`](docs/architecture/OB_SCENE_DIRECTION_2026-12-02.md) first. Cross-repo sync tag: `obscene-sync-2026-12-02`.

> **[2026-12-14] Latest handoff: [`HANDOFF_2026-12-14.md`](HANDOFF_2026-12-14.md). Read it first.** It covers Lexicon, Gen2 as the active extractor, canon locks v1, D18 closed (unsigned `/scene/load` retired; signed `/scene/activate` for `engain-chapter-selector`), the restored Intent Shadow spec, the test baseline and the next steps.

This is the single entry point. Read it before changing anything, then the subsystem doc it points to.
It is an index: it doesn't replace the subsystem handoffs, contracts or findings, and it doesn't restate them.

**The rule:** read this file first. When you finish, update your subsystem's handoff. Update this file only when overall status changes.

**Reading order [2026-11-25]:**
1. This file, including §6, which lists contradictions.
2. [`docs/continuity/NEXT_OPERATION.md`](docs/continuity/NEXT_OPERATION.md): where development stopped and the candidate next steps.
3. [`docs/continuity/OPEN_BLOCKERS.md`](docs/continuity/OPEN_BLOCKERS.md): architect decisions D1–D9 and capability deficiencies.
4. [`docs/continuity/CURRENT_STATE.md`](docs/continuity/CURRENT_STATE.md): repos, services, pipeline stages and verified Mettaext findings.
5. [`docs/continuity/VERIFIED_CAPABILITIES.md`](docs/continuity/VERIFIED_CAPABILITIES.md): the test baseline and what is proven. **Run its baseline before changing code.**
6. `AGENTS.md`: safety and mutation rules.
7. Then only the subsystem doc you need.

`docs/continuity/` holds the current-state detail and this file points to it. Update both together.
**Handoff vs handshake:** a handoff says where work stopped and what comes next. A handshake says how systems connect and which connections work. For handshakes, see [`HANDSHAKES.md`](HANDSHAKES.md).
`AGENTS.md` still governs every safety, authority and mutation rule. Nothing here overrides it.

---

## 1. What EngAIn demonstrably does today

| Capability | Evidence | Source |
|---|---|---|
| Stack boots: 8080 sim runtime, 8765 EngAInOS/AP scene server, 8090 authority gate (8766 Trixel tile server not started) | LIVE 2026-10-16 | Baseline §2 |
| Stageroom scene → 8765 → Godot Boot → 8080 `/scene/load` | LIVE, scene 045, 2026-10-15 | Baseline §2 |
| Main scene chooser → 8080 load and snapshot sync | LIVE, scene 006, verified by the user 2026-10-16 | Baseline §2 |
| Pass 4 narrative segments delivered through Stageroom | TESTED in isolation (`34c215ea`) | Findings §6H.5 |
| Combat: `/combat/damage` → AP rules → kernel → committed into the runtime snapshot | LIVE over runtime HTTP, architect's run 2026-10-18 at `772bc7f4`: pelagor 100 → 90 | Findings §6I.5 |
| Kernel ↔ Godot boot handshake (file drop) | WIRED and proven | HANDSHAKES §4 |
| Mettaext Gen2 first lever: entities, locations, presence, aliases | RUNNING (`567392ba`, 2026-10-06; commit message reports 59 tests passing) | Gen2 design |
| Trixel 3.2D: first editable art bound onto the proven courtyard geometry | Frozen, tag `TRIXEL32D-FIRST-ART-ON-WORLD` (`84682b8`) | trixel3.2d freeze receipt |
| Trixel Lane A terrain-state proof | TESTED 2026-10-27: 20 passed, 100 subtests (uncommitted). **[2026-11-25]** `trixel/terrain_state/` is now committed in trixel3.2d (first appears in `dffe13a`). Whether the user formally accepted it is not recorded. | Recovery handoff §1 |
| **[2026-11-25]** Pipeline: chapter catalog/extract → Pass 1 spatial → Topologist → Cartographer → WorldField → bound Trixel request → signed activation → live Trixel route → godotnew | TESTED in isolation, plus end-to-end with real Godot and real Trixel **under an isolated test policy only**. Production policies are deny-all. Regression baseline: 822 passed / 4 known failures. | [`docs/continuity/VERIFIED_CAPABILITIES.md`](docs/continuity/VERIFIED_CAPABILITIES.md), `docs/integration_receipts/` OP_A…OP_I, H02, H03 |

**Not demonstrated:**
- No trusted caller identity (D18). **[2026-11-25]** Still open: legacy unsigned `POST 8080 /scene/load` still reads tier and mode from the request body (continuity D7). The signed `/scene/activate` exists behind `ENGAIN_SCENE_ACTIVATION_AUTH=1`.
- Inventory and dialogue kernels don't tick (D13/D15).
- ~~Trixel surface transport is unwired.~~ **[2026-11-25] Superseded:** `8765 /trixel32d/build|consume` exists behind `TRIXEL32D_LIVE_ROUTE=1` (`e06cb110`). It is proven only under an isolated test policy, and the production policy `TRIXEL32D_LIVE_CLIENT_POLICY_V1.json` has `clients: {}`.
- Paradox Machine, Engionality and MrLore have no runtime caller. **[2026-11-25]** Cartographer is now called in the pipeline proofs (OP_C, OP_I, H03). Outside tests, `git grep` finds its solvers only in `tools/gameproof/run_gameproof_005/007.py` and its own validator, and no production caller.
- **[2026-11-25]** Engionality `relationship_deltas` are shape-checked only and never reach runtime state, and `tier1/engainos/core/zw_core.py` has no caller. Details: Findings §5.
- No real terrain or elevation exists for real scenes (continuity D1/D2). Real chapter 003 is **REJECTED** by Cartographer (OP_I).
- `/world/sync` is broken.

## 2. Subsystems: status and where to read

| Subsystem | Status | Read |
|---|---|---|
| **EngAInOS / authority / runtime** | Last active (to 2026-10-18). Combat path fixed (D3, D13–D15). **D18 is CRITICAL and open.** | [`docs/architecture/ENGAIN_AUTHORITY_FINDINGS_2026-10-17.md`](docs/architecture/ENGAIN_AUTHORITY_FINDINGS_2026-10-17.md) §6J, §7 |
| **Architecture overall** | Baseline of lanes, live paths and governing direction | [`docs/architecture/ENGAIN_ARCHITECTURE_BASELINE_2026-10-16.md`](docs/architecture/ENGAIN_ARCHITECTURE_BASELINE_2026-10-16.md) (§8a is its own session handoff) |
| **Switchboard / authority delegation** | Spec v0.3, not implemented | `switchboard_authority_delegation/temporay implimentation spec and docs/` |
| **Mettaext (legacy)** | LIVE output; emits keyword-vote terrain labels, which cross a line Gen2 forbids | `tier3/mettaext/chapterroom/CHAPTERROOM_AUTHORITY_NOTE.md`, `tier3/mettaext/stageroom/STAGEROOM_HANDOFF_RULE.md` |
| **Mettaext Gen2** | Designed; first lever running; spatial/terrain/temporal/affect sections unimplemented; blocked on open decisions | [`mettaextgen2/METTAEXT_GEN2_DESIGN.md`](mettaextgen2/METTAEXT_GEN2_DESIGN.md) §11, `GEN2_OUTPUT_CONTRACT.md`, `DRAGON_HANDSHAKE_MAP.md` |
| **Topologist → Cartographer** (`tier2/topologist`, `tier2/cartographer`) | **Seam proofs: structural checks only, no consistency checking** (audited 2026-10-28, read-only).<br>• Contradictory, figurative and time-ordered relationships all pass Topologist's validator and gate as `accepted_spatial_truth`.<br>• Cartographer then records every relationship as "applied" without checking it.<br>• The consistency checking designed in Topologist's research doc (path-consistency, conflict resolution) was never built.<br>• **Don't take "accepted_spatial_truth", "topologically clean" or "applied" at face value.**<br>• No runtime caller; don't wire either into the runtime or Godot until consistency checking exists.<br>• **Unmerged historical work in A1** (`/mnt/data-drive/engain_dragon_mettatext_A1/engain/`, copied from main at `7120f16`, 2026-09-08). It is a disposable integration workspace, **not an approved replacement**.<br>  – CL-012/013: Cartographer multi-component layout v2; 16 tests passed in isolation 2026-10-28. Still no consistency checking.<br>  – CL-020: Pass 2 pronoun coreference feeding Topologist movement links as `group_members`; 22 tests passed in isolation. On the real White Mirror scene, MrLore **REJECTED** the result: the group's name was 23 concatenated words of noise (AL-020). It can leave orphan subject entities, and it makes tier2 Topologist import tier3 Mettaext.<br>  – Also unmerged: `scene_context_facade.py`, real-scene proofs 001–003, and a `pass1_spatial.py` rewrite. Log: `/mnt/data-drive/engain_dragon_mettatext_A1/COMPLETION_LOG.md`.<br>  – **Never merge A1 into main automatically.** Each piece needs review against current main and the user's approval.<br>• **[2026-11-25]** Topologist and Cartographer are now stages in the OP_B/OP_C/OP_I/H03 pipeline proofs (`f48e8d59`, `b42860c7`, `ca9c425c`). **Consistency checking still doesn't exist:** `tier2/topologist` non-test code contains no path-consistency, contradiction or conflict logic. That puts the pipeline in tension with the caution above; see §6 C1.<br>• **2026-10-28 investigation and open decisions** (what `accepted_spatial_truth` certifies, MrLore not a pipeline stage, the Gen2 spatial feed not built): [`../SESSION_HANDOFF_2026-10-28_TOPOLOGIST.md`](../SESSION_HANDOFF_2026-10-28_TOPOLOGIST.md) | `tier2/topologist/research/Prose Geometrical Topologist Research.txt` (lines 125–160), `docs/architecture/MILESTONE_007_CARTOGRAPHER_METRIC_LAYOUT_PROOF.md` §13 |
| **Trixel 3.2D** (separate repo `../trixel3.2d`) | Pixel-geometry Phases A–D committed; Lane A done and tested, uncommitted | `../trixel3.2d/docs/TERRAIN_STATE_LANE_A_CONTRACT_V1.md`, `../trixel3.2d/docs/TRIXEL32D_FIRST_ART_ON_WORLD_FREEZE_RECEIPT.md` |
| **Dragon** (`/mnt/data-drive/godot_engain_3d_avatar`, HEAD `8f9982f` 2026-09-23; 137 uncommitted entries) | Runs on the old bound session; `--fresh-session` fails safely at the first Hermes response. **Elemental combat presenter** (`scripts/ElementalCombatPresentation3D.gd`, passive: displays resolved turns only, and never touches health, chains or identity) passed its focused test 2026-10-27: `godot --headless --path . --script tests/test_elemental_combat_presentation.gd` → `OK passive_elemental_presentation` (health and identity unchanged, unresolved visible, stale avatar rejected and rebound). Reported by Dragon and not rerun here; the presenter is untracked. This is focused verification, not suite green. | Tail of `mettaextgen2/mettaextgen2.md`; recovery handoff §4 |
| **Godot clients** | Two separate experiences: `~/Downloads/godotnew/semantic` and the EngAInOS Boot Shell. Keep them separate.<br>**[2026-11-25]** Active client: **godotnew chapter selector** at `/mnt/data-drive/devvm-projects/engain-chapter-selector` (H01–H04b). `~/Downloads/godotnew/semantic` is now the **frozen, read-only donor** (no git; checksummed against `MANIFEST.sha256`). | Baseline §2; godotnew `docs/continuity/`; [`docs/continuity/CURRENT_STATE.md`](docs/continuity/CURRENT_STATE.md) |
| **Relation-model research [2026-11-22]** (external: Inform 7 + Zork I–III source at `/mnt/data-drive/inform7 zork/`) | Read-only research: the Zork and Inform world models, and an Inform 7 relation traced from declaration through compile, query, change and save. Compared with EngAIn's relation candidates (`zw_core`, Engionality `relationship_deltas`). No integration proposed. | [`docs/research/INFORM7_ZORK_RELATION_MODEL_RESEARCH_2026-11-22.md`](docs/research/INFORM7_ZORK_RELATION_MODEL_RESEARCH_2026-11-22.md); Findings §5 |
| **Development continuity [2026-11-25]** | Pipeline built through H04b, then **paused for the manuscript rewrite**. Verified Mettaext findings: Pass 5 truncates descriptions to 200 characters; 5 candidate entities vs 17 runtime entities; the environment extractor is not connected; the pass1_spatial trigger list is narrow. | [`docs/continuity/`](docs/continuity/) (all four files) |
| **Extraction research [2026-11-29]** (outside the repo, `/mnt/data-drive/EngAIn_Recovery/`) | **Paused; no code changes without an owner decision.** Extraction algebra stopped at checkpoint 10 (findings layer). Two read-only studies of it: finding reuse and unaccounted occurrences; chapter 109 original vs revised through Mettaext and the algebra. Both instruments were unchanged; no integration and nothing published to EngAInOS. Summary: [`docs/continuity/CURRENT_STATE.md`](docs/continuity/CURRENT_STATE.md) "Extraction research". | `EXTRACTION_ALGEBRA_EXPERIMENT/results/findings_layer/evaluation.md`; `EXTRACTION_REUSE_AND_GAPS_2026-11-29/`; `CH109_COMPARATIVE_EXTRACTION/REPORT.md` |
| **Combat / magic design** | **FROZEN 2026-10-26.** Reference: GitHub `SmokesBowls/battletest` `4071e3e` | `../building_the_world/lore library/magic/SESSION_HANDOFF_2026-10-20.md`; `tier2/godotsim/ENGAIN_COMBAT_MAGIC_SPEC_v0.1.md` (untracked) |

The detailed commit, status and test record for 2026-10-27 is [`../RECOVERY_HANDOFF_2026-10-27.md`](../RECOVERY_HANDOFF_2026-10-27.md), outside the repo.

## 3. Unfinished work and deliberate stop points

**[2026-11-25]** For the current stop point, see [`docs/continuity/NEXT_OPERATION.md`](docs/continuity/NEXT_OPERATION.md). All three repos are committed and pushed, and no work is in progress. The 2026-10-28 text below is kept as history: the "uncommitted" lists are superseded, but the deliberate stops still apply unless marked.

**Committed and pushed 2026-10-28** as `b0922485`: this handoff, the §6J findings, the presence-server logging change and its tests (11/11 passed, reported at push time), and the frozen combat/magic spec.
**Still uncommitted in EngAIn:** only `runtime/sessions/5b5fd1f5…bdba2e.journal`, a generated runtime journal excluded on purpose. Don't hand-edit it.

**Uncommitted in trixel3.2d:**
- Lane A: contract, plan, fixtures, `trixel/terrain_state/`, gate and 2 test files.
- A modified courtyard `.blend` and its `.blend1` backup.
- 5 PDFs in `proposals/`.

**Deliberate stops:**
- **D18 before any new client:** resolve it before exposing combat through any additional client (architect priority, 2026-10-18).
- **The §6J.7 repair is PROPOSED, NOT DECIDED:** a fixed server-side tier per HTTP entry point. It waits on the §6J.8 answers.
- **Lane A has no integration authority:** "Do not commit or push" until the user accepts it.
- **Dragon:** don't rotate the real session until the bootstrap-response parser is understood.
- **Magic and combat design:** frozen. The Dragon presenter predates the 2026-10-25 delivery-pattern decisions: it was written 2026-10-22 and treats `plasma` as a presentation form. Recheck it against "magic does not carry across attacks" when magic unfreezes.
- **Dragon (2026-10-27):** not being worked on.
  - The presenter's test fix replaced `Dictionary.pop()`, which doesn't exist in GDScript, with copy-then-`erase()`.
  - That run's verifier `hermes-verify-iH7mYP.sh` was removed.
  - **9 older `hermes-verify-*` files** are still in `/mnt/data-drive/EngAIn_Recovery/07_TMP/`.

## 4. Architectural decisions: don't casually reconnect

- **Authority:** the Python runtime and EngAInOS own state. Godot and UPBGE render or request changes (AGENTS.md §Client authority).
- **Three layers:** runtime / reusable engine integration / individual engine project. Never treat one project's choices as the universal contract (AGENTS.md).
- **Preserved isolations** are intentional; don't "fix" them (HANDSHAKES §11.6). AP rule engines are three distinct things (HANDSHAKES §9).
- **Trixel:** 3.2D is the only Trixel with a future (eviction decision 2026-07-16). The facade artwork bridge was removed on purpose (HANDSHAKES §7b).
- **Gen2:**
  - It inherits scene identity from Chapterroom and never creates it.
  - Cues are allowed; interpretations are forbidden.
  - EngAInOS governs twice: `ADMITTED_EVIDENCE`, then `ACCEPTED_DERIVED_TRUTH`.
  - MrLore is advisory in the Mettaext → EngAInOS flow.
- **Chapterroom:** scene boundaries stay drafts until accepted along the authority path. `authored_scene_boundaries_proven` is a source fact, not an acceptance.
- **Integrating a new system** needs an Integration Impact Statement (HANDSHAKES §11.8).

## 5. Next authorized action

**[2026-11-25]** No operation has started. The candidates and their required decisions (continuity D1–D9) are in [`docs/continuity/NEXT_OPERATION.md`](docs/continuity/NEXT_OPERATION.md). The 2026-10-28 list below is kept; D18 and the §6J.8 questions are still open.

**Safe without approval** (read-only or tests in isolation):
1. Review Lane A against its contract so the user can decide on acceptance.
2. Dragon: capture the raw first Hermes response, under the plan's constraints (audit first; don't rotate the session).

**Needs the user's or architect's decision first:**
- **D18:** the §6J.8 questions, before any code. Then the §6J.7 repair.
- Committing Trixel Lane A.
- The Gen2 open decisions (Gen2 design §11): identity split, sequencing, proposal envelope, reconciler, registry scope.
- Which scene source is authoritative (D16).
- Unfreezing magic and combat.

## 6. Contradictions and superseded statements (reconciled 2026-11-25)

Nothing has been silently rewritten. Each item is either resolved by pointing to the newer source, or left **OPEN** for the user or architect.

| # | Older statement (where) | Newer evidence | Status |
|---|---|---|---|
| C1 | "Don't wire [Topologist/Cartographer] into the runtime or Godot until consistency checking exists" (§2, 2026-10-28) | OP_B → OP_I and H03 feed their output to Trixel and Godot under test policy. No consistency logic exists in `tier2/topologist` at `e75923c1`. | **OPEN**: the architect must confirm whether this was an approved exception or whether the caution still blocks production wiring (continuity D3–D6). |
| C2 | "Trixel surface transport is unwired" (§1 here; HANDSHAKES §7a heading) | Live route `e06cb110` behind a flag; deny-all production policy | Superseded; annotated in place |
| C3 | Decision IDs: Findings §7 and this file use D3, D13–D16 and D18; `docs/continuity/OPEN_BLOCKERS.md` uses a **separate** D1–D9 series | Continuity D7 refers to Findings D18 | Two numbering series. Always name the source, e.g. "continuity D3" or "Findings D18". **OPEN** whether to unify. |
| C4 | Several docs call themselves the starting point: Baseline 2026-10-16 ("Read this first"), `docs/TRIXEL32D_VERTICAL_SLICE_TODO.md` ("START HERE… authoritative handoff", 2026-07-17/20) | This file is the single entry point | Those docs are kept unedited as history. Their "start here" applies only to their own subsystem on their own date. |
| C5 | HANDSHAKES §5 "orchestrated by hand" and §7a "TRANSPORT UNWIRED" (last updated 2026-07-16) | Continuity pipeline table | Annotated in HANDSHAKES; Part I has not been re-verified section by section. |
| C6 | Engionality "HALF" (HANDSHAKES §6) | Verified 2026-11-22: the master board calls `run()` without a packet, so the `relationship_deltas` gate is always SKIPPED in practice; tier1 forbids the key in EngAInOS packets | Consistent. Detail added to Findings §5. |
| C7 | Lane A "uncommitted / do not commit until accepted" (§3) | `trixel/terrain_state/` committed in trixel3.2d `dffe13a` | **OPEN**: no record that the user accepted it |
| C8 | `AGENTS.md` architecture: inventory and authority sections dated 2026-06/07 | Continuity records 2026-11 services and flags | AGENTS.md safety rules still govern. Its system inventory has not been re-verified (gap). |
| C9 | "Tier" has two opposite meanings: `README_TIER_VS_LANE.md` and `ENGAINOS_AUTHORITY_MAP.md` (Tier 0 system … Tier 3 human root, the highest) vs the `tier1/2/3` directories (tier1 = authority core) | Observed 2026-11-22 | **OPEN**: the user chose not to reconcile it yet. Always name which sense you mean. |

---
*Maintenance: keep this file short. Put detail in subsystem docs and link to it. Date each update in the header.*
