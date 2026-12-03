# ZW / ZON / AP / ZON4D / Temporal Audit — 2026-11-22

Status: **read-only historical audit.** No code was repaired, merged or moved. One exception: an isolated copy of `SimpleZON4DKernel` was executed with the owner's authorization ("run it").
Companion document: [`ZON4D_EVALUATOR_FREEZE_DRAFT_2026-11-22.md`](ZON4D_EVALUATOR_FREEZE_DRAFT_2026-11-22.md). It lists the 13 decisions the spec needs and the test cases to write before any code.

Each finding is classified as one of:
- **[source]**: verified by reading source.
- **[tests]**: supported by historical tests or run logs.
- **[run]**: executed during this audit.
- **[owner]**: owner recollection.
- **[unconfirmed]**: not yet established.

Rules this audit followed:
- A mismatch is evidence, not a verdict. Incompatibility needs further proof (see §9).
- One implementation's failure is not a failure of ZW as a whole.
- A missing file is not proof that it was lost.

---

## 1. Summary

| System | Designed | Built | Evidence it worked |
|---|---|---|---|
| **ZW** (ZiegelWagga) | Yes, in several dialects | Parsers, GUI, validator, compiler | GUI roundtrip tests; the ZW→world_rules compile output survives |
| **ZON / ZONJ** | ZON v0.1 (Aug 2025), then compiled-state ZON (Dec 2025) | Mettaext pass4 produces 214 `.zonj.json` files | Live in production; godotzonproof consumed ZONJ in Godot 4.6.1 |
| **AP** (Anti-Python) | 3 successive meanings | `ap_zw_engine.py`, `ap_rule_loader.py` | Partial; see §4 |
| **ZON4D** (temporal) | Spec frozen Dec 1 2025, plus a conflicting later "v1.0 spine" | **Never built.** There is no `sample(track, t)` | The farmer fixture expects a result that nothing produces |
| **Lorenuity** (calendar) | Yes | Config and mention finder (Nov 2026), outside EngAIn | 17/17 independent probes, but on a reconstructed file |
| **Lexicon** (IDs) | v3 blueprint | lex1/lex2/lex3 (Nov 2026), outside EngAIn | Full run over 139 chapters and ~1.05M tokens |

**Main conclusion:** ZW is the architecture and ZON is ZW evolved. Turning a track and a time into a value has never been implemented. The time evidence the manuscript already contains (§8) is currently read by nothing.

---

## 2. ZW — dialects and tools

ZW stands for **ZiegelWagga**. **[owner]** It complements JSON rather than replacing it. A system that doesn't understand a piece of information must preserve it so a more capable system can continue. **[owner]**

Dialects found on disk **[source]**:
- Brace ZW-S `{tag {k v}}`
- Indent packets (`ZW-INFERRED-DATA:`)
- Companion `ZW[type]` / `@meta`, in compatible_companion `cc/zw_block.py` with SHA3-256
- Obsidian `ZW_TYPE:` blocks with indented `k: v`
- Godot `ZWBLOCK … type: ap_rule … end`
- Brace `{ap_rule {…}}`
- `type: script` DSL

Tools:
- **GUI:** `/mnt/data-drive/zw/gui/older_zw_gui_enhanced.py` is the working version. **[owner]**
  - The ZONB pack/unpack roundtrip passes 2 tests. **[tests]**
  - Known limits: unknown keys collapse to `field_128`, float32 narrowing, int32 overflow. The validator's type checks are never reached because the GUI never passes `zw_type`. **[source]**
  - `EngAIn/out of root/gui` is identical to it. **[source]**
- **Transformer:** `zw-transformer-main` (React; indent dialect only). The 2026-10-30 audit recorded 5 of 13 checks passing and 8 failing. **[tests]**
- **ZW→AP compiler:** `tier3/mettaext/zw_world_rules_compiler.py`. Its inputs (`obsidian/*.zw`) were **not lost**:
  - 6 files existed in EngAIn git, including `zw_character_laws_102.zw` (e558fa89, 2026-05-19).
  - All 6 were deleted incidentally in 8e3af2a1 (2026-06-17).
  - 5 are byte-identical to `storage1/pop/Documents/Downloads/EngAIn_BACKUP_20260224_193632/obsidian/`.
  - Compiled output survives in `tier1/engainos/assets/{ap_rules,event_seeds,world_rules}.json`: 13 entities carry `zw_tags`/`zw_laws`. **No code reads them.** **[source]**
  - The compiler drops unknown fields, so ZW_EVENT_SEED visibility and placement are lost. **[source]**
