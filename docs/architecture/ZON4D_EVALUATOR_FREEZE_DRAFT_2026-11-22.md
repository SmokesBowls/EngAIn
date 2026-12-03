# ZON4D Evaluator — Spec Freeze DRAFT (milestone 1: `sample(track, t)`)

Status: DRAFT for owner decision. No code. Prepared 2026-11-22 (read-only audit). Companion to ZW_ZON_ZON4D_TEMPORAL_AUDIT_2026-11-22.md.

## 0. Sources

| ID | Source | Notes |
|---|---|---|
| S1 | `ZON4D_SPEC_v0.1.txt` (948 lines, dated 2025-12-01, labelled "Design-Frozen, Impl-Open") | It is byte-identical (md5 d69064b9) to `Appendix B — ZON4D v0.1 Specification.txt` and to markor `zon4d freeze.txt`. The `zw_pass3/.../specs` copy differs only in its trailing newline. Primary copy: storage1 `pop/Documents/documentationai-Docs/zonengine4d/zon4d/ZON4D/`. |
| S2 | `APPENDIX C — Examples & Edge Cases.txt` (its own §11, mtime 2025-12-04) | Explicitly answers the questions "missing 0.0 key" and "extrapolation modes". |
| S3 | `Appendix A — Temporal Data Model.txt` | Type eligibility table. |
| S4 | markor `ZON4D → AP v1.0 → EmpireKernel.txt` (mtime 2025-12-03) | The "clean slate" restatement. |
| F | `/mnt/data-drive/zw/zw_pass3/baseline/fixture.json` | Holds the farmer animation and its expected sample. |

## 1. Contradictions the owner must decide

| # | Topic | S1 says | S2 / S4 say | Recommendation |
|---|---|---|---|---|
| C1 | Time domain | Any numeric units. The domain is [t0, tn] with optional start/duration (§4.3). | Normalized [0,1] only. A key outside that range is an error (S2 11.6.1, S4 §2). | **S1.** EngAIn `Delta.temporal_index` / `temporal_scope` already use unnormalized floats (for example a (0.0, 10.0) scope), and the farmer fixture uses seconds. |
| C2 | Minimum keys | n ≥ 0, so at least 1 keyframe (§4.2). | At least 2 keys; fewer is an error (S2 11.6.1, S4 rule 3). | **≥1 (S1).** A single key behaves as a constant. Either rule is testable. |
| C3 | Name and modes for out-of-range time | `playback`: clamp, loop or pingpong (§6, §11.1). | `extrap`: clamp, loop, pingpong or zero (S2 11.6.2). | Use the field name **`playback`** (S1 canonical form). Defer `zero` to milestone 2. |
| C4 | Interpolation modes | step, linear, cubic or event (§5.1). | S2 uses `hermite`; S4 adds `hermite` and `nearest`. | Milestone 1 uses **step and linear only**. hermite and nearest are rejected with `invalid_interp` until decided. |
| C5 | Default interpolation | linear for numeric values, step for non-numeric (§7.2 step 6). | linear always (S4 §5). | **S1.** |
| C6 | Range that clamp/loop refer to | start … start+duration (§11.1). | t_min … t_max of the keys (S2). | Require **duration == t_last − t_first and start == t_first** in milestone 1; reject anything else. That makes the two definitions coincide. |
| C7 | Loop at its exact end point | The range [start, start+duration) is half-open (§11.1), so `t = end` wraps to the first key. | S2 uses t_min + ((t − t_min) mod period), which gives the same result. | Accept the spec as written, but **the owner should confirm**. It means a loop never returns its last key value. |
| C8 | Negative time under loop or pingpong | Unspecified. | Unspecified. | Use floor-modulo, so time wraps backwards. |
| C9 | Cubic interpolation | "Implementation-defined (Catmull-Rom, Hermite…)" yet also "monotonic… no extra overshoots" (§5.1.3). | — | The spec contradicts itself: Catmull-Rom overshoots. Only a monotone cubic (Fritsch–Carlson) satisfies both. **Defer to milestone 2.** |
| C10 | Event mode | The value between keys is "implementation-defined" (§5.1.4) but also "last known state" (§11.2). Events "fire" inside evaluation, while the evaluator must be "pure" (§11.3). | — | Defer. Proposal: `sample` returns values only, and a separate `events_in(track, t0, t1]` serves AP. |
| C11 | Unsorted keys | §7.2 says to *sort* the keys, yet §12 defines a `timestamp_order` error. | — | The canonical (ZONJ) input must already be strictly increasing, otherwise raise `timestamp_order`. Sorting belongs to the ZW-S parser, which is out of scope. |
| C12 | Rotation wrap | "modulo wrap rules" are never defined (§5.1.2); slerp is reserved for v0.2. | — | No wrap: plain linear interpolation of numbers. |
| C13 | Schema eligibility (`allow_temporal`) | Depends on ZW-H; ZW-H §2 (Fields) is missing everywhere. | — | Out of scope. The evaluator accepts already-canonical temporal objects. |

