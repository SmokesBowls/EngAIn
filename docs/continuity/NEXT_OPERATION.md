# EngAIn — Next Operation

## 2026-12-02: direction change to Ob-Scene

The pause for the manuscript rewrite no longer blocks engine work. Next investigation: GodotSim consumption contracts (slice builders, scene activation intake, MR kernels, adapters). See [`../architecture/OB_SCENE_DIRECTION_2026-12-02.md`](../architecture/OB_SCENE_DIRECTION_2026-12-02.md).

## Where development stopped (2026-11-25)

**Paused for the manuscript rewrite.** All three repos committed and pushed; no work in progress. New or rewritten chapters are picked up by the live catalog; extract them with the selector's Extract button.

Last completed: **H04b** — independent world environment viewport in godotnew (`a2c4bd4`). It opens from the chapter selector, shows only the runtime's entities for the current activation stamp, routes authorized Trixel surfaces into its own `Surfaces` node, and shows an honest empty world otherwise. No terrain exists for real scenes.

## Candidate next operations (none started)

1. **Environment source** (needs D2, and D1 for metrics): decide where a scene's environment comes from, then implement it in the owning tier (WorldField/Mettaext), not in Godot.
2. **Surface colour** (needs D9): make declared Trixel appearance visible.
3. **Production wiring** (needs D3–D6): policies, credentials in `start_stack.fish`, a build caller.
4. **Entity quality**: Topologist hint filter / runtime entity resolution / Cartographer multi-component layout.

## To resume

```bash
cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn && git log --oneline -15
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider tier1/engainos/tests tier2   # expect 822 pass / 4 known fails
cd /mnt/data-drive/devvm-projects/engain-chapter-selector && python3 tests/h04_world_check.py  # expect H04 PASS
```
Read in this order: repo-root `ENGAIN_MASTER_HANDOFF.md` (the single entry point; §6 lists contradictions) → this file → OPEN_BLOCKERS.md → godotnew `docs/continuity/NEXT_OPERATION.md`. When you update these records, update the master handoff's status lines too.