- `tier1/engainos/core/zw_core.py` is a ZwRegistry. `out of root/core/zw_core.py` is a shim for a lost original. **[source]**

## 3. ZON

- **ZON v0.1** (markor `zw/zon.txt`, Aug 2025) is a ZW profile plus a ZON-J JSON view.
  - §7 requires unknown lines to round-trip into `_unknown`. **That rule was specified and never built.** **[source]**
  - It defines a memory API: `POST /mem/store` (text/zon) and `GET /mem/find?scope&where&when&q`. Here "4D" means indexing by `@when`/`@where`, not temporal tracks.
- **The meaning changed in Dec 2025.** ZON/ZONJ/ZONB became compiled, validated state (ZW-S → ZONJ → ZONB). **[source]**
- **ZON memory server.** `/mnt/data-drive/zw/mythtech_universe-main/games/godotgame/server/zon_mvp.py` exists, but it is JSON-only `/v1/ingest` and `/v1/query` on SQLite. Its log shows one start that failed to bind :8056. **[source]**
  - Three clients disagree on the API: ZONClient.gd (:8056 `/v1/*`), EngAInZONDemo.gd (:8055 `POST /query`), and an owner-pasted "ZON-Godot Integration Master Pattern" (`/mem/*`, not on disk).
  - **No server on disk implements `/mem/*` or `POST /query`.** **[source]**
- **Mettaext is the live ZON producer.** `tier3/mettaext/passroom/pass4_zon_bridge.py` writes `.zon` and `.zonj.json`. **[source]**
  - The 214 passroom `.zonj.json` files share one key set: `@id/@when/@where/@scope/@entities`, `=segments` (`{line,type,text}`), `=inferred`, `=metadata`, terrain fields, and in most files `@chapter_id`, `=entities_observed`, `@entities_manifested`.
  - Terrain keys are stored **with and without `@`**: `@region`, `region` and `metadata.region` are one value under three names.
  - `.zon` and `.zonj` disagree on sections (`=narrative` vs `=metadata`/`=entities_observed`), and the `.zon` `@id` is doubled (`scene.scene.`).
- **ZONJ consumers in EngAIn:** `bridgeroom/zon_to_game.py`, `zon_to_entities.py`, `zon_bridge.py`, `stageroom_scene_resolver.py`, and `adapters/zonj_to_gamestate.py` (843 lines of gates). **[source]**

### godotzonproof

At `/mnt/data-drive/zw/mythtech_universe-main/games/godotzonproof/` (Sep 2025).
- Its stated purpose (README) is to show ZON (for people) and ZONJ (for engines) as two views of the same data, with Godot as the consumer. **[source]**
- **The owner ran it in Godot 4.6.1** and got `correctness=0 appreciation=1` and `episodes=3 correctness_sum=0 appreciation_sum=3`. These match the fixtures and the stored `aggregate`. **[run, owner]**
  - Both server calls returned HTTP 0, so the file fallback ran.
  - What this proves is narrow: a `JSON.parse_string` read of two hand-shaped files. `_zon`/caps are ignored and the `.zon` text is never read.
- **Not merged into EngAIn.** No file or commit message references it. **[source]** It is one of three working Godot proofs of concept. godotsim (→ `tier2/godotsim`) and godotengain (→ `tier1/engainos`) are already merged; godotzonproof is not. **[owner]**
- **Merge seam against Mettaext:**
  - The envelope translates: `id`↔`@id` and `scope`↔`@scope` differ only by the `@`.
  - Mettaext's extra fields should be preserved for later consumers.
  - The demo's payload (feedback ratings) has no counterpart in a scene. That is different content, not different names.

## 4. AP (Anti-Python)

AP has meant three things **[source]**:
1. **ZW-native rules** (requires/effects/conflicts/priority), from markor `zw/antipython.txt`.
2. **v1 conflict engine** (Nov 2025): read/write sets, hazard blocking, a review queue, hypothetical simulation.
3. **Authority / Arbitration / Policy** (Jan 2026): "Nothing becomes real until AP says yes." §20 defines AP hooks on ZON4D (curve_cross_up, interval and so on).

Code: `tier1/engainos/aproom/ap_zw_engine.py` (883 lines) is byte-identical to the catfish dump copy. **[source]**
- It loads rules from scene JSON, not ZW.
- `read_set` is computed but unused.
- Derivation is substring-based.
- There is no hypothetical endpoint.
- `RE_FLAG` rejects the spec's `== true`.
- Unknown effects are silently ignored.