## 2. Milestone 1 contract (proposed)

Input is the canonical temporal object from S1 §6:
`{mode:"temporal", interp, keyframes:[[t,v],...], start, duration, playback}`.

`sample(track, t) -> value`:
- Pure and deterministic. It does not mutate `track` and has no clock or randomness (S1 §11.3).
- Steps:
  1. Validate the track.
  2. Map t to t_local using the playback mode.
  3. Find the bracketing keys.
  4. Return the key value on an exact hit; otherwise interpolate.
- Supported value types:
  - **step**: number, list of numbers, string/enum, or any value.
  - **linear**: number, or list of numbers of equal length.
- Errors use S1 §12 codes: `bad_timestamp`, `timestamp_order`, `overlapping_keyframe`, `invalid_interp`, `invalid_playback`, `mixed_value_types`.

Out of scope: cubic, event firing, `zero`, ZW-S syntax, ZONB, `allow_temporal`, AP crossing triggers.

## 3. Test cases (written before any code)

Interpolated floats are compared within 1e-9; values at keys must match exactly.

**A. Farmer acceptance test** (from fixture F)
- Track: linear, clamp, keys [[0,[6,0,8]],[1,[7,0,8]]].
- A1: t=0.5 (frame 15 at 30 fps) gives **[6.5,0,8]**, which is `sample.expected_position` in the fixture.
- A2: t=0 gives [6,0,8]. A3: t=1 gives [7,0,8].
- A4: t=−1 gives [6,0,8] (clamp). A5: t=2 gives [7,0,8] (clamp).

**B. Linear scalar, three keys** [[0,0],[2,10],[4,0]], clamp
- B1: t=1 → 5. B2: t=2 → 10 (exact key). B3: t=3 → 5.

**C. Step**, same keys with interp=step
- C1: t=1.999 → 0. C2: t=2 → 10. C3: t=3.5 → 10. C4: t=4 → 0.

**D. Door** (S2 §11.2): open_angle, linear, clamp, keys [[0,0],[0.2,30],[0.5,90],[1.0,90]]
- D1: t=0.1 → 15. D2: t=0.35 → 60. D3: t=0.75 → 90.

**E. Door state as an enum with step** (S2 §11.2): [[0,"closed"],[0.2,"opening"],[0.5,"open"],[0.8,"closing"],[1.0,"closed"]]
- E1: t=0.3 → "opening". E2: t=0.5 → "open". E3: t=0.79 → "open". E4: t=1.0 → "closed".

**F. Loop**, linear, keys [[0,0],[4,8]], start 0, duration 4
- F1: t=5 → 2. F2: t=6 → 4. F3: **t=4 → 0** (depends on decision C7). F4: t=−1 → 6 (depends on decision C8).

**G. Pingpong**, same keys
- G1: t=4 → 8. G2: t=5 → 6. G3: t=8 → 0. G4: t=10 → 4. G5: t=12 → 8.

**H. Single key** [[3,5]]
- H1: any t → 5. This case is valid only if decision C2 follows S1.

**I. Validation errors**
- I1: keys [[1,0],[0,1]] → `timestamp_order`.
- I2: keys [[0,0],[0,1]] → `overlapping_keyframe`.
- I3: a NaN or Inf time → `bad_timestamp`.
- I4: playback "bounce" → `invalid_playback`.
- I5: interp "hermite" → `invalid_interp` (milestone 1).
- I6: linear over string values → `invalid_interp`.
- I7: [[0,1],[1,"a"]] → `mixed_value_types`.
- I8: vectors of unequal length → `mixed_value_types`.
- I9: duration ≠ t_last − t_first → rejected (decision C6).

**J. Purity**
- J1: 1,000 calls with the same arguments give identical results.
- J2: the track object is unchanged after sampling (compare deep copies).

## 4. Integration notes (facts for the location decision)

- The kernel pattern is `tier2/godotsim/kernels/*_mr.py`: a pure function from snapshot in to snapshot out, plus an adapter in `adapters/`.
- `Delta.temporal_index` / `temporal_scope` (in `tier2/engionality/controlroom/runtime_loop.py`) carry time already, but nothing reads them.
- The sampler itself mutates nothing. However, writing sampled values back into `zon4d_state` at nested paths through `SimpleZON4DKernel` would hit its confirmed nested-undo defect: 1,846 of 5,000 fuzz cases failed. That defect should be fixed first, or sampled values kept out of the undo path.

