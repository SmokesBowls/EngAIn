# Inform 7 and Zork I–III: world model and relation research (2026-11-22)

**Research record, not a contract or design.** It records what was learned by reading external source code, so nobody has to read it again. It proposes no EngAIn integration. Indexed from `ENGAIN_MASTER_HANDOFF.md` §2.

- **Source tree (outside the repo, not under git):** `/mnt/data-drive/inform7 zork/`, containing `inform-master/` (plus `.zip`), `zork1-master/`, `zork2-master/`, `zork3-master/` (each plus `.zip`).
  - The same folder also holds three PDFs that this research did **not** read: `Godot Inform7 Novel Architecture.pdf`, `EngAIn Godot Build Map Proposal.pdf`, `Decoupled Godot Engine Build Map.pdf`.
- **Method:** read-only. Nothing was compiled, installed or run. Every runtime claim comes from reading the code.
- **Labels:** **[C]** confirmed in source · **[I]** inferred · **[U]** unresolved. Paths are relative to the folder of the project they belong to.

---

## 1. Zork I / II / III (Infocom ZIL source)

- **Language and build [C]:**
  - ZIL, a dialect of MDL (a Lisp). No build script is included, and all three READMEs say Infocom's compiler is lost.
  - Only the Zork I README says that ZILF "has been shown to successfully compile these .ZIL files with minor issues".
- **Story files [C]:** each repo ships a version-3 story file twice, as `zorkN.zip` and `COMPILED/zorkN.z3`, with identical md5 hashes.
  - Zork I: Release 119 / 880429
  - Zork II: Release 63 / 860811
  - Zork III: Release 25 / 860811
  - **[U]** Whether they match the source; the READMEs warn of "years of difference".
- **Entry [C]:** `zorkN.zil` sets `ZORK-NUMBER` and pulls in the other files with `INSERT-FILE`. Runtime starts at `gmain.zil` `MAIN-LOOP` → `MAIN-LOOP-1`.
- **Shared engine [C]:** seven `g*.zil` files, compared by md5:
  - `gclock` and `gmain` are identical across all three games.
  - `gglobals`, `gmacros`, `gparser`, `gsyntax` and `gverbs` are identical in II and III. Zork I has its own versions, 3–54 changed lines per file.
  - Differences between games are compile-time branches on `ZORK-NUMBER`; `gverbs.zil` has 63 of them.
- **Where each concern lives [C]:**

| Concern | File : symbols |
|---|---|
| Objects and rooms | `N dungeon.zil`: `<ROOM>`/`<OBJECT>` with `IN`, `SYNONYM`, `ADJECTIVE`, `FLAGS`, `ACTION`, conditional exits. Counts: 110/120 (I), 86/147 (II), 35/58 (III). |
| Parser | `gparser.zil`: `PARSER`, `CLAUSE`, `SYNTAX-CHECK`, `GWIM`, `ORPHAN`, `SNARF-OBJECTS`, `GET-OBJECT`. It produces `PRSA`/`PRSO`/`PRSI`/`WINNER`. |
| Grammar | `gsyntax.zil`: 267 `<SYNTAX …>` lines mapping to `V-*` routines |
| Action dispatch | `gmain.zil` `PERFORM` (l.235): WINNER action → room `M-BEG` → `PRE-*` → PRSI `ACTION` → container `CONTFCN` → PRSO `ACTION` → default `V-*` → room `M-END`. Return codes `M-HANDLED`/`M-NOT-HANDLED`/`M-FATAL`. |
| Verbs and state changes | `gverbs.zil` (189 routines: `V-TAKE`, `ITAKE`, `GOTO`, `V-SAVE`…) |
| Timers | `gclock.zil`: `QUEUE`, `INT`, `CLOCKER` |

- **Relations [C]:** Zork has no general relation system. Relationships are expressed as:
  - containment (the Z-machine object tree);
  - exits (direction properties);
  - `GLOBAL` and `LOCAL-GLOBALS` scoping;
  - flag bits.