`ap_rule_loader.py` (`#ZON ap/0.1`) feeds only authority_gate. There is a v0 GDScript AP in `storage1/pop/godotruntimeproto/ZWRuntimegd.gd`. `ZWAPEngine.gd` exists nowhere.

## 5. ZON4D

### 5.1 Lineage **[source]**

`storage1/pop/Documents/documentationai-Docs/zonengine4d/zon4d/` (Dec 3–11 2025) → EngAIn_BACKUP_20260224 ENGINALITY/ and godotsim/ → EngAIn-main/archive/zonengine4d → today's `tier2/engionality` and `tier2/godotsim`. Most files are identical apart from import paths.
- `runtime_loop.py` defines `APEngine` / `ZON4DKernel` protocols, and `Delta` carries `temporal_index` / `temporal_scope`. **Nothing reads those fields.**
- **No copy, in any period, contains curve sampling or interpolation.**

### 5.2 `SimpleZON4DKernel` (`tier2/engionality/controlroom/zon4d_kernel.py`)

It is a state store with undo (set/delete/merge and inverses), not a temporal evaluator. It was first committed in 0c2e5c40 (2026-06-06) and moved in 9073e10f (2026-06-24). **[source]**

Executed on an isolated copy **[run]**:
- Run as a script: TypeError, because `Delta=None` was never replaced. Run via `-m`: 5/5 smoke tests pass.
- **Nested undo is broken.** `hp=100` followed by `set hp.max` leaves `hp={}` after undo, and parent dicts are left behind.
- Fuzz: **1846/5000 nested cases fail**; 0/17390 flat-path cases fail.
- Malformed payloads are silent no-ops; unknown verbs raise a breach.

### 5.3 Which spec governs — open

- **v0.1, Dec 1 2025, "Design-Frozen, Impl-Open"**: `zonengine4d/zon4d/ZON4D/ZON4D_SPEC_v0.1.txt`, 948 lines, md5 d69064b9. It is identical to "Appendix B" and to markor "zon4d freeze.txt".
  - Any numeric time units; at least 1 keyframe; step/linear/cubic/event interpolation; clamp/loop/pingpong; error codes; a pure evaluator.
- **The "v1.0 spine"**: markor `zon4dspec.txt` (conversation log), "Clean Slate" Sections 0–10 from line 169, then Sections 11–22.
  - Normalized time [0,1] only; at least 2 keys; linear default; hermite/nearest; `extrap` with `zero`.
  - A reviewing AI called it "a refinement, not a rewrite… canonical runtime-facing truth… Confirmed & Sealed". It also wrongly claimed that v0.1 defaults to normalized time. **[source]**
  - A proposal to consolidate it into one spec (line 1078) was never followed. No v1.0 document exists, and both versions were filed side by side.
- Code (`Delta.temporal_scope` such as (0,10)) and the farmer fixture both use v0.1-style units. **[source]**
- **Owner decision required: v0.1 or the v1.0 spine.** **[unconfirmed]**

### 5.4 Acceptance target

`/mnt/data-drive/zw/zw_pass3/baseline/fixture.json` holds the farmer `animations.working`: position goes from `[6,0,8]` to `[7,0,8]` linearly over t∈[0,1], and the sample at t=0.5 must equal `[6.5,0,8]`. No code has ever produced it.

### 5.5 Complete ZON4D spec inventory (read 2026-11-23) **[source]**

Primary folder: `storage1/pop/Documents/documentationai-Docs/zonengine4d/zon4d/`, holding ZON4D/ (34 files), TEMPORAL/ (6) and META/ (10), dated Dec 3–5 2025. The conversation log is markor `zon4dspec.txt`. Every file is a saved AI chat output, so most begin with conversational text such as "Perfect." or "Buckle up."

**Development status, from the authors' own map** (META "APPENDIX D — Author Notes_Development map"):
- It plans 40 sections and reports "~55%" done.
- Marked done: §11–19, §21, §22.
- Marked **TODO: §20 ZON4D Schema (ZW-H extensions), §23 Runtime Evaluation Model, and §25–40** (packing, AP binding, editor, validator, determinism tests).
- **The Runtime Evaluation Model was never written under any number.** The closest material is §21 (the math) and §23 Temporal Query Protocol (the I/O contract).

**Sections that exist, by actual content:**

