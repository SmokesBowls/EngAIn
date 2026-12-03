# Ob-Scene Direction — 2026-12-02

**Status:** owner decision, recorded 2026-12-02. **Sync tag:** `obscene-sync-2026-12-02`. Every owned repo was committed, tagged and pushed (where it has a remote) on this date, so the tag marks the same point in time across all of them.

## The decision

The project's identity changes, not just where its input comes from.

- **EngAIn** was built to turn one manuscript into a game.
- **Ob-Scene** is a game creation system. Converting a manuscript becomes one of its capabilities in the future. It is no longer the dependency everything rests on.
- **EngAIn stays the engine under the hood, under new management.** Under Ob-Scene, it serves game creators. The first creators are us, building *Burdens of a Forgotten Past*.

> We are no longer building an engine around our game. We are building a game creation system that we will use to build our game.

## Ob-Scene is a playable Codex

The pivot changes how the Codex gets filled in, not what the Codex is.

```
Book
 └── Chapter
      └── Scene
           ├── [[Character]]
           ├── [[Environment]]
           ├── [[Dialogue]]
           ├── [[Quest]]
           └── [[Runtime]]
```

- Each linked page can carry its own descriptions, quotes, properties, references, assets and a working Godot scene.
- A reader can click a character to learn about them, a location to explore its history, a weapon to inspect its properties, a chapter to read its narrative, or a runtime to play it.
- **Obsidian** holds the connected knowledge. **Godot** gives it a working, playable form. **EngAIn** provides the machinery underneath. **AI** helps build all of it.
- The Codex keeps its narrative structure: books, chapters, descriptions, quotes and citations. Only the requirement to extract all of it automatically from a manuscript goes away. A description is written with the AI rather than extracted. Spatial properties are declared rather than reconstructed. Relationships are set with Obsidian links and properties rather than discovered.

## The manuscript stays in the system but is neither the authority nor a dependency

These are three separate things. Earlier work treated them as one.

- **The manuscript** stays inside Ob-Scene, word for word and unmodified. It is the creative reference, a guidebook for the human and the AI while they work out world details.
- **The Codex** is the authored game knowledge.
- **The creator** decides what goes into it.
- **EngAIn** governs and runs the accepted game declarations.
- **Godot** gives them a working form.

The game is a separately authored work. Where it departs from the manuscript on purpose, that is not an error. Another Ob-Scene creator may have no manuscript at all.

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

**Write lanes (one environment each, no competing writers):**
- **The Obsidian AI writes only in Obsidian.** PKM Assistant is a candidate, not a commitment; other plugins will be evaluated.
- **Foundry writes only in the Godot editor.**
- **Dragon writes nowhere itself.** It makes tool calls to Foundry. A request made during play is a proposal under Foundry's existing PROPOSE_EDITS approval, so playing the game can never silently edit the game.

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

## Kernels are small on purpose

Small kernels with clear inputs and outputs are a foundation that can grow, not a deficiency. When investigating, tell apart four conditions: deliberately limited, incomplete, working but disconnected, and a capability that doesn't exist yet. Only the last three are work items.

## Compatibility points (design work, not crises)

- **Evidence gates that require citations to prose:** the Topologist cited occupancy, Codex keys by source span, and the interim identity directive. These need "creator-authored" accepted as a provenance kind. A quote taken from the manuscript still cites the resident text.
- **Text pipeline shaped around narration segments** (`look`/`status`/`snapshot["scene"]` built from Pass 4 `=segments`): an authored room or scene description fills this role.
- **Chapter-keyed scene IDs** (`catalog_id`): books, chapters and scenes stay as the Codex structure. EngAInOS mints the IDs.
- **Links don't say what a relationship is.** `[[Tran]]` gives navigation but not its meaning (owns, hostile to, located in). The relationship kinds the kernels need come from page properties (frontmatter). This is where the kernel input contracts become profile fields.
- **The `[[Runtime]]` link joins Obsidian and Godot.** Obsidian owns identity, lore and stats. Godot owns placement and geometry. EngAIn owns runtime state. Placements authored in Godot must go through EngAIn admission, so Godot never becomes the owner of spatial truth.

## Superseded

The 2026-10-17 doctrine "story = canon = only authority; no human authority" is superseded. The creator is the authority for accepted Codex content.
