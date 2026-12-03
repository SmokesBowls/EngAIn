# Historical ZW parsers and converters: research record (2026-11-24)

**Research record, not a contract, spec or design.** It records what a read-only investigation of surviving ZW implementations found, so nobody has to repeat it. It proposes no replacement parser, no new ZW spec and no AP integration (AP was explicitly out of scope).

- **Method:** read-only. No historical file was modified, moved, repaired or consolidated; before/after snapshots of every source directory matched. Python code was loaded by path with bytecode writing off, each implementation in its own subprocess with only its definitions executed.
- **Companion audit:** [`../architecture/ZW_ZON_ZON4D_TEMPORAL_AUDIT_2026-11-22.md`](../architecture/ZW_ZON_ZON4D_TEMPORAL_AUDIT_2026-11-22.md) §2 (ZW dialects and tools). This record goes deeper on parsers and converters only.
- **Full evidence (generated tables, hashes, every copy, probe outputs):** `/mnt/data-drive/zw-html/bench/reports/`. Key files are named in each section below.
- **How to use the browser test bench:** see the separate instructions at `/mnt/data-drive/zw-html/bench/HOW_TO_USE_ZW_BENCH.md`. They are deliberately not in this record.
- **Labels:** **[run]** executed during this investigation · **[source]** read in source · **[owner]** owner's account · **[U]** unresolved.

---

## 1. Core findings

1. **No implementation round-trips ZW ↔ JSON without loss.** **[run]**
   - The only matched pair from one author/module is zw_mcp `zw_parser.py` (`parse_zw` + `to_zw`, June 2025). Lists don't survive it.
   - `json_to_zw` (UPPER_SNAKE converter) has no ZW→JSON partner, and its design notes never mention one.
   - `zw_gatekeeper.py` (Feb 2026) forbids ZW→JSON on purpose: `zw_to_json_forbidden()` raises.