| Group | Sections | Time domain used |
|---|---|---|
| Base specs | v0.1 (App. B), App. A data model, App. C (§11) examples | v0.1 any units; App. C normalized |
| Content tracks (log) | §12 emotion, §13 dialogue intensity, §14 motion, §15 physics derivatives, §16 AP+motion, §17 blend trees, §18 morph/visemes, §19 audio envelopes, §20 AP hooks, §22 scene graph/scene-track engine (22.15–22.20) | Per-track normalized [0,1]; §20 windows in seconds |
| **Time axis** | **§21 Temporal Foundations** (log only): normalized per track, `mapped_t = clamp(scene_t/duration)`; linear default; step/smooth/cubic/bezier; extrap clamp/loop/pingpong/zero/hold/continue; duplicate keys collapse to the last; one key gives a constant; float32 determinism; curve hashing; layer merge `Σ weight·eval` | Normalized and mapped |
| Query and arbitration | §23 Temporal Query Protocol (envelope `{status,code,value,meta}`, codes OUT_OF_RANGE/NO_DATA/DISCONTINUITY/…, queries sample/derivative/range/event_times/next_key/state_at); §24 consistency and arbitration (**three clocks: engine, story, query; every query must declare its domain**); §25 AP–ZON4D query contract (META); §26 cross-domain conflict; §30 predictive sandbox | Declared domain |
| Temporal law | §27 error surfaces, §28 multi-track topology, §29 merge and retcon, §45 entropy/drift, §46 **anchors (Soft/Hard/Immutable: order constraints without clock values)**, §47 invalidation and cache purge | — |
| State and storage | §31 syncpoints and hash anchors, §32 HASH32, §33 diff/drift metrics, §34 snapshot merge **and** §34 TSCL (two different §34s), §36 stitching, §37 timeline reconstruction, §38 temporal cache, §39 deltas and patches, §40 concurrency and locking, §41, §42 GC and archival, §45 temporal-context binding (a second §45), §48 ZONB v2 delta packing, §49 lockstep ABI (**four clocks**; a fixed 9-step tick order) | Ticks |

**Record-keeping hazards:**
- Section numbers collide. There are two §34s, two §45s, and §20/§21/§23 mean different things in the map and in the text.
- File names don't match their contents: `35.txt` holds §34, `43.txt` holds §42, and `ZON4D_Temporal_Law_v1.0.zwdoc.txt` is actually the **ZW-S v1.0** spec.
- `34 – Temporal Snapshot…` is identical to `SECTION_34_TEMPORAL_…`, and both `39` files are near-duplicates.
- ZW-H §2 Fields, which `allow_temporal` depends on, exists nowhere.