- **Zork III leftovers [C/I]:** an older file set (`actions`, `parser`, `main`, `syntax`…) that `zork3.zil` doesn't include. It is probably an earlier version of the game. `syntax.zil`'s header says "SYNTAX2 … Wizard of Frobozz".
- **License [C]:** MIT, "Copyright (c) 2025 Microsoft". The file headers still say "(c) 1983 Infocom … All Rights Reserved". **[U]** Whether the license covers the trademark and the binaries.

## 2. Inform 7 compiler and runtime kits

- **Version [C]:** 10.2.0-beta+6Y13 'Krypton', 24 June 2026. The README says `main` is an unstable branch.
- **Languages [C]:**
  - The compiler is literate C: 830 `.w` web files for inweb.
  - The kits are Inform 6 code (210 `.i6t` files).
  - Inform 6 itself is C.
  - Standard Rules are Inform 7 source.
- **Build [C]:** it **can't be built from this checkout**. The separate `inweb` and `intest` repos are missing, and `inform6/Tangled/` is empty.
- **Entry points [C]:**
  - `inform7/Chapter 1/Main.w` (`Main::deputy`)
  - `inform6/Inform6/inform.c:1926`
- **Compile-time world model [C]:**
  - `inform7/knowledge-module/` (The Model World, Inferences, Relation Inferences, Inference Subjects)
  - `inform7/if-module/Chapter 3/` (Spatial Model and Relations, The Map, Regions, Scenes)
  - Actions and grammar: `if-module/Chapter 4`, `Chapter 5`
- **Runtime world model [C]:** under `inform7/Internal/Extensions/Graham Nelson/Standard Rules.i7xd/`.
  - WorldModelKit: `OrderOfPlay.i6t`, `Actions.i6t` (`BeginAction`, `ACTION_PROCESSING_INTERNAL_R`), `WorldModel.i6t` (`HolderOf`, `IndirectlyContains`…), `Light.i6t`, `State.i6t`
  - CommandParserKit: `Parser.i6t`, 4,365 lines
- **Action order [C]** (`Variables and Rulebooks.w:820–832`): before → visibility → touchability → accessibility → carrying → instead → check → carry out → after → report.
- **License [C]:**
  - Artistic 2.0. Story files Inform produces are "not derivative works".
  - Inform 6: Artistic 2.0 or the original Inform licence.
  - glulxe and cheapglk test helpers: MIT.

### Zork and Inform compared [I, from structure]
Both parse a command into an action plus up to two objects, run handlers in a fixed order that any handler can stop, update state, then run end-of-turn timers. The main difference is relations:
- **Zork:** ad hoc, through containment, exits, scoping and flags.
- **Inform:** first-class typed relations, inferred at compile time.

## 3. Trace: one Inform 7 relation, from sentence to save file

Example: `Trusting relates various people to various people. The verb to trust means the trusting relation. Mira trusts Doran.` (The same syntax appears in `resources/Documentation/Writing with Inform.md:9705`, the Troilus/Cressida example.)