---

## 5. Revision 2 (2026-11-23): full spec inventory read

Additional sources:

| ID | Source | Notes |
|---|---|---|
| S5 | §21 "Temporal Foundations (The Time Axis)", markor `zon4dspec.txt`, about lines 6790–7260 | The development map calls it "the mathematical and structural heart of ZON4D". |
| S6 | §23 "ZON4D/AP Temporal Query Protocol (Micro-Spec)" in zonengine4d `ZON4D/` | The query contract for `sample`, `derivative`, `range` and so on. |
| S7 | §24 "Temporal Consistency & Kernel Arbitration", §49 "Temporal Lockstep ABI", §22.16 | Define the time domains (clocks). |
| S8 | §46 "Temporal Anchors (Soft, Hard, Immutable)" in zonengine4d `TEMPORAL/` | Ordering constraints without clock values. |
| S9 | META "APPENDIX D — Author Notes_Development map" | The 40-section map. **§23 "Runtime Evaluation Model" is marked TODO and was never written.** |

### C1 revisited: the record contains a reconciliation

- S5 §21.0–21.1: time is "normalized per track (0.0–1.0)" and "mapped to world/engine time independently": `scene_t = engine_t * speed * direction`, then `mapped_t = clamp(scene_t / duration)`.
- S7 §24.1-A: every query MUST state the domain its `t` belongs to (`engine` | `story` | `explicit`). ZON4D may map between domains or reject with `UNSUPPORTED_DOMAIN`.
- All content sections (§12 emotion, §13 dialogue, §14 motion) use per-track normalized keys. §20's AP hooks use real seconds for windows ("within the last 0.2 seconds").

**Revised recommendation for C1:** keys are stored per-track normalized [0,1], following S2/S4/S5. Queries carry a time plus a domain, mapped through `start`/`duration` (S1 §6 already has those fields). That satisfies both S1-era code (`temporal_scope` (0,10) is scene time) and the later sections. The farmer fixture (keys at 0 and 1) is valid under both readings.

This replaces the "S1 units" recommendation in §1. The owner still decides.

### New contradictions

| # | Topic | Positions | Recommendation |
|---|---|---|---|
| C14 | Numeric precision | §21.8 requires "fixed 32-bit float, not doubles". Python and the test tolerance here assume float64. | Milestone 1 uses float64 with a 1e-9 tolerance. float32 determinism is deferred and needs a decision when ZONB/Godot parity matters. |
| C15 | `t` exactly on a step boundary | S1: the value at a key is that key's value. §23.2: return `DISCONTINUITY` with left/right values. | `sample` returns the key value, as in test C2. A separate `query_sample` envelope may report `discontinuity:true` in `meta`. |
| C16 | Error model | S1 §12 uses lowercase codes (raise or reject). §23.1 uses the envelope `{status, code, value, meta}`, "never exceptions", with codes OUT_OF_RANGE/NO_DATA/DISCONTINUITY/…, and OUT_OF_RANGE is used even where playback would clamp. | Two layers: the pure `sample` raises S1 codes on invalid *tracks*, and the §23 envelope wraps it for AP. Out-of-range `t` follows playback, not an error. |
| C17 | Duplicate key times | S1: `overlapping_keyframe` error. §21.3: the last one wins (collapse). | An error for canonical input; collapse belongs to the authoring/merge layer. |
| C18 | Number and names of clocks | §22.16 has 3 (engine/world/scene). §24.1 has 3 (engine/story/query). §49.1 has 4 (engine/kernel/narrative/performance). | Milestone 1 needs only `explicit` t. The domain list waits on the Lorenuity integration. |
| C19 | Interp/extrap vocabulary | §21.5 adds `smooth` and `bezier`; §21.6 adds `hold` and `continue`. | Same as C4: reject anything not in milestone 1. |
| C20 | Single key and no keys | §21.11: one key gives a constant; no keys is an error unless a default is given. | Agrees with S1 on C2 (≥1). Test H stands. |

### Where "ordered but not clocked" time belongs

§46 anchors express order and position without clock values ("arrived before sunset", "born after the Fall of Tiamat"). Hard and Immutable anchors are the natural representation of authored manuscript chronology, such as the `time:`/`continuity:` scene-meta lines. They are **not** keyframes, and the evaluator does not need them for milestone 1.