**What this means for the evaluator:**
- The later body of work agrees on **normalized per-track keys with an explicit mapping from a declared time domain**. That reconciles v0.1's units (through `start`/`duration`) with the v1.0 spine. Freeze draft Revision 2 updates decision C1 accordingly and adds C14–C20 (float32, step-boundary DISCONTINUITY, error envelope, duplicate keys, clock count, extra interp/extrap modes, single key).
- **§24's `t_story` clock ("cosmic years, human years, chapter-relative") is Lorenuity's domain**, and **§46 anchors are where order-without-clock chronology belongs** (for example the manuscript's `time:`/`continuity:` lines). The spec already has a place for both.

## 6. Mettaext temporal content **[source]**

- `@when` is a label, not a time. 210/214 files say `Unknown.scene_<id>` and 4 smoke files say `FirstAge.scene_…`. **0 contain a `start~end` range.** Pass4 supports that form, but no input supplies start or end times.
- `pass5_game_bridge.py` copies `@when` verbatim. An event's `timestamp` is just the segment index (order, not time).
  - It reads `seg['speaker']`, but segments only have `line/type/text`, so **every dialogue actor becomes `"unknown"`**.
  - `output/passroom/pass5/` is empty.
- `pass2_enhanced.py` mentions "Temporal progression" only in its docstring.

## 7. Lorenuity (calendar)

Location: `~/Desktop/burdens_of_a_forgotten_past/lorenuity/` (Nov 11 2026), outside EngAIn. It is "in charge of the calendar". **[owner]**
- `temporal/config.py`: weeks, months (uniform or variable), eras, cycles, year counting and unit words, with strict validation and safe save/load. **[source]**
- `temporal/parser.py`: finds candidate mentions, always `resolved=False`. By design it does **no resolution to absolute chronology and no cycle arithmetic**. It matches raw text and emits character offsets. **[source]**
- Review pack: 17/17 probes passed, but on a *reconstructed* config.py in a ChatGPT sandbox. The real Book 10 ch056–059 gate is pending. **[tests]**
- There are two competing implementations (deepseek, qwen).

## 8. Lexicon (IDs)

- Design: `EngAIn/lexicon id machine/lexicon id machine v3.md` (v0.3). Layers go `w#`/`p#` → `occ#` → `m#` → entity. "Lexicon speaks in IDs, not words." **[owner]**
  - **`occ#` is an allocation number, never a position.** Ordering must use `sequence_position`. **[source]**
- **Code exists** (Nov 9–10 2026), at `/mnt/data-drive/note/lexxxxx/{scratchpad,here}/` as `.py.txt` copies. A copy is also in `/mnt/data-drive/.Trash-1000/files/Lexicon_Experimental_Baseline_2026-11-10`. The code says it is "not wired into EngAIn". **[source]**
  - lex1 assigns vocabulary IDs, lex2 numbers occurrences per chapter (`occ,id,n,chapter,line,start,end,text`), and lex3 classifies them.
- Full run: 139 chapters, 1,049,788 tokens. metta_lex exited 1 on 9 chapters. **[tests]**
- **Temporal finding.** Lex1 deliberately skips authored scene-meta lines and keeps them, with positions, in `unindexed.json`: **556 lines in 24 chapters**. **[tests, source]** Example (ch003):
  ```
  day 2
  time: day 2, first light
  continuity: Follows the first night on the beach in scene 003.1
  ```
  This is authored chronology (day, part of day, scene order), and **nothing reads it**: not Lexicon, Mettaext or Lorenuity.

## 9. Architecture direction from this audit (proposals, not decisions)

1. **Time precision must never exceed the evidence supporting it.** Record a month if only the month is established, and record order without inventing clock times. Hours, minutes and seconds are not required.
2. **Split the responsibilities:**
   - Lexicon (IDs and `sequence_position`)
   - Lorenuity (claims on occurrence ranges, then a resolver that produces intervals, order and precision)
   - ZON `@when` (resolved chronology, with occurrence IDs as evidence)
   - ZON4D (numeric tracks, only where a value changes, in the unit the evidence supports)
   ZON4D stays numeric. The calendar hierarchy lives in Lorenuity.
3. **For the 24 chapters that have scene-meta, fill `@when` from the authored `time:`/`continuity:` lines.** Lorenuity inference is only needed for the rest.
4. **Lorenuity's parser should take Lexicon occurrence spans as input instead of raw text.** Its unresolved-candidate design already matches Lexicon's "claims on occurrence ranges".
5. **Compare actual data contracts before declaring incompatibility.** Classify each field as shared, a rename, extra (preserve it), or genuinely missing content.
6. **ZON4D decision C1, revised after the full read (§5.5):** use normalized per-track keys and map from a declared domain (engine, story or explicit), so a calendar axis stays in Lorenuity's story domain. The decision is still the owner's.

## 10. Open items

- Owner: which ZON4D spec governs (v0.1 or the v1.0 spine)? Then decisions C1–C13 in the freeze draft.
- Build location for the ZON4D evaluator; the existing `*_mr.py` kernel + adapter pattern is a candidate.
- Fix `SimpleZON4DKernel` nested undo before sampled values are written through it.
- Pass5 speaker field mismatch.
- godotzonproof merge (envelope rename, `_zon.caps`, scene-content consumer, transport endpoint).
- Not yet investigated:
  - the 9 metta_lex failures
  - whether the 24 chapters' scene-meta headers are consistent
  - the Akashic and ZW_Narrative_Game_Engine reports
  - how godotsim and engainos were merged (the template for godotzonproof)

---

## 11. Insights, techniques and experimental suggestions

These are the auditor's proposals, not decisions or findings. Each one is small, reversible, and testable without touching production paths.

### 11.1 Techniques this audit found useful (reuse them)

1. **Contradiction ledger before code.** Specs written across many AI chat sessions drift. Build a topic × source matrix (C1–C20 in the freeze draft) *before* implementing. Every cell that disagrees is an owner decision; every cell that agrees is a test.
2. **Harvest the spec's own examples as test oracles.** Appendix C, §12–§14 and §21 contain worked examples with stated values (door angle, emotion curves, motion keys). Extract them into one fixture table. An example the sources disagree on becomes a decision item, not a bug.
3. **Mismatch triage instead of match/no-match.** Classify every field difference between two contracts as one of:
   - *shared*
   - *rename* (`id`↔`@id`)
   - *extra*, which should be preserved
   - *missing content*, i.e. a different question entirely (godotzonproof feedback vs scenes)
   - *semantic conflict* (same name, different units)
   Only the last two can block communication.
4. **Absence is not loss.** Check git history and backups before calling something missing. The obsidian `.zw` inputs and the Lexicon code were both "missing" until history or a wider search was checked.
5. **Bounded `tree` on the parent of every hit.** It reveals siblings that searching for keywords misses (the obsidian folder, the Lexicon trash copy, `META/APPENDIX D`).
6. **Pin evidence by hash, don't rename originals.** For the colliding section numbers, write an index file (content → canonical number → path → md5) next to the docs. The historical files stay untouched.

### 11.2 Insights

- **ZON4D's missing piece is small. Everything around it is large.** About 40 sections describe storage, retcon, lockstep and AP around an evaluator that was never written. Milestone 1 (`sample` with step and linear interpolation plus clamp/loop/pingpong playback) is about 60–100 lines. Once it exists, the farmer fixture, §23 queries and the AP §20 hooks have something real to call.
- **Time comes in kinds, not just in units.** The record has a *story* domain (Lorenuity, §24 `t_story`), *ordering constraints* (§46 anchors) and *track time* (§21 normalized keys). Most of the earlier confusion came from forcing all three into one number.
- **The manuscript already contains hard anchors.** The 556 scene-meta lines (`day 2`, `time: day 2, first light`, `continuity: Follows…`) are authored chronology. They are higher-trust than anything inference would produce, so they should be treated as Hard anchors, with the source line and offset as evidence.
- **Lexicon's skip rule creates an evidence gap.** Scene-meta lines get no occurrence IDs because they are deliberately unindexed. If chronology must trace back to Lexicon IDs, Lexicon needs a *header occurrence* class, or a sibling ID namespace, for those lines. Otherwise their evidence can only be line and offset.
- **Precision should be a stored field, not an assumption.** For example: `{value, precision: era|year|month|week|day|phase|ordinal|exact, evidence:[…]}`. A consumer can then refuse to animate "phase"-precision data as if it were exact.

### 11.3 Experiments (read-only or scratch-only first)

| # | Experiment | Why | Cost |
|---|---|---|---|
| E1 | **Golden-tests-first evaluator**: write the freeze-draft tests A–J, then a pure `temporal_mr.py` in the existing `*_mr.py` kernel pattern (scratch location first) | It turns ~1,000 pages of spec into one verified behaviour; the farmer `[6.5,0,8]` is the acceptance gate | Small |
| E2 | **Scene-meta anchor pilot**: parse ch003's 48 unindexed lines into `{scene, day, phase, follows}` and check that day numbers never decrease and that the `continuity:` chain has no cycles; then repeat on all 24 chapters | It gives the first real story-time data, and any inconsistencies are worth knowing before Lorenuity resolves anything | Small, read-only |
| E3 | **Ordinal scene tracks from Mettaext**: for one scene, set `t = segment_index/(n−1)` and build a step track for each entity's presence or dialogue activity | It feeds ZON4D real manuscript input without inventing clock times (precision = `ordinal`) | Small |
| E4 | **Python↔Godot parity harness**: export the E1 golden cases as `.zonj.json` and evaluate them in GDScript, using godotzonproof's offline-fixture pattern | It settles C14 (float32 vs float64) with measurements instead of debate, and it is a natural first step toward merging godotzonproof | Medium |
| E5 | **Kernel undo fix spike**: change the `SimpleZON4DKernel` inverse to record the prior value of the deepest *existing* ancestor, not just the leaf; re-run the 5,000-case fuzz from this audit | Nested undo currently fails 37% of cases (1846/5000), and it must be fixed before sampled values are written through the kernel | Small, scratch copy |
| E6 | **Lorenuity on Lexicon input**: run Lorenuity's mention finder on `occurrences.tsv` text and emit claims keyed by `(chapter, occ id, n)` instead of character offsets | It tests the "Lexicon speaks in IDs" seam without changing either codebase | Small |
| E7 | **Pass5 speaker check**: see whether speaker is present in pass3/pass4 output and lost at pass5, or absent upstream | Every dialogue actor is `"unknown"` today; this finds where the speaker is lost | Tiny, read-only |

Suggested order: **E7 and E2** (read-only, quick facts), then **E1** (the evaluator), then **E5**, then **E3**, **E4** and **E6** as integration steps.
