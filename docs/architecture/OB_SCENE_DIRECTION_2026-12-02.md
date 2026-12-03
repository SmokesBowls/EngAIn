# Ob-Scene Direction — 2026-12-02

**Status:** owner decision, recorded 2026-12-02. **Sync tag:** `obscene-sync-2026-12-02`. Every owned repo was committed, tagged and pushed (where it has a remote) on this date, so the tag marks the same point in time across all of them.

## The decision

The project's identity changes, not just where its input comes from.

- **EngAIn** was built to turn one manuscript into a game.
- **Ob-Scene** is a game creation system. Converting a manuscript becomes one of its capabilities in the future. It is no longer the dependency everything rests on.
- **EngAIn stays the engine under the hood, under new management.** Under Ob-Scene, it serves game creators. The first creators are us, building *Burdens of a Forgotten Past*.

> We are no longer building an engine around our game. We are building a game creation system that we will use to build our game.

## No longer required before engine work continues

- Finishing the manuscript.
- Perfecting Mettaext extraction.
- Solving semantic interpretation.
- Building a complete linguistic ID system (Lexicon).
- Automatically discovering every spatial relationship (Topologist / Cartographer for authored maps).

**Preserve these projects. Don't delete, repair or redesign them now.** They become optional ways to discover information that Ob-Scene can also let a creator declare directly.

## Still AI-coauthored

Ob-Scene is an AI-coauthored game creation environment, not a plain editor. It has three AI interfaces:

| AI interface | Working environment | Purpose |
|---|---|---|
| PKM Assistant | Obsidian | Worldbuilding, profiles, lore and structured game information |
| Foundry | Godot editor | Game construction, asset integration and scene editing |
| Dragon | Godot runtime | Live world interaction, simulation assistance and runtime inspection |

The human and the AI fill in profiles together, in conversation, instead of through manual forms. The engine's contracts make sure the result is usable.

**The roles:** the AI assists with creation. The deterministic kernels do the calculations. The governance layer keeps authority. Godot presents the results.

## Which way information travels (direction only, not a verified call graph)

```
source (Ob-Scene profiles / maps / Mettaext, optional middle tiers)
  → EngAInOS governance (admission)
  → GodotSim snapshot  [scene_activation_intake.py]
  → slice_builders.py cuts a slice per kernel
  → kernels/*_mr.py compute (pure, snapshot-in/snapshot-out) → deltas
  → runtime applies deltas to the snapshot
  → adapter / bridge → Godot (renders; sends commands back, never state)
```

## Next investigation: GodotSim's consumption contracts, not Mettaext's output

This is not a full engine audit. It reads only what the engine consumes:

- `tier2/godotsim/slice_builders.py`
- `tier2/godotsim/scene_activation_intake.py`
- `tier2/godotsim/kernels/*_mr.py`: spatial, behavior, combat, inventory, dialogue, navigation, perception, quest, piece
- `tier2/godotsim/adapters/`

For each kernel, answer these questions: what input it requires, in what format, which adapter supplies it, where the result goes, and how Godot presents it. The answers become the blueprint for what Ob-Scene profiles must provide. The kernel contracts set the minimum a profile must carry, not the maximum.

## Explicitly not changing now

- No renaming of directories, imports or internal EngAIn identifiers. That is a separate engineering decision.
- No rebuilding or discarding of existing architecture, contracts, kernels or achievements.

## Open question this raises

Earlier doctrine (2026-10-17) says the story is canon and the only authority. With authored Ob-Scene profiles as a source, the owner needs to decide what counts as canon (the profile, the manuscript or both) and which one wins when they conflict.