| Stage | Where (in `inform-master/`) | What happens | Tag |
|---|---|---|---|
| Declaration | `inform7/assertions-module/Chapter 3/New Relation Requests.w`: `RelationRequests::new_relation_SMF` 24–58, `RelationRequests::new` 341–380 | "various" on both sides means not unique → form **`Relation_VtoV`**. `person` is a kind of object, so storage is **static, sized at compile time** (481–488). | C |
| Compiler objects | `assertions-module/Chapter 8/Explicit Relations.w:15–31` | One `binary_predicate` per direction (linked by `reversal`) plus `explicit_bp_data` (`form_of_relation`, `v2v_bitmap_iname`, `store_dynamically`) | C |
| Verb | `New Verb Requests.w:70` → `Verbs::add_form` (197) | "trust" now means the relation | C |
| Operation templates | `New Relation Requests.w:595–602` | TEST → `Relation_TestVtoV`, NOW true → `Relation_NowVtoV`, NOW false → `Relation_NowNVtoV`, each wrapped by a type-guard function (`relation_guard`, 395–437) | C |
| Fact "Mira trusts Doran" | `knowledge-module/Chapter 1/Assert Propositions.w:325–338` → `Explicit Relations.w:159–181` → `knowledge-module/Chapter 5/Relation Inferences.w:28–51` | Both terms are set to kind `person`, then a `relation_inf` inference is attached to the relation's subject | C |
| Runtime storage | `inform7/runtime-module/Chapter 5/Relations.w` `compile_vtov_storage` 1137–1158, header 1183–1210, bits 1114–1130 and 1267–1295 | Array `V2V_Bitmap_X`: an 8-word header (IK_count properties, L and R sizes, print routines, cache-broken flag, route cache) followed by L×R bits, 16 per word. The (Mira, Doran) bit is **pre-set at compile time**. | C |
| Query `if Mira trusts Doran` | `imperative-module/Chapter 4/Compile Atoms.w:91–103`; guard `Relations.w:1612–1655`; `BasicInformKit/Sections/Relations.i6t:293–310` | `bit = i1*R + i2` gives the word and the mask. An object outside the domain triggers `Relation_DomainProblem`. No rulebooks or events are involved. | C |
| Change `now …` / `now … not` | `Relations.i6t:253–291` | Sets the bit with OR, or clears it by subtracting the mask. The only side effect is `VTOVS_CACHE_BROKEN = true`. | C |
| Persistence | `WorldModelKit/Sections/State.i6t:28–47` → `Architecture32Kit/Sections/State.i6t:47–70` (`@save`/`@restore`), `Architecture16Kit` l.60 | **No relation-specific save format.** The bitmap is a writable array (`inter/final-module/Chapter 4/Inform 6 Constants.w:229`, emitted without `static`), so the VM's whole-memory save includes it. A save is valid only for the same compiled story file. | C (emission) / I (VM semantics) |

Other findings:
- A "trusting relation storage" property is created but never used for this form [C+I].
- Dynamic relations (kinds of value with no finite range) use an initialiser function and heap storage instead; this trace didn't follow that path [C].

**Unverified (would need a compile or run):**
- the exact emitted Inform 6 symbols;
- whether the guard functions are emitted and how they behave when the class check fails;
- where `IncreasingPowersOfTwo_TB` and `BlkValueGetLongBlock` are defined;
- the C target's save model;
- a save/restore round trip.

## 4. How this compares with what EngAIn has (facts only, see the linked findings)

| Question | Inform 7 (above) | EngAIn at `e75923c1` |
|---|---|---|
| Typed relation declaration | Yes: domains and multiplicity per side | No. `tier1/engainos/core/zw_core.py` uses untyped strings. |
| Stored facts | Compile-time inferences, then a bitmap | `zw_core` in-memory dict on the subject only, **no callers**. Engionality `relationship_deltas` are **validated only, never stored**. |
| Invalid participants | Run-time domain problem | `zw_core`: unknown subject → `ValueError`, unknown object accepted. The Engionality gate doesn't check `target_id` exists. |
| Persistence | VM memory snapshot | None on any relation path |

Details: `docs/architecture/ENGAIN_AUTHORITY_FINDINGS_2026-10-17.md` §5 (the `zw_core` and Engionality `relationship_deltas` rows, added 2026-11-22).

## 5. Open questions
1. Whether this Inform checkout compiles at all, given that inweb and intest are missing.
2. Whether the Zork source matches the shipped `.z3` files.
3. What the three unread PDFs in the source folder propose, especially `Godot Inform7 Novel Architecture.pdf`.
4. Whether the Inform relation model should inform EngAIn's design at all. **Not decided; nobody proposed it.**