2. **`ZW_SPEC.md` is missing.** `official_zw_validator.py` says it enforces "ZW_SPEC.md v0.1" (§6.2, §6.3); no copy exists on either drive. **[source]** The only surviving rules are the ones coded in the validator (key characters, depth ≤ 20, required fields for `object` / `container` / `scene`).
3. **No "official" parser exists.** `official_zw_spec_rules.py` is a Tkinter editor GUI, not rules. The validator and GUI import `parse_zw` via `out of root/core/zw_core.py`, which is a reconstructed 652 B shim (2026-07-16) forwarding to `out of root/gui/zw/zw_parser.py`; its own comment says the original was lost. **[source]**
4. **Three incompatible approaches to nesting**, none lossless: **[run]**
   - full depth for dicts but no lists (zw_mcp 2025, zw_tele 2025);
   - one section level with lists (2025 `code.py`, the 2026 unified parser's indent mode, lore block readers);
   - full depth only in the brace dialect `{tag {k v}}` (2026 core parser, unified parser's brace mode, `chain_zw_bridge.py`).
5. **Most failures are silent.** Only `zw_block.py`, `chain_zw_bridge.py` and the Lark grammar reject input they don't understand; the rest return partial dicts. **[run]**
6. **The two benches disagree on the same packets.** Over 261 `.zw` files (106 unique) under `/mnt/data-drive`: **[run]**
   - June 2025 TS parser: 139 accepted, 85 rejected, 37 empty. 21 accepted files are unstable on round trip; 12 crash the GDScript converter; 66 are accepted but show signs of silent loss (mostly flush-left root children, which it drops).
   - 2026 Python unified parser: accepts all 106 unique contents (87 indent, 19 brace), including 47 the TS parser rejects, but keeps only one section level in indent mode, so nested keys move to the root (worst case: `games/godotgame/data/cutscenes_ch1_ch3.zw`, 366 keys missing). Comment lines with a colon become keys.
   - The validator passes 89 of 106 and does not detect lost structure.
7. **The calculator demo is a different kind of artifact and must not be ranked against the parsers.** See §3.

## 2. Implementations found (summary)

Search covered `~/Desktop`, `/mnt/data-drive`, `/run/media/mytruelove/storage1` and Trash, including recovery/photorec folders: 311 matching `.py` files, 39 distinct contents. None imports a GUI toolkit. Detail per implementation: `bench/reports/py_converters_findings.md` and `py_converters_catalog.md`.

| era | implementation | what it does |
|---|---|---|
| May 2025 | `zw_core.py` (9d57820f), `zw_tool.py`, `zw-packet-parsing.py`, `code.py` | indent packets with ZW-REQUEST / ZW-RESPONSE / MEMORY-UPDATE schemas and ZW-400…423 error codes. `zw_core.py` 9d57820f **cannot run** (undefined names); it is not the lost original (no `parse_zw`) |
| Jun 2025 | zw_mcp `zw_parser.py` (449e5e87) | the only matched pair; arbitrary dict depth, no lists, all values strings |
| Jun 2025 | TS `zwParser.ts` / `zwToJson.ts` / `jsonToZw.ts` / `zwToGodotScript.ts` (in `/mnt/data-drive/zw-html/`) | needs root children indented; handles deep nesting |
| Jul 2025 | `zw_tele.py`; `json_to_zw` designed in LLM notes (`markor/json2zw_instructional.txt`) | `json_to_zw` was designed as an **LLM training-data formatter**, not as a parser inverse |
| Aug 2025 | `zw-protocol/tools/zw_calc_demo.py` | receiver-side semantic interpretation (§3) |
| Feb 2026 | brace parser → unified `zw_parser.py` (f7e0e786 ≈ ce853a15 ≈ 73212dcf, one trailing newline apart); `zw_gatekeeper.py`; `zw_block.py` | both dialects auto-detected; Gatekeeper builds `ZWBlock` dataclasses with a fixed schema |
| Mar 2026 | photorec carve `f1329731272.py` | the **original** `json_to_zw`; `paradox_machine/zwcodecs/json_to_zw.py` (Jun 2026) is a later adaptation |
| Oct 2026 | `chain_zw_bridge.py` | strict brace parser; rejects duplicates, trailing input, indent input |

Dates are the earliest surviving copy, not necessarily when the code was written. **[U]**

Three unrelated files share the name `zw_core.py`: the 652 B shim, a `ZwConcept`/`ZwRegistry` ontology (tier1/engainos, not a parser), and the broken May 2025 packet parser.

## 3. The calculator demo: historical reference, preserve as-is

`/mnt/data-drive/zw/zw-protocol/tools/zw_calc_demo.py` (sha256 `a078183cc3a92fb1a7371439f58468fd4a0f667eee581facb038e2d5da5880e8`, 7791 B, 2025-08-15) ships with a README that is the clearest surviving statement of ZW's principles: "meaning > labels", schema-agnostic, noise-tolerant, vocabulary remapping mid-stream, "loose in, precise out". **[source]**

- It is the executable proof of those principles: the packet can define its own vocabulary (`meaning: sun->a, moon->b`), many names map to one concept, unexpected fields are kept under `extras`, and the receiver extracts only what it needs. **[run]**
- All 8 built-in cases give the expected results (5, 6, 25, 19.1667, 4, 42, 256, 7.5) under Python ≤ 3.13. On Python 3.14, cases 3 and 5 fail only because Python removed `ast.Num`. This is runtime drift, not a logic flaw. **[run]**
- Documented limits (not defects to fix): per-packet vocabulary; mappings apply from their line onward and only to its own key names; operator detection is first-substring-match (`op: subtract the sum` runs as addition). **[run]**
- Owner position: preserve exactly as it is, as evidence of design intent, not as the official universal parser. **[owner]** Authorship (the owner attributes it to GPT-4o) is not recorded in any file; the LICENSE still has the placeholder `[Your Name or Entity]`. **[U]**
- Hash manifest of the whole package and all 10 copies: `bench/reports/zw_calc_demo_reference.md`.

**Why it matters:** the structural criteria used for everything else (nesting, list survival, round trip) do not measure the semantic principle the README calls ZW's core. Of the 39 implementations, only this one demonstrates it; most later ones assume a fixed packet or block schema.

## 4. Implication for future work (evidence, not a recommendation of a spec)

Before anyone writes another ZW parser: the spec it would implement is missing, every surviving parser loses data in a different way, and the original design intent (receiver-side interpretation) is not what most later code does. The best remaining evidence of what ZW was meant to be is the validator's coded rules, the `zw-protocol` README and calculator, and the packets themselves. Inspect `out of root/gui/zw/zw_parser.py`, `official_zw_spec_rules.py` and `official_zw_validator.py` together before deciding anything. **[owner]**

## 5. Not covered

- AP integration and the AP gates (deferred by the owner).
- `zw_gui.py`, `*_zw_gui_enhanced.py`, `zw_compiler.py`, `ap_zw_engine.py` behaviour.
- Non-Python implementations (`.js`, `.gd`) beyond the June 2025 TS modules; ZW code embedded in `.txt`/`.md` notes beyond the `json_to_zw` markers.
- The `zw-protocol/examples/*.zw.txt` packets were not in the `.zw` inventory (extension mismatch).
- Probes used 4 small fixed inputs; "nesting" means behaviour on those inputs.
