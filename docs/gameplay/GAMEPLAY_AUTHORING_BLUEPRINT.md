# Gameplay Authoring Blueprint

**Version:** 0.1 (living document, first assembly) · **Started:** 2026-12-14 · **Maintainer:** the owner. Agents propose changes; they do not edit locked items.

**What this is.** The single master reference for authoring gameplay. It brings together today's locked decisions, the nine recovered gameplay design documents (August 2026), battletest (October 2026), Profile Contract v1.0 with its v1.1/v1.2 corrections, the 264-element registry and its Task 5 capability audit, and the engine as it exists today. Every system is translated into mechanics and authoring requirements, and the gaps are left visible.

**What this is not.**
- It does not authorize implementing anything it describes.
- It is not balance. Every number below is a recovered value or a proposal unless it is marked LOCKED.
- It does not replace the architectural contracts. Authority, execution boundaries, governance, persistence and temporal authority stay with the existing EngAIn contracts (`AGENTS.md`, `HANDSHAKES.md`, the authority spec).

**How to read it.** Every statement carries one of these tags:

| Tag | Meaning |
|---|---|
| **LOCKED** | Owner decision. Do not re-litigate. Source: memo M or the owner's statements of 2026-12-14. |
| **AUTHOR** | Marked author-approved inside battletest (`AUTHOR-APPROVED` block or "Author decisions (canon)"). |
| **RECOVERED** | Written in one of the nine documents or in a battletest source. Mostly AI-drafted during design chats, so **not owner-approved** (memo M: "AI-generated suggestions in historical documents are not automatically owner-approved"). |
| **PROPOSAL** | A mathematical or design proposal (from this blueprint or another assistant). Not approved. |
| **DEMONSTRATED** | Exists in code with passing tests. Not yet verified in gameplay (Task 5: 0 elements verified). |
| **?** | Unresolved. Missing evidence, missing decision, or missing math. Kept here on purpose. |

Each mechanic block uses the same fields: **Intent** (original design intent) · **Gameplay** · **Needs** (attributes, resources, conditions) · **Math** · **Authoring** · **Exists** · **Missing** · **Sources** · **Open**.

---

## 0. Sources and precedence

### 0.1 Precedence (LOCKED, memo M)

1. The owner's latest explicit decisions.
2. The reconciled original gameplay documents: the nine documents (D1–D9) and battletest (BT).
3. Profile Contract v1.2 (PC).
4. Verified Arena and EngAIn implementation references (CODE). Implementation behaviour is evidence, not policy.

Governing rules:
- Precedence applies to gameplay intent, not to architectural authority.
- Silence in a higher source does not cancel compatible information from a lower one.
- Compatible mechanics merge; they are not discarded.
- Conflicts at the same level are **reported here, not resolved**.
- Superseded mechanics keep their provenance.
- Unresolved decisions must not become implementation defaults.

**Inside level 2 (open):** D1–D9 and BT are the same level. Where they conflict, this blueprint reports the conflict. It notes, without deciding, that BT is later (October against August) and carries explicit author-approval marks, while D1–D9 are AI drafts.

### 0.2 Source list

| Id | Source | Location |
|---|---|---|
| M | Task 6 locked decisions memo, 2026-12-14 | `~/Downloads/TASK6_LOCKED_DECISIONS_2026-12-14.md` (not in the repo, so a copy may belong in `docs/gameplay/`) |
| O | The owner's statements in chat, 2026-12-14 (AP naming, death, persistence, lingering effects, towns) | Session record; restated in §10 and §14 |
| D1 | taxonomy of existence | `/mnt/data-drive/Ob-Scene-EngAIn/EngAIn-Gameplay-Design/taxonomy of existence.md` |
| D2 | taxonomy review | same folder, `taxonomy review.md` |
| D3 | genome Genesis | same folder, `genome Genesis.md` |
| D4 | biome adaptation (The Planetary Sculptor) | same folder, `biome adaptation.md` |
| D5 | biome RPG attributes | same folder, `biome RPG attributes.md` |
| D6 | biome centered magic | same folder, `biome centered magic.md` |
| D7 | biome chain magic | same folder, `biome chain magic.md` |
| D8 | elemental displacement environment attributes | same folder, `elemental displacement environment attributes.md` |
| D9 | partial hero elemental mapping | same folder, `partial hero elemental mapping.md` |
| BT | battletest repo | `github.com/SmokesBowls/battletest` (2 commits). Start at `SESSION_HANDOFF_2026-10-20.md`, then `ENGAIN_COMBAT_MAGIC_SPEC_v0.1/00–07`, `elemental_reaction_matrix_v0.1.md`, `chain_mr_sketch.py`, `magic_library_manifest.json` (49 Drive spell files) and `research/` |
| PC | Ob-Scene Profile Contract v1.0, plus Task 4 (v1.1 consistency correction, whose Part 1 the Sheetsmith README calls "v1.2 corrections") | `~/Documents/sim elements/`; layouts at `/mnt/data-drive/Ob-Scene-EngAIn/unified-codex-prototype/codex_vault/Sheetsmith layouts/` |
| MAP | Mathematical and Functional Dependency Mapping (DeepSeek) | `~/Documents/sim elements/Mathematical and Functional Dependency Mapping.md` (**not yet read for this draft**) |
| T5 | Task 5 capability audit: 264 registry elements, 0 verified / 48 partial / 216 missing | `/mnt/data-drive/EngAIn_Recovery/TASK5_CAPABILITY_AUDIT_2026-12-10/` |
| AR | Arena Codex Runtime v0.3.3 operators (12 `op.*`). The owner said on 2026-12-14 that the runtime itself is no longer needed, so this is a reference only. | `~/Downloads/Codex-Runtime-v0.3.3-source/src/character/simulation.mjs` |
| CODE | This repo | file paths given inline |

**Not located (?):** JEV (§11), the Perchance research (§12), "Lifeology" as a document (§1), the original Drive spell files beyond the battletest manifest, the owner's pad-layout drawings, and the missing fifth hero file (D9 §3).

---

## 1. Ontology and Lifeology

**Intent (RECOVERED, D1/D3):** identity is layered. Four strata answer four questions: **Ontology** (what are you), **Genome** (how are you built), **Biome** (where were you shaped) and **Culture** (who do you belong to). "We are not separate. We are layered."

**Gameplay translation (PROPOSAL).** Ontology selects **which simulation systems apply to an entity at all**. It is the switchboard: biology, biome stress, gravity anchoring, light, and so on. Genome, biome and culture then set values inside the systems that apply. This maps directly onto PC principle 4, where "Not Required" is a first-class value, and onto PC §5 per-context classification overrides.

| Ontology | Recovered traits (D1) | Systems that apply (PROPOSAL) | Systems that do not apply (PROPOSAL) | Status |
|---|---|---|---|---|
| **Bion** | organic, born/age/die, biome-pressured, heals biologically | HP, stamina, physiology (§3), biome stress (§4), hunger/thirst (PC §13, conditional) | gravity anchoring | Established in lore |
| **Gravitonian** | made of spacetime/mass; does not evolve; humanoid form is an interface; anchors to mass; time dilates nearby | Vrill Burn / anchor strain (§4.6), mass anchoring, local physics adjustment | biome stress (D5 §4: "ignores this entire table"), oxygen dependency | Established (Vale) |
| **Conscion** | awareness precedes form; may be non-corporeal; can inhabit vessels | ? | ? | **?** D2 advises keeping it mysterious |
| **Photon** | coherent light; passes through matter; needs energy gradients | ? | ? | **?** |
| **Lifetron** | forged synthesis of Bion + Gravitonian (+ Conscion/Photon); self-sustaining | ? A transformation target rather than a starting ontology | ? | **?** Story-gated (Sera + Zephyr + Vale) |

- **Needs:** an `entity.ontology` element. The registry has `entity.species` (T5: partial). Whether ontology is a registry element at all is **?**
- **Math:** none recovered. Ontology is categorical. It gates which elements apply and does not scale numbers.
- **Authoring:** an ontology declaration lists its required elements, its Not Required elements, and its replacement mechanics (for example, Gravitonian replaces biome stress with Vrill Burn).
- **Exists:** PC §5 classification and override model (contract only, no code). `entity.species` is partial in GodotSim.
- **Missing:** an ontology element; gating of systems by ontology (no code anywhere).
- **Open:**
  1. **Lifeology:** the owner's term. No recovered document defines it. Is it (a) how each ontology's form of life works in play (as this section assumes), (b) a separate discipline, or (c) the Lifetron synthesis? **?**
  2. Can an entity change ontology during play (Anunnaki "ascending", Lifetron "forged")? If so, this is a progression rule (PC §19). **?**
  3. Whether Elohim or Draco get playable or enemy profiles. **?**

---

## 2. Genome

**Intent (RECOVERED, D1/D3):** for Bions, genome is the body plan. The "Human genome as universal architecture" principle: the same genome on different worlds yields different peoples, and "the planet's biome constructs the biology."

| Genome | Key traits (D1) | Examples |
|---|---|---|
| Human | bipedal universal blueprint; adapts to nearly any biome; interbreeds across expressions | Pleadians, Martians, Nordics, Sirians, Lyrians … |
| Reptilian | predator-optimized: scales, slit pupils, claws, adrenal systems, denser musculature | Reptilians |
| Giant | mass-optimized: dense bone, large frame, primal strength, elemental resonance | Giants |
| Draconic | aerial/void-optimized: wings, tail, durability, energy resistance | Draco |

**Conflict (same level, reported):**
- D1 and D3 list **four separate genomes**.
- D2 and D3's own afterword **propose a single Universal Humanoid Genome**, with Reptilian, Giant and Draconic moved to biome expressions, so that interbreeding becomes "how divergent are these expressions".
- This proposal is AI-drafted and **not owner-approved. ?**

- **Gameplay (PROPOSAL):** genome supplies the **structural baseline**: body plan, tissue layers (`phys.tissue_layers`), mass class, natural weapons and armor, and bloodline compatibility (`trait.bloodline_compatibility`). Genome modifies attributes only through declared traits, never through a hidden species bonus table.
- **Needs:** `phys.tissue_layers`, `phys.mass`, `trait.bloodline_compatibility`, `trait.mutation_susceptibility` (all PC §13–14).
- **Math:** **?** None recovered. Genome-level attribute modifiers are not separated from biome modifiers in D5: "Base Modifier: +5 STR, +3 CON" for Giants mixes the two.
- **Authoring:** a genome declaration with body plan, trait list, and allowed biome expressions.
- **Exists:** `phys.mass` is partial in GodotSim (T5). Nothing else.
- **Missing:** genome as a declared layer; any interbreeding or bloodline mechanic.
- **Open:**
  1. Four genomes or one Universal Humanoid Genome? **?**
  2. How a D5 base modifier splits between genome and biome. **?**
  3. Does genome matter in play beyond appearance and traits (for example, breeding facilities as a system)? **?**

---

## 3. Biology and physiology

**Intent (RECOVERED, D4):** each biome expression comes with concrete physiology: lungs, blood, metabolism, sleep cycles, senses and diet. D4 is the richest physiology source; examples include breath-hold of 45–90 minutes for aquatic, 7–10 days without water for arid, and Cryo "must eat frequently".

**Contract shape (PC §9, §11, §13):**
- Resources: `resource.hp`, `resource.stamina`, `resource.blood_volume`.
- States: `state.consciousness` (alert/impaired/unconscious/coma), `state.pain`, `state.exhaustion` (0–6), `state.body_temperature`, `state.hypoxia`, `state.wetness`, `state.blood_loss`.
- Physiology: `phys.metabolic_rate`, `phys.hunger`, `phys.thirst`, `phys.caloric_balance` (conditional).
- `derived.vitality`: formula deferred.

### 3.1 Health and death

- **LOCKED (M, O):** HP 0 = **death** unless an explicitly declared protective mechanic intervenes.
  - Incapacitation and unconsciousness are independent states, not stages of HP.
  - Protective mechanics are allowed generically, including attribute-based saving throws. Each must declare eligibility, trigger, resolution, resulting state, duration and limitations.
  - **There is no universal automatic CON death save.**
- **Recovered protective mechanics (examples to author under that schema):**
  - Viên's *Final Transfusion* ("cheat-death", D9).
  - Thắng's *Celestial Rebirth* (revive, D9).
- **Exists (DEMONSTRATED):** `tier2/godotsim/kernels/combat3d_mr.py`.
  - `CombatEntity.apply_damage` floors HP at 0 and sets `alive=False` when HP reaches 0. This already matches the locked rule.
  - `step_combat` raises the alert `entity_died` and a low-health alert at 25% (T5).
  - AP code rule `rule_no_negative_health` (`tier1/engainos/aproom/ap_core.py`).
  - Known defect (T5): a negative damage amount heals past max.
- **BT note:** battletest lets HP go below 0 ("there is no death here; Combat3D owns death"). This is compatible: BT is a sketch, and the kernel owns death.
- **Missing:** protective-mechanic hook (an interception between the damage and the `alive` transition), revive semantics, death-state persistence.
- **Open:**
  1. Does *Celestial Rebirth* revive the dead (which would mean death is reversible by declared mechanics) or only prevent death? **?**
  2. Instant-death displacement (D8: pushed off a ledge "die instantly (or massive fall damage)"). Is a ledge kill allowed to bypass HP? **?**
  3. Does death of a party member persist across scenes and acts? Presumably yes under the persistence rule (§10). **?**

### 3.2 Stamina, Constitution and Endurance

- **LOCKED (M):**
  - The attributes are STR, AGI, CON, PER, INT, WIL and **END**.
  - **STAM is a resource, not an attribute.**
  - Conventional meanings bind, but more than one attribute may contribute to a derived value.
  - The exact CON, END and stamina formulas are **open**.
- **Recovered:**
  - D5: "CON: Max HP, Stamina pool, resistance to poison/disease".
  - PC §8: "END: stamina consumption rate, sustained performance, recovery rate"; `resource.stamina` "consumption governed by `attr.end`".
  - D4 (low-G): "fast-twitch dominant: explosive movement, low endurance. Tire quickly in gravity."
  - D4 (high-G to Earth): "massive stamina boost, can run for hours".
- **Reconciliation (PROPOSAL, compatible merge, not a decision):**
  - **CON sizes the pool:** HP and stamina capacity.
  - **END sets the flow:** stamina expenditure and recovery rates, plus sustained-performance thresholds.
  - This keeps both sources and matches PC's `base_capacity` / `expenditure_rate` / `recovery_rate` split (PC §7).
  - Shape only:
    - `stamina.base_capacity = f(CON, END?)`
    - `stamina.expenditure_rate = action_cost × g(END)`
    - `stamina.recovery_rate = h(END, state, environment)`
  - f, g and h are **?**
- **Exists:**
  - AR has `op.consume`, `op.recover`, `op.reserve`, `op.release` and `op.threshold_eval` (reference only).
  - Engionality effects can drain or regenerate any numeric path per second or per turn (`tier2/engionality/controlroom/effects.py`).
- **Missing:** `resource.stamina` anywhere in the runtime (T5: missing). Stamina costs on actions.
- **Open:**
  1. Is stamina spent by spells, by physical actions, or both? The recovered docs disagree (§6.4). **?**
  2. What exhaustion (`state.exhaustion` 0–6) does at each tier. **?**

### 3.3 Injury, conditions and survival

- **Recovered:**
  - D5 drains and disables: desiccation, hypoxia and salt shock, drowning (suffocation timer halved), "bones creak" knockback damage, heat stroke, biorejection, and "Fungal Rust".
  - PC §12 conditions: bleeding, infection, necrosis, fever, hypothermia, hyperthermia, atmospheric toxicity, and others.
- **Gameplay (PROPOSAL):** each recovered drain becomes a declared **effect** (§10) bound to a **threshold** (PC type 12) and an **environment** property (§4). Nothing is hardcoded per faction.
- **Missing:** every PC §11–13 state except `state.fear` (T5: G2 has 0 verified / 5 partial / 68 missing).
- **Open:** survival needs (food, water, air) as a resource economy. D5's "Giants require 2× rations" implies one exists; its scope is **?**

---

## 4. Biome adaptation

**Intent (RECOVERED, D5):** "a Pleadian stepping onto Mars shouldn't trigger a scripted 'You instantly die' … it needs to feel like tactical risk vs. reward." Foreign biomes cost numbers, not lives. Gear turns a Red Zone into a Yellow Zone. The system rewards diverse squads.

### 4.1 Biome expressions (RECOVERED, D1/D4)

There are seven, plus Variable:

| Expression | Factions | Key physiology |
|---|---|---|
| Aquatic | Pleadians (Europa) | — |
| Arid | Martians (Mars) | — |
| Low-G/Void | Orions (Moon), Lyrians (Titan) | — |
| Cryo | Nordics (Enceladus) | — |
| Predator | Reptilians | — |
| Mass | Giants | — |
| Tech | Arcturians (Phobos), Zetas (Callisto) | — |
| Variable | Sirians | adapts per habitat |

Navigation-adapted (Centaurians) and Illusion-adapted (Vegaans) appear in D3 but have **no stat block. ?**

### 4.2 Stress tiers (RECOVERED, D5)

| Tier | Example (D5) | Stat effect | Extra |
|---|---|---|---|
| Home (Green) | — | full stats; home passive | no upkeep |
| Tolerable (Yellow) | Low-G to Void | −1 to relevant stats | small upkeep (+1 food/water per day) |
| Hostile (Red) | Aquatic to Arid | −3 to relevant stats | **resource drain** (for example, −5% max HP per turn) |
| Extreme | Giant on a Zero-G station | −5 to relevant stats | **disabling effect** |

**Internal inconsistency (reported):**
- The generic tiers say −1/−3/−5.
- The per-faction tables use specific pairs: Pleadian Hostile STR −2 / CON −4; Martian Extreme STR −4 / CON −5; Low-G Extreme AGI −6 / STR −5.
- Reading (PROPOSAL): the tiers are defaults and the faction tables are authored overrides.

### 4.3 Per-expression profiles (RECOVERED, D5; numbers not owner-approved)

| Expression | Base modifier | Home passive | Hostile (drain) | Extreme (disable) |
|---|---|---|---|---|
| Aquatic | +2 CON, +1 PER | Pressure Resilience: armor +20%, breathe underwater | STR −2, CON −4; Desiccation −5% max HP per turn without moisture suit; move −20% | STR −4, CON −6; cannot dash/sprint |
| Arid | +2 STR, +2 WIL | Dune Stalker: sandstorm immune; stamina regen +20% in heat | STR −2, CON −3; Hypoxia & Salt Shock; +10% damage from Cryo/Chemical; move −15% | STR −4, CON −5; cannot hold breath; suffocation timer halved |
| Low-G/Void | +3 AGI, +2 PER | Weightless Grace: 30% dodge, no fall damage | STR −3, CON −3; Fragile Frame: melee −25%; 5 damage per knockback | AGI −6, STR −5; Crushed: no heavy weapons; double stagger (prone 2 turns) |
| Cryo | +2 CON, +2 PER | Cryo-Stasis: cold-DoT immune; HP regen +1 per turn | AGI −2, WIL −3; Thermal Overload: +10% Fire/Plasma damage; stamina drain ×2 | CON −4, AGI −3; Heat Stroke: no Focused Aim; cool down 1 turn every 3 actions |
| Predator | +3 STR, +3 PER | Adrenal Surge: below 30% HP, +50% melee | STR −3, AGI −4; Cold-Blooded: move −30%, attack speed −20%; Slow stacks below 0 °C | STR −5, AGI −6; Hibernation: Cryo hit freezes (stun 2 turns) |
| Mass | +5 STR, +3 CON | Bedrock: knockback immune; +50% HP regen from food | AGI −4, PER −2; Gluttony: 2× rations; jump halved | AGI −6, PER −5; Projectile: cannot anchor; ranged accuracy −40% |
| Tech | +3 INT, +2 WIL | Machine Symbiosis: +20% hacking; virus immune | CON −3, STR −2; Biorejection: poison ×2; paste only | INT −3, CON −4; Fungal Rust: tech cooldowns ×2 |

Two problems with this table:
- The home passives use **real-time units** ("attack speed", "stamina regenerates 20% faster") alongside per-turn units. See §9: there is no universal conversion.
- D4's migration table adds outcomes with no numbers, for example "Low-G to Earth: bones fracture spontaneously" and "Giant to Earth: massive stamina boost". **?**

### 4.4 Gear mitigation (RECOVERED, D5)

| Gear | Effect |
|---|---|
| Mk I Adaptive Suit | Hostile penalties go from −3 to −1; stops the HP tick |
| Mk II Environment Rig | removes all stat penalties; costly to maintain |
| Biome-Seed Injector | temporarily changes home biome for 1 hour |

Specific examples:
- Moisture-Retention Suit: Pleadian CON penalty becomes −1 and the HP tick is removed, at the cost of being heavier and losing bioluminescent stealth.
- In D7 the same suit cuts the casting penalty from −40% to −10%.
- Cooling Packs (Cryo) and heated exo-armor (Predator) are named without numbers.

### 4.5 The world-map layer (RECOVERED, D5 §3)

- A "Survival Budget" per zone: Green has no upkeep, Yellow has small upkeep, Red needs a shield charge or takes HP per hour.
- Mission example: Pleadians in an Arid fortress take 5 HP per 10 minutes in the open.
- These **time units differ from combat units** (§9).

### 4.6 The Gravitonian exception (RECOVERED, D5/D6/D7)

- Vale ignores biome stress ("Gravity Anchor").
- His weakness is a **Vrill Burn meter**: internal damage over time near Sera's life-song. "His weakness is ontological, not environmental."
- PC has `resource.vrill` and `state.anchor_strain` ("provisional; alias `structural_strain_vale`").
- How Vrill Burn maps onto these is **?** It could be a state, a resource drain, or an effect.

### Fields for the biome adaptation system as a whole

- **Needs:**
  - environment: `env.temperature`, `env.pressure`, `env.gravity_magnitude`, `env.oxygen_availability`, `env.water_depth`
  - traits: `trait.biome_compatibility`, `trait.thermal_tolerance`, `trait.pressure_tolerance`, `trait.gravity_adaptation`
  - equipment mitigation (PC §16)
- **Math (PROPOSAL, shape only):**
  - `stress_tier = classify(entity.home_expression, scene.biome)`, using an authored compatibility matrix.
  - `attr.X.effective = attr.X.base + Σ biome_modifier(tier, X) + Σ gear_mitigation(X)`, floored at a minimum that is **?**
  - Drains are effects (§10) with `unit: turns`, or a world-map unit.
- **Authoring:**
  - one **biome declaration** per biome (its environment properties);
  - one **expression declaration** per expression (home, tolerable, hostile and extreme lists, passives, drains, disables);
  - one **compatibility matrix** (expression × biome → tier);
  - gear declarations with mitigation entries.
- **Exists:**
  - `classify_biome(elevation, moisture, heat)` in `tier2/worldfield/terrain_thresholds.py` (T5: isolated, not in the runtime);
  - `env.gravity_*`, `env.terrain_type` and `env.water_depth` are partial (T5 G4);
  - Engionality per-turn effects for the drains.
- **Missing:**
  - a scene biome field reaching the runtime (WorldField was cut from the runtime in the June tier move);
  - effective-attribute recalculation;
  - a gear mitigation operator.
- **Open:**
  1. Which "relevant stats" each tier hits when no faction override exists. **?**
  2. Do tier penalties stack with a hostile-biome casting penalty (§6.4)? **?**
  3. Can a biome be partly hostile, for example by humidity alone? D4 implies separate axes (humidity, gravity, temperature), while D5 uses whole-biome tiers. **?**
  4. Acclimatization over time (D4: "must acclimatize slowly over months"). **?**

---

## 5. Culture and origin

**Intent (RECOVERED, D1/D3):** culture is social, not biological. "'Pleadian' isn't a species, it's a culture." Pleadian psychic and spiritual traits are cultural, not biological. D2/D3 propose (AI, **not approved**) that a Pleadian could be any biome expression born into Pleadian civilization.

**Conflict (reported):**
- D6, D7 and D9 attach **elemental affinity and signature perks to factions** (Pleadian → Hydro and Tidal Efficiency; Martian → Terra and Grit Blast).
- D1 puts factions at the culture layer, but the perks are justified biologically ("Grit Blast: sand in the eyes"; "Pleadian: Hydro").
- So **is elemental affinity cultural (learned) or biological (biome expression)? ?**
- This decides whether a Reptilian raised as a Pleadian casts Hydro cheaply.

**Gameplay (PROPOSAL):**
- Culture grants **learned** things: abilities, techniques, signature perks if cultural, faction standing (`rel.faction_standing`), languages and knowledge (`prog.knowledge_acquisition`).
- Biome expression grants **innate** things.
- PC §5's progression dimension (`innate` / `learned` / `unlocked` / `evolving`) is the existing mechanism for the split.

| Faction (D1) | Origin | Alignment (D1) |
|---|---|---|
| Pleadians, Martians, Orions, Nordics, Sirians, Andromedans | Rebellion | — |
| Reptilians, Anunnaki, Giants | Antagonists | — |
| Lyrians, Arcturians, Zetas, Centaurians, Vegaans | Neutral | — |
| Elohim, Draco | Guardians | — |
| Nephoretti (Sera), Igigi (Zephyr) | named in D1/D3 | layer placement **?** |

- **Exists:** `rel.allegiance` is partial (T5 G5).
- **Missing:** culture as a layer; learned-ability grants.
- **Open:**
  1. Where affinity comes from (above).
  2. Are faction magics (Graviton, Nephoretti, Igigi) a fourth magic family? (BT open question 14) **?**

---

## 6. Elemental magic

### 6.1 Element sets: three recovered lists (reconciliation PROPOSAL)

| BT original eight (RECOVERED, 2025 Drive files) | D6 "7 core states" | D7 faction grid | Notes |
|---|---|---|---|
| Water | Hydro | Hydro | — |
| Earth | Terra | Terra | — |
| Fire | Pyro | Pyro | — |
| Ice | (inside Hydro: "Water/Ice") | Cryo | D6 merges Ice into Hydro; BT and D7 keep it separate |
| Lightning | Volt | Volt | — |
| Moon | — | Lunar | — |
| Shadow | — | Shadow | — |
| Spirit | Vrill ("Life/Song/Spirit") | Spirit (Vrill) | Whether Spirit and Vrill are the same element is **?** |
| — | Aero (Wind/Void/Pressure) | — | Aero has no counterpart in BT's eight. **?** |
| (candidates: Vril, Graviton, Void) | Void (Gravity/Spacetime) | Void | BT: "must be compared against baseline; do not assume they use the same chain rules" |

- **AUTHOR (BT):** "Clay and Ash aren't elements." They are symbolic forms that inherit one behaviour each. Plasma is a derived form, never a chain element. "The eight elements stay as they are."
- **Open:** whether the canonical element set is BT's eight plus candidates. Aero's fate. Spirit vs Vrill. **?**

### 6.2 Primer and Detonator (RECOVERED, D6–D9)

- **Intent:** "Primer + Detonator = Bonus Effect." Magic is co-created, so the roster becomes a deck-building puzzle: "The rebellion wins not by strength, but by synthesis."
- D9 classifies every hero spell as Primer, Detonator or Support:
  - Trần: Prime Detonator.
  - Thắng: Sustain Anchor.
  - Kiến: Versatile Primer, with an Earth Maiden / Moon Queen dual path.
  - Rongtài: Debuff Primer.
  - Viên: Life Economy.
  - A missing fifth hero, probably Water. **?**
- **Damage anchoring (RECOVERED, D7/D9):** "Primer sets the damage type; Detonator sets the effect type." Combo damage uses the **primer caster's stats**, so a weakened detonator in a hostile biome still triggers a full combo.
- **Displacement anchoring (RECOVERED, D8):** displacement strength uses the **Detonator's Force stat** (STR or WIL) or a fixed value by spell tier.

### 6.3 Combo tables: conflicts with BT (reported, same level)

| Pair (time order) | D6/D7/D8 (RECOVERED, AI-drafted) | BT (AUTHOR) |
|---|---|---|
| Water then Fire | "Steam / Scalding Mist": blind + burn, fog cloud | **Boil** ("fire can't put the water out") |
| Fire then Water | (not distinguished) | **Steam** ("water puts the fire out") |
| Water then Earth | Mud / Quicksand: −50% move, +15% melee crit | (not authored in this order) |
| Earth then Water | D8 "Mudstorm": −30% speed | **Mudstorm** (AUTHOR; BT spec 04) |
| Fire then Earth | Magma: ignore 40% armor, burn 5 s | ? |
| Fire then Lightning | — | **Plasma** |
| Lightning then Fire | — | **Char** (ends the chain) |
| Earth then Lightning | Terra + Volt: Magnetic Pulse (disarm + pull) | **Grounding** |
| Water then Lightning | Electrolytic Shock: arcs to 3 enemies, AGI −4 | Aqua Lightning (RECOVERED; BT says it may continue; hops **?**) |
| Water→Earth→Fire / Earth→Water→Fire | D6: Hydro→Terra→Pyro = **Obsidian Glass** (petrify, 3× stored damage) | Earth→Water→Fire = **Volcanic Eruption** (RECOVERED Drive doc) |
| Vrill + Void | **Discordant Pulse**: resets cooldowns (allies and enemies), heals enemies 20% or deals 10% HP to all (D6 and D7 differ) | not in BT |

- **AUTHOR (BT):** order matters, and opposite orders are evaluated independently. "Fallback from unlisted ordered combination to a reverse-ordered definition … **not** approved as universal commutativity."
- D6 and D7 mostly treat pairs as unordered ("Hydro + Pyro"). **Conflict. ?**

### 6.4 Casting costs and the resource

The recovered docs name **three different costs** for the same act:
- D6: "Hydro spells cost 50% less **Stamina**".
- D7: "cost 1 less **Action Point (AP)**", "+2 AP / +50% **MP**".
- BT calibration: "remaining player HP/**MP**".

PC has **no MP**. Its energy resources are `resource.void` and `resource.vrill`, plus stamina.

**Biome cost matrix (RECOVERED, D7):** Home 1 action point / 100% damage → Yellow 2 / 80% → Red 3 / 60% → Extreme 4 / 40%. Extreme also has a 15% fizzle chance.

**TP = Turn Points (O, FINALIZED 2026-12-15; do not reopen).** TP is the turn-based action economy, independent of HP, MP, stamina, Void, Vrill and every other pool.
- Early combat: 1 TP, enough for a basic attack or a heal.
- Later: 2, 3, 4 TP or more, allowing several actions and combinations. Enemies may also get more TP.
- Group healing and other advanced abilities come later in progression.
- No progression thresholds are hardcoded, and 4 is not a maximum.
- An action may cost TP **and** another resource, e.g. a spell costing TP + MP or a specialised energy pool.
- (Older text in this blueprint that says "action points" means TP.)

**Resource refusal (O, LOCKED 2026-12-15).**
- A voluntary action is refused when **any** required resource is short.
- Every requirement is validated before anything is spent, so a refused action spends nothing.
- External damage, drains and environmental effects are different: they may take a pool to 0 under their authored mechanics.

**Minimum health (O, LOCKED 2026-12-15).** No universal minimum: a 5 HP character can attack. A minimum is authored per ability or condition (`action.<id>.min_health`). HP 0 is death unless an eligible protective mechanic intervenes (M).

**Action costs: open.** Values are found through playtesting on the SheetSmith **Gameplay Test Bench** (§14.1); none is approved yet.

**Open:**
1. What resource spells spend: action points, stamina, MP, Void/Vrill, or a mix per spell? **?**
2. Are action points a per-turn budget (turn-based only) or a resource? Act II real time needs an answer. **?**

### 6.5 Signature perks (RECOVERED, D6/D7)

There are two versions per faction. For example, Pleadian Hydro costs "50% less Stamina" in D6 and "1 less action point, Soaked +1 turn" in D7. Other perks:
- Reptilian life steal 15%;
- Arcturian chain +2 targets, or "Combo Extender: refreshes instead of consumes";
- Giant +2 tile radius;
- Orion +20% turn meter;
- Vale "Universal Catalyst ×2.5, costs 10% HP".

**Open:** which version, and whether "turn meter" implies an ATB-style initiative bar (§9). **?**

### 6.6 Environmental interaction

- **Intent (RECOVERED, D6 §4, D8):** cast onto **terrain**, not only enemies ("Sera casts Hydro Splash on the terrain"). Combos create persistent fields (Lava Field, Mudfield, Steam Zone).
- **AUTHOR (BT spec 01 §3):**
  - Environmental effects live on **base-form world cells** and stay put when enemies move.
  - Entity effects attach to the entity.
  - Pads are not terrain storage.
- **AUTHOR (BT):** first-hit strength under 40% of standard cannot start a chain; 40–80% starts one; 80–100% starts one and **affects terrain**.

### Fields for elemental magic as a whole

- **Needs:**
  - `state.elemental_saturation` (per element, PC §11);
  - `trait.essence_affinity` / `trait.essence_resistance`;
  - resistance per region (BT: "starting base is 5%");
  - `event.elemental_detonation` (PC type 11).
- **Authoring:**
  - element declarations;
  - ordered **reaction declarations** (incoming, existing state → named reaction, effects, chain behaviour, propagation behaviour);
  - spell declarations (BT spec 05 `SpellDefinition`: elements, targeting, impact, propagation, entity effects, environment effects, reaction overrides);
  - affinity and perk declarations.
- **Exists:**
  - BT `chain_mr_sketch.py`: a pure-function chain kernel, 30 + 7 tests, standalone, **not in EngAIn**;
  - BT `chain_zw_bridge.py` (ZW in, results out);
  - `combat3d_mr.DamageEvent.damage_type` is carried but never read (T5).
- **Missing:** every element-aware stage in the live kernel (T5: `op.penetration`, `op.resistance_shred`, `op.damage_conversion` and `op.modifier_stack` not found).

---

## 7. Battletest: ordered chains, propagation, delivery, formations, mastery

The full author-approved rules are in BT `SESSION_HANDOFF_2026-10-20.md` and are not repeated in full here. The mechanics:

| Mechanic | Status | Rule |
|---|---|---|
| **Chain** | AUTHOR | One enemy carries one elemental stack. No fixed hit limit; a chain can span several full-party cycles (configurable maximum, disabled). The "ends after third hit" rule is **superseded** (2026-10-22). |
| Repeat ends chain | AUTHOR | The same element twice in a row ends the chain; the repeat does normal damage. |
| **Chain damage** | AUTHOR | Each hit = standard + element modifier. Bonus is a seeded random roll as a % of the spell's standard damage: 2nd hit +2–4%, 3rd hit +3–5%. **Replacement, not stacking:** the outgoing element deals its remaining ongoing damage × (1 + its %) as a final infliction, then the incoming element replaces it. Pairs with no authored reaction still replace. |
| Element power | AUTHOR | Fire = Ice > Earth > Water. Water has less ongoing damage than Fire. Ice: rare but high crits. Earth: frequent but low crits. Lightning: random per jump, no ongoing damage. Personal spells are stronger than common ones. |
| **Propagation** | AUTHOR | Lightning jumping is a **separate system**; jumps are not chain hits. Fire on the target turns it into Plasma, which continues. Earth, Clay, Ash and Shadow stop it, and the stopper still takes the hit. Stopping the path ≠ ending that enemy's chain. |
| **Delivery patterns** | AUTHOR | Single / Double / Triple / (Quad) / Mortar AoE. One hit per enemy per attack; every hit is full. Directional pads pick follow-up targets, with fallback to the other side. No jump range for Double/Triple/Quad. Mortar is the proximity attack (radius **?**). |
| **Formation / presentation** | AUTHOR | FF-style: four party members stacked on one side. An attacker runs to the target, then **Stay** (defence vs that enemy, rear exposed) or **Return** (lowered guard while turning back). |
| **Pads** | AUTHOR | Six platform types with labels 1, 2–3, 4–7, 8–13, 14–21, 22–31. Addressed as (battle, enemy instance, label). One authored orientation (top-down, enemy faces the player); the layout rotates with the enemy. |
| **Combo locks** | AUTHOR | Two-character pad locks: Type 4 `{8,13}`, `{10,11}`; Type 5 `{14,21}`, `{15,16}`, `{17,18}`, `{19,20}`. Triples need learning. Advanced triples: 8+13+9, 8+13+12, 10+11+9, 10+11+12. Type 6 pairs are **?** (only proposed). |
| **Obstruction** | AUTHOR | Shared pads cause a very high chance of combo failure, not disqualification. "Cannot attempt" ≠ "attempted and failed". Rate **?** |
| **Combination mastery** | AUTHOR intent | Using combos improves them. Separate qualifying conditions exist for combos and for triples. Not tied to elemental chain mastery. Thresholds **?** |
| **Randomness** | AUTHOR | Seeded, with a roll trail for replay. Research keeps one RNG stream per subsystem. |
| Cleansing | AUTHOR | Option A: removes conditions from friend or foe; healing is separate. |
| Vale | AUTHOR | Modifiers and buffers, not direct combat. Never advances chains. Implemented after the other magic. |

**Battlefield model conflict (reported, same level):**
- D5–D8 describe a **tile grid** ("push 2 tiles", "+2 tile radius", "sucks all enemies into one tile").
- BT describes **pads around enemies plus a base-form world grid** under them.
- Reading (PROPOSAL): the D8 tile language maps onto BT's base-form grid for terrain and displacement, while targeting and combos use pads. **?**

### 7.1 Displacement (RECOVERED, D8)

There are three pillars:
- **Forced Relocation:** push, pull, swap and banish.
- **Terrain Geometry:** walls with HP, hazards, impassable chasms.
- **Zone Kinetics:** currents, vortexes, tremor.

Two specific rules:
- **Collision:** a pushed unit hitting a wall, another unit or an obstacle takes 10% of its max HP.
- **Ledge:** instant death or massive fall damage. See §3.1, open item 2.

BT does not cover displacement. Mapping it onto pads or base forms is **?**

### Fields for battletest as a whole

- **Exists:** BT sketches (standalone). Engine: `combat3d_mr` (single-stage subtract), no turns, no pads.
- **Missing:** turn advancement, statuses, RNG streams, pad topology, propagation kernel. This is BT's own build order, steps 2–5.
- **Open:**
  - the 14 open questions in the BT handoff;
  - the 18 in BT spec `07_OPEN_DECISIONS_AND_PROVENANCE.md`, including encounter timing (#17), the randomizer (#9) and physical combat surfaces (#13).

---

## 8. Character mechanics

| Element | Status | Detail |
|---|---|---|
| Attributes | **LOCKED** | STR, AGI, CON, PER, INT, WIL, END. Conventional meanings bind but are not exclusive. Historical names keep their provenance. An extensible registry allows specialized additions. |
| Scale | RECOVERED (D5) | 1–20, baseline 10 before modifiers. Home biome gives +2/+3 to two stats. |
| Value layers | PC §8.1 | base / effective / max_capacity / current |
| Resources | PC §9 + LOCKED | HP, **STAM**, Void, Vrill; conditionally blood volume and barrier. Each has base_capacity, effective_max, current, reserved, available, expenditure_rate and recovery_rate. |
| Derived | PC §10 | vitality, effective_weight, encumbrance, total_armor, total_barrier, total_resistance, effective stamina/void/vrill recovery. **All formulas deferred.** |
| Progression | PC §19 | innate / learned / unlocked / evolving, with trigger rules. |
| Narrative progression | **LOCKED** | Chapter count never sets XP, encounter count, playtime or level by fixed conversion. No duration estimates from manuscript length. |
| Initialization | PC §20 | initial_base, allowed_range, chapter_override. **Values: ?** (deferred to Task 6, which has not set them) |

Recovered attribute meanings (D5), which differ from PC wording only in emphasis:

| Attribute | D5 meaning |
|---|---|
| STR | melee damage, carry, knockback resistance |
| AGI | dodge, move speed, attack speed, stealth |
| CON | max HP, stamina pool, poison/disease resistance |
| PER | detection, **crit chance**, **initiative** |
| INT | tech, hacking, energy-weapon accuracy |
| WIL | Vrill/magic/psychic resistance, panic resistance |
| END | (absent from D5) |

- **Authoring:** profile declarations in Sheetsmith. The four Ob-Scene layouts exist: Character, Element, Environment, Item. Template is separate from instance.
- **Exists:** PC contract and Sheetsmith layouts (authoring surface). Runtime holds only health/max_health (`combat3d_mr`).
- **Missing:** every attribute in the runtime (T5 G1: 0 verified / 3 partial / 19 missing); effective-value recalculation.
- **Open:**
  1. Do PER-based crit and initiative stand (D5)? **?**
  2. Level/XP model, since narrative progression is locked away as a source. **?**
  3. Attribute caps above 20. **?**

---

## 9. Combat progression and time

**LOCKED (M):**
- **Act I** is turn-based only.
- **Act II** offers both modes, unlocked by entering Act II, with no milestone.
- **Act III** stays open until playable content allows a pacing evaluation. Do not assume turn-based lasts all game.
- Mode availability is configurable per Act without changing operators, character state, resources, effects or simulation authority.
- Real-time is deferred.
- Core mechanics are mode-independent: chains, ordered reactions, Lightning, delivery, positioning, combination mastery, damage and resistance. Only scheduling, controls and mode-specific execution differ.
- **There is no universal turn-to-seconds conversion.**

**Owner context (O):** the owner's earlier idea was real-time as an achievement later in the game ("turn-based gets boring once controls are learned"). The memo replaced it with "unlocked by entering Act II".

**Time units found in the recovered docs:**

| Unit | Examples |
|---|---|
| per turn | most D5–D9 values |
| seconds | D6 "burn over 5 seconds", D5 "attack speed" |
| per 10 minutes | D5 mission example |
| per hour | D5 world map, Biome-Seed Injector |
| per day | D5 upkeep |
| months | D4 acclimatization |

Each mechanic must declare its own unit; nothing is converted implicitly.

- **Exists:**
  - Engionality effects declare `unit: "seconds" | "turns"` (`tier2/engionality/controlroom/effects.py`). Turn-unit effects are driven by `EnginalityHostLoop.queue_turns` and `turns_advanced` (`host_loop.py`, `runtime_loop.py`).
  - Game time is `world.time += dt` (opt-in `--engionality-clock`, 2026-12-13).
- **Missing:** turn order and initiative; party-cycle counting (BT `party_cycle_sketch.py` is a sketch); per-Act mode configuration; world-map time.
- **Open:**
  1. Initiative model. D5 says PER drives initiative; D6 mentions a "turn meter" (ATB-like); BT has full-party cycles; BT open item #17 covers encounter timing. **?**
  2. What one real-time "turn" means for turn-unit effects in Act II. It is not a conversion, so each effect would need a real-time declaration. **?**
  3. ZON4D temporal authority versus the tick. This is an open owner decision from the clock audit (`~/Downloads/CLOCK_AND_ZON4D_AUDIT_2026-12-14.md`). **?**

---

## 10. Effects and conditions

**LOCKED (M), effect lifecycle:**
- Persistence is the **default**. An effect expires, converts or is removed only when it explicitly permits that.
- Every effect declares its behaviour for:
  - scene transition;
  - battle completion;
  - natural expiry;
  - lingering conversion;
  - treatment, rest and cleansing;
  - persistent or conditional removal.
- The owner's "1–2 s left can drop off at scene change" and "1–2 turns left becomes one lingering effect" are **per-effect permissions, not blanket rules**.
- **Scene transitions and battle completion must not give an unintended escape from harmful effects.**

**LOCKED (M), curse and persistent removal:** a required category with a declaration schema covering:
- eligibility;
- authorized agents and abilities;
- items, resources and sacrifices;
- location and environment;
- quest, relationship and narrative prerequisites;
- conditional, probabilistic or guaranteed removal;
- partial suppression vs permanent removal;
- success and failure consequences.

**Town treatment** removes eligible ordinary lingering effects. It does not bypass specialized removal conditions. The owner's words: "a town can remove any lingering unless it's a curse or likeness". What "likeness" refers to is **?** It may be a transcription of a word not yet identified.

**Effect declaration (PROPOSAL; the fields come from M, the shape extends the existing Engionality effect):**

```text
effect.<id>:
  unit: seconds | turns | <world-map unit>     # existing Engionality field
  every: <n>                                    # existing
  changes: [{path, amount, min, max}]           # existing
  remaining: <n> | null                         # existing; null = until removed
  on_scene_transition: persist | expire_if_remaining_below(<n>) | convert(<effect>)   # NEW (M)
  on_battle_end: persist | expire | convert_to_lingering(<effect>)                    # NEW (M)
  removal: {treatment: [...], rest: ?, cleanse: [...], town: eligible | not_eligible, curse_schema: <ref>?}  # NEW (M)
  stacking: ?                                    # BT open #4 (replace / additive / max / independent)
  provenance: {...}                              # PC §21
```

- **Recovered effects to author against the schema:**
  - Soaked, Burn, Slow, Stun, Freeze, Brittle, Blind, Confusion, Banish (removed from the board X turns), Petrify;
  - Restorative Pool, Phoenix's Grace;
  - the biome drains (§4.3);
  - Vrill Burn (§4.6).
- **Exists (DEMONSTRATED):** Engionality effects are data, not code:
  - `remaining: None` persists until something removes it (**already the locked default**);
  - ending early is an ordinary delete delta (a bandage stops bleeding);
  - invalid or missing targets are reported and skipped, never treated as 0;
  - a `placeholder` field reports every firing as PLACEHOLDER.
- **Missing:**
  - **Scene persistence.** `SceneManager` activation calls `combat.reset()` and re-reads health from the scene document. That is the opposite of LOCKED persistence and an unintended escape. Fixing it is an engine task, not authoring.
  - No battle-end hook, no town or treatment hooks, no stacking rule, no curse schema.
- **Open:** stacking (BT #4), consumption on trigger (BT #5), "likeness". **?**

---

## 11. JEV

**Status: ? (never researched; owner, 2026-12-14).** No file, folder or session note named JEV exists in the EngAIn repo, the Ob-Scene folder, Downloads, Documents, EngAIn_Recovery or Claude's session memory (searched 2026-12-14). The owner confirms there was never any research on it, so there is nothing to recover.

- **LOCKED (M):** audit JEV before proposing any new decision or probability subsystem. Preserve deterministic replay, AP governance and simulation ownership.
- **Needed from the owner:** what JEV stands for and where it lives (repo, chat export, Drive).

| Field | Value |
|---|---|
| Existing capabilities | ? |
| Potential gameplay applications | ? (the memo puts it beside Perchance under "decision or probability subsystems") |
| Unanswered questions | everything until located |

---

## 12. Perchance

**Status: ? (prior research was about quest integration and was not saved; owner, 2026-12-14).** That research asked whether Perchance was worth pursuing for **quest integration**. The verdict was "an option, but questionable", and the owner suspects it asked the wrong questions. Quest integration is a separate topic for a later day. A disk search found only an unrelated manuscript filename ("22 and 23perchance.md", a Book 4 draft).

**What "randomness" means here: two different jobs (PROPOSAL framing)**

| Job | Examples | Who must own it | Is Perchance a fit? |
|---|---|---|---|
| **Rolling:** a chance that changes game state | hit/miss, pad landing, obstruction, loot drop, Discordant Pulse | the engine: seeded per-subsystem stream, roll trail, replayable (BT AUTHOR; AGENTS.md determinism) | **No.** It runs outside the engine and its rolls can't be replayed or governed. A weighted roll is a few lines of engine code anyway. |
| **Authoring variety:** content tables a writer fills in | names, item descriptions, loot-table contents, encounter mixes, flavour lines, rumour/quest hooks | the author writes it; the engine only picks from it with its own seeded roll | **Possibly.** This is the one real value: a readable list syntax a non-programmer can write. |

There are three ways Perchance could be used:
- **A: design-time tool.** Generate in Perchance, review, freeze into data files. Fits the authority model.
- **B: Perchance-style syntax as our authoring format,** resolved by the engine with seeded RNG. Depends on the syntax being stable and documented.
- **C: live runtime calls to perchance.org.** Ruled out **for rolls** (an external dependency with no determinism). For *proposals* that are validated and then recorded, see §12.1.

### 12.1 The original question: bounded quest proposals (owner, recovered 2026-12-14; parked)

**Owner's idea.** Give a generator a small, relevant subset of the world, for example a quest NPC, a blacksmith in Town A and a tailor in Town B, plus their relationships. It proposes a quest tagged with mechanics (delivery, travel, crafting, trade, relationship, reward).
- Lexicon resolves the entities and tags.
- AP validates the mechanics.
- World state checks feasibility.
- Canon locks protect the narrative spine.
- An accepted quest gets a stable id and is recorded for that playthrough.

Another playthrough with the same three characters can produce a different circumstance: a missing shipment, a commission, a dispute, an escort or a shortage. **Author the mechanics, the world and the spine once; replayability comes from the combinations.**

**Why this stays deterministic (PROPOSAL).** The generator is a *proposer*, like any AI actor:
- Replay reads the **recorded accepted quest**; it never regenerates it.
- Rejected proposals go to Intent Shadow.

So the seeded-roll rule (§12, "Rolling") is not broken.

**New blueprint requirement (owner).** Mechanics must be executable **and** discoverable, referenceable and composable by an external generator. That means a published, closed list of capabilities a proposal may request.

**What already exists (DEMONSTRATED in code, wiring not verified).** `tier2/godotsim/kernels/quest3d_mr.py` (832 lines; pure kernel, "NO randomness") already defines a closed quest vocabulary:

| Proposal tag | Existing kernel building block | Gap |
|---|---|---|
| delivery | objective conditions `has_item` (recipient) + `at_location` | none at the declaration level |
| travel | `at_location` | locations must be registered ids |
| reward | rewards `grant_item`, `set_flag`, `modify_stat`, `activate_quest` | no reward budget or limit |
| deadline | `tick_deadline` | ticks vs turns (§9) |
| chain | `quest_complete`, `activate_quest` | none |
| crafting | **missing**: no crafting system | ? |
| trade | **missing**: no exchange condition | ? |
| relationship | **missing**: no relationship condition or delta | ? |

Only three files reference `quest3d` by name: the kernel, the tier1 compatibility shim and `tier1/engainos/bridgeroom/quest3d_integration.py`. I didn't trace whether the runtime calls the integration under another name.

**Where Perchance fits.** The proposer is the replaceable part. The validator (Lexicon tag registry, AP quest rules, a feasibility check) has to be built whichever proposer is chosen, and that's where most of the work is. There are three candidate proposers:
- **Perchance lists:** quest archetypes × slots filled from the subset. Predictable, writer-authored, limited variety.
- **Perchance's AI-text plugin:** more variety, but it's an external LLM.
- **A local model or Claude** given the same subset and the same tag list.

**The question to research.** "For bounded quest proposal (3–5 entities plus relationships in, a tagged quest using a closed capability list out, then validated before acceptance), compare Perchance lists, Perchance's AI plugin, a local LLM and a hand-authored archetype table. Rank them on: staying inside the closed tag list, variety across playthroughs, offline use, cost, and how often proposals would fail validation."

### 12.2 Owner's research reports (found 2026-12-14, in `~/Downloads`)

These are AI deep-research outputs. Their citations are web and Reddit sources, and Claude has **not** verified the claims.

| Id | File | Subject |
|---|---|---|
| P1 | `PERCHANCE_ORIGINAL_GODOT_INTEGRATION_RESEARCH.md` | Godot ↔ Perchance over HTTP: no API, a CORS proxy, a Puppeteer scraper |
| P2 | `PERCHANCE_RUNTIME_INTEGRATION_RESEARCH.md` | Engine internals; embedding options (CEF, QuickJS, JavaScriptBridge, native rewrite); determinism; licensing |
| P3 | `PERCHANCE_AI_NARRATIVE_RESEARCH.md` | What is behind `ai-text-plugin` and how to reproduce it elsewhere (written for "Onceaponatime"/Hermes) |
| P4 | `GENERATIVE_CONTROL_PLANE_V1_RESEARCH.md` | Whole-pipeline quest generation: orchestrator, quest schema, dependency graph, human review, `.tscn` writer |

**What the reports say Perchance is**
- **The list engine** (weights `^n`, conditions `^[...]`, nested lists, `consumableList`) runs entirely in the browser. Bracketed expressions are raw JavaScript.
- It modifies built-in JavaScript types, so it needs its own sandbox.
- It uses unseeded `Math.random()` by default (P2).
- The author reportedly allows commercial reuse of the engine. Community generators are their authors' copyright (P2).
- A Rust reimplementation, `philpax/perchance-interpreter`, has integer seeding but handles only the declarative subset (P2).
- **The AI plugin** is a hosted Llama-family model:
  - roughly a 6k-token context;
  - a hidden style preamble;
  - `startWith` and `stopSequences` options;
  - temperature around 0.8 (P3, community-sourced).
- It is disabled offline and in embeds (P1). It has no SLA, and some of the hosted models carry non-commercial licenses (P2).
- **There is no official API.** Every live route is a headless-browser scraper or proxy (P1, P2).

**The reports reach the same conclusion from different directions (PROPOSAL reading)**
- P2's own end state is **Phase 3: rebuild the list grammar natively** with a seedable RNG.
- P3 shows the AI plugin's quality comes from its **prompt wrapper and sampling settings**, which can be reproduced with any open model.
- P4 drops Perchance for schema-enforced output with a validator.
- **So Perchance does nothing EngAIn would otherwise lack.** Its list syntax is the template engine of the Perchance-lists proposer (§12.1); its AI plugin is one LLM among the candidates. Its real value is as a **free prototyping sandbox** for trying quest templates and prompt styles before building anything.

**Ideas from the reports worth keeping, whatever the proposer (PROPOSAL)**

| Idea | Source | EngAIn fit |
|---|---|---|
| **Constraint-first:** generate and validate the quest *structure* (dependencies solvable, no loops) before any prose | P4 §2.2 | `quest3d_mr` already models preconditions and `quest_complete` chains; a solvability check would be new |
| **Two stages:** a structured model writes the state delta (JSON, low temperature); a prose model writes only from the approved delta | P3 | Matches AP as the gate: only stage 1 output can change state; prose can't corrupt it |
| **Recording a proposer's provenance** (requested vs actual model, request id, cost) | P3 | Fits Intent Shadow and actor records |
| **Repair over reroll**, with human review only on flagged failures | P4 §1.2, §4.3 | Fits owner-as-authority |
| **Reference checks:** every generated id must resolve | P4 §4.1 | This is the Lexicon's job |
| **Stubbed seeding** (`Math.random` override, Mulberry32/PCG32) if Perchance is ever embedded | P2 | Needed for replay |

**Where the reports conflict with EngAIn rules**
- P4 writes quest logic straight into Godot `.tscn`/`.tres`. In EngAIn, the Python runtime owns quest state (`quest3d_mr`) and Godot only renders, so generated quests go to the runtime, not into scenes.
- P4 has its own quest schema (MQDS). EngAIn already has one in the `quest3d_mr` dataclasses, so extend that rather than adding a second.
- P4's success target is "zero manual correction". Here, canon authority stays with the owner (AGENTS.md; canon locks).
- P1/P2 live calls to perchance.org: an outside dependency and not replayable. Rejected for gameplay; the same as §12 option C.
- P4's "PRIME MechAnimation" stage: ? It may **not** be the owner's Mechanimation tool, which sits next to Trixel 3.2d on the asset side (owner 2026-12-15). Either way, animation is asset-side and never carries quest or gameplay logic. P4's "Text Rewriter" stage: ?

### 12.3 Constraints and notes

- **LOCKED (M):** audit before proposing new probability subsystems.
- **General knowledge (not project evidence):** Perchance (perchance.org) is a platform for random text generators built from weighted lists, nested list references and inline choice syntax.
- **Plausible gameplay roles (PROPOSAL):** weighted loot and encounter tables, procedural naming, spell-landing pad selection (BT: "impact choice may be randomized within permitted pads"), obstruction rolls, and Discordant Pulse-style gambles.
- **Constraint:** any generator must run on a **seeded, per-subsystem stream** with a roll trail (BT AUTHOR; BT research "keep").
- **Missing:** nothing to recover. Research prompt 8 (§15.2) is the next step, when the owner wants it.

---

## 13. Mathematical operators

These are the reusable calculations that connect authored content to gameplay. Registry `op.*` (PC type 9), with T5 evidence and AR references:

| Operator | Purpose | EngAIn today (T5) | AR v0.3.3 |
|---|---|---|---|
| `op.compare`, `op.threshold_eval` | conditions, thresholds | partial: AP `_eval_predicate`, combat low-health 25%, WorldField bands; **no hysteresis** | `op.threshold_eval` |
| `op.consume`, `op.recover` | spend and restore pools | partial: HP floor-subtract (heal-past-max defect), AP `change_stat` uncapped | `op.consume`, `op.recover`, `op.restore` |
| `op.reserve` / release | capacity locks (PC §9.2) | **missing** (AP `reserved_resources` is write arbitration, not this) | `op.reserve`, `op.release` |
| `op.accumulate`, `op.decay` | build-up and fade | partial (behavior, WorldField) | — |
| `op.transition` | state changes (alive→dead) | partial (combat, quests) | — |
| `op.derive` | derived values | partial (perception, resonance, biome classify) | `op.evaluate_attribute`, `op.recalculate`, `op.invalidate_dependencies` |
| `op.damage_pipeline` | staged damage | partial: one stage only | `op.apply_damage` (refuses damage above the amount available) |
| `op.modifier_stack` | buffs, debuffs, gear, biome modifiers | **missing** | `op.apply_modifier`, `op.remove_modifier` |
| `op.penetration`, `op.resistance_shred`, `op.damage_conversion`, `op.damage_variance`, `op.suppression`, `op.damage_redistribution` | damage stages | **missing** | — |

**Recovered formulas, available to bind (none owner-approved unless tagged):**

| Formula | Source | Status |
|---|---|---|
| Chain hit bonus: roll in [2,4]% (2nd hit) or [3,5]% (3rd+) × spell standard damage, seeded by (seed, hit id) | BT | AUTHOR (3rd+ band for hits 4+ is PROVISIONAL) |
| Final infliction = outgoing remaining ongoing × (1 + outgoing %); Water +1%, Fire +2%, others +0% | BT | AUTHOR (+0% for others is PROVISIONAL) |
| Chain start: strength < 40% none; 40–80% starts; 80–100% starts + terrain | BT | AUTHOR; band edges **?** (BT open 7) |
| Base resistance 5%, inherited by planet/region | BT | AUTHOR; scope **?** (BT open 8) |
| Penetration 100 / 60 / 20 / 5 by facing; 90% middle pads | BT spec 01 | test settings only |
| Enemy HP > measured cumulative party damage over target rounds | BT spec 06 | AUTHOR intent (method, not number) |
| Attribute baseline 10 on 1–20; biome tiers −1/−3/−5 | D5 | RECOVERED |
| Hostile drain −5% max HP per turn; collision 10% max HP | D5, D8 | RECOVERED |
| Biome spell cost 1/2/3/4 and damage 100/80/60/40%; 15% fizzle at Extreme | D7 | RECOVERED |
| Void amplify ×2.5 at 10% HP cost | D6/D7 | RECOVERED |
| Combo damage from primer caster's stats; displacement from detonator's Force | D7/D8 | RECOVERED; relation to BT's replacement model **?** |

**Authoring requirement (memo acceptance test, parked):** abilities, items, characters, species and encounters can be authored **without new kernel code**. Operators are therefore engine primitives that authored declarations reference by id. Content never carries code.

- **Not yet read:** MAP (DeepSeek's 70 KB dependency mapping) is the most likely place for proposed formula bindings. It needs to be read before §13 grows. **?**

---

## 14. Engine integration

Authored mechanics connect to existing EngAIn systems **without replacing their authority** (M; AGENTS.md):

| Authored concept | Connects to | Authority stays with | State today |
|---|---|---|---|
| Entity profiles (attributes, resources, traits) | Sheetsmith/Codex authoring → scene docs → runtime snapshot | runtime snapshot (`EngAInRuntime.snapshot`) | only health in runtime |
| Damage, death | `tier2/godotsim/kernels/combat3d_mr.py` | Combat3D kernel | DEMONSTRATED, single stage |
| Permission (can this action happen) | AP rules (`rule_actor_must_be_alive`, `rule_action_resources`, `rule_testbench_requires_operator`, `rule_cannot_attack_self`; `rule_attacker_min_health` removed 2026-12-15) | AP / runtime gateway | live; declarative rules folder empty |
| Math (what happens) | registry operators (§13) | kernels | mostly missing; **keep math separate from permission** (GPT direction, 2026-12-14) |
| Effects, DoT, regen | Engionality `effects.py` | Engionality clock | DEMONSTRATED; lifecycle fields missing (§10) |
| Turns | `queue_turns` / `turns_advanced` | Engionality host loop | exists; no initiative |
| Time | `world.time += dt` | Engionality (opt-in) | ZON4D question open (§9) |
| Rejected or abandoned actions | Intent Shadow (Governance lane logs refusals) | EngAInOS | exists |
| Scene entry | signed `POST /scene/activate`; canon-lock guard | SceneManager | live; **resets combat state, which conflicts with §10** |
| IDs | Lexicon (first-appearance, append-only) | Lexicon / EngAInOS mints | live |
| Spell and chain definitions | ZW (BT `chain_zw_bridge.py` proves a ZW-in path) | ZW defines, AP authorizes, Combat3D resolves (BT spec 05) | sketch, outside repo |
| Presentation | Godot (the selector app, BT `godot_demo`) | none: renders only | BT demo is playback, not authority |

**Rules carried from BT spec 05 (PROPOSAL there; consistent with AGENTS.md):**
- Select the reaction **before** applying the triggering spell, with no double resolution.
- Update entity and base-form state atomically.
- Emit an event trail for every hit, path, reaction and fizzle.
- Presentation never recalculates outcomes.
- No Burdens-specific names in universal runtime rules. EngAIn stays manuscript- and engine-agnostic.

---

### 14.1 Gameplay Test Bench (built 2026-12-15; owner request)

SheetSmith is where values are authored; the runtime calculates and executes.

| Part | Where |
|---|---|
| Layout and template | `unified-codex-prototype`: `tools/sheetsmith/build_layouts.py` → `Ob-Scene Test Bench` |
| Notes (one configuration each) | `codex_vault/Test Bench/` (example: `PLACEHOLDER mechanics check`) |
| Note ↔ configuration CLI | `integration/engain/testbench.py`: check, compile, compare, original, reset, load, clear |
| Ids, validation, resolution | EngAIn `tier1/engainos/aproom/gameplay_balance.py`, `gameplay/REGISTRY_V0.json` |
| Approved values (empty) | `tier1/engainos/aproom/gameplay/PRODUCTION_BALANCE_V0.json`; owner-edited only |
| Applied at | the next tick boundary (`EngAInRuntime._execute_command`), via the gateway; Tier 2+ only |
| Result record | snapshot events plus `.engain_logs/testbench_results.log`, each stamped with config id + content revision |

- **Parameters now:** `tp.capacity`, `action.<a>.tp_cost`, `action.<a>.cost.<resource>`, `action.<a>.min_health`, `<resource>.recovery_per_turn`, `<resource>.drain_per_turn`.
- **Scopes, most specific first:** character, encounter, side (player/enemy), global.
- **Commands:** `turn/advance` refills TP and applies recovery/drain.
- **Proposed ids, not in registry B:** `resource.tp`, `resource.mp`, `action.basic_attack`, `action.heal`.
- **Open:**
  - there is no heal command yet;
  - there is no turn order yet (`turn/advance` steps every combatant at once);
  - "encounter" is the active scene until an encounter object exists;
  - the actor's tier is self-declared in the request (a known governance gap).
- **Next categories** as this blueprint fixes their parameters: elemental reactions (§6), biome (§4), physiology (§3), effects (§10), progression (§9).

### 14.2 Gameplay arena (built 2026-12-15; owner request)

One permanent test encounter where every mechanic can be tried in play. Godot presents it, EngAIn governs and executes, and the Test Bench (§14.1) supplies the values.

| Part | Where |
|---|---|
| Arena window | EngAIn Godot app `engain-chapter-selector`: `res://arena/arena.tscn` (`arena/arena.gd`) |
| Scene document and launcher | `unified-codex-prototype`: `integration/engain/arena.py` (build, run) |
| Roster | `integration/engain/arena_roster.json`: Geralt (Codex profile) and two enemies; every number is a PLACEHOLDER |
| End-to-end check | selector `tests/arena_check.py`: real runtime, signed activation, gateway, Test Bench (10 checks) |

- **Now:**
  - flat floor with collision;
  - Geralt moves; positions are local only;
  - two enemies (`arena.enemy.a`, `arena.enemy.b`);
  - HP, STAM, MP and TP shown from the snapshot;
  - basic attack, end turn (`turn/advance`), and reset encounter (signed re-activation, then the first turn);
  - act as any character, so enemy TP can be tested by hand.
- **Not yet:**
  - attack damage is the roster's placeholder, sent with the request; EngAIn does not resolve damage from a balance value yet;
  - enemies have no AI;
  - there is no range or line of sight, because EngAIn does not receive positions;
  - there is no heal button, because there is no heal command (§14.1).
- **Grows with this blueprint:** each new mechanic gets a way to try it here when its runtime command exists: elemental chains, displacement, environment effects, genome attributes, biome adaptation, healing.

## 15. Research register

### 15.1 Missing evidence and recovery (owner or archive, not research)

| # | Item | Where it might be |
|---|---|---|
| R1 | JEV: what it is (never researched) | owner |
| R2 | ~~Earlier Perchance research~~: closed. It was about quest integration and wasn't saved (owner 2026-12-14). | — |
| R3 | Pad-layout drawings (local position of each pad, six types) | owner's original drawings and screenshots (BT spec 01) |
| R4 | The fifth hero's spell file (probably Water) | D9 §3: "I have one for the other guy but I can't find it" |
| R5 | Original Drive spell files beyond the BT manifest; `vale magic.txt`, `magic tree*.txt`, `character effects.txt` | `building_the_world/`, Drive |
| R6 | Read MAP (DeepSeek dependency mapping) into §13 | `~/Documents/sim elements/` |
| R7 | A "Lifeology" source, if one exists | owner |
| R8 | What "likeness" means in town removal | owner |

### 15.2 Deep research prompts (run only where R-items do not already answer them)

1. **Biome stress precedents.** "Survey how tactical and survival games model environment-driven stat penalties and resource drains (for example Into the Breach, XCOM 2, Frostpunk, Oxygen Not Included, Battle Brothers, Phoenix Point). For each: tier structure, whether penalties hit attributes or derived values, drain units (per turn, per hour), and how gear mitigates. Identify designs that avoid instant-death biome rules while keeping risk meaningful. Output a comparison table and three candidate tier models for a 1–20 attribute scale, baseline 10."
2. **Dual-mode combat (turn ↔ real time) on one rule set.** "How have games offered both turn-based and real-time-with-pause modes over identical mechanics (Pillars of Eternity II turn-based mode, Pathfinder: Wrath of the Righteous, Baldur's Gate 3 turn-based/real-time exploration)? What had to change: effect durations, initiative, action economy, AI? Report what broke, how durations were re-expressed without a fixed conversion, and lessons for per-Act mode availability."
3. **Ordered elemental reactions.** "Compare order-dependent elemental systems (Divinity: Original Sin 2 surfaces, Magicka, Genshin, Noita) on whether A→B ≠ B→A, environmental persistence, and propagation separate from status. BT has already rejected Genshin gauge theory, so focus on ordered replacement models and terrain-cell storage."
4. **Stamina/HP derivation on a 1–20 scale with two contributing attributes.** "Collect formulas where one attribute sets pool size and another sets regeneration or consumption (CON/END splits) in tabletop and CRPG systems. Report linear vs diminishing curves and the effect on early vs late balance."
5. **Deterministic RNG streams and replay** (complements BT research). "Best practice for per-subsystem seeded RNG in deterministic turn-based simulation with save/load and replay, including fixed-point arithmetic and stream stability when content changes."
6. **Curse and persistent-condition removal design.** "How do RPGs structure multi-condition curse removal (quests, locations, sacrifices, partial suppression)? Extract a declaration schema and compare it with the memo's curse fields."
7. **Displacement in grid tactics.** "Push, pull and collision damage rules (Into the Breach, Fell Seal, Tactics Ogre). How instant-kill hazards are balanced against HP-based death rules."
8. **Perchance as an authoring format (not a dice roller).** "Perchance (perchance.org) lets writers build random text generators from weighted, nested lists. I am designing a deterministic turn-based game engine in which every random roll must come from the engine's own seeded RNG and be replayable. I do NOT want Perchance to make rolls at runtime. I want to know whether its list syntax is worth adopting as the format writers use for content tables (names, item descriptions, loot-table contents, encounter mixes, flavour lines), with my engine doing the picking. Answer: (1) Is the syntax formally documented and stable? Is there an open-source or exportable engine, and what are its license and the license of generated output? (2) List its features (weights, nested references, inline choices, variables, conditionals, consumable/no-repeat lists, plugins) and mark which need hidden runtime state or JavaScript. (3) Can generators be exported and run offline? (4) Compare it with Tracery, Ink, Yarn Spinner and plain YAML/JSON weighted tables for writer-friendliness, determinism under a supplied seed, and effort to implement a resolver in Python. (5) Recommend: adopt the syntax, adopt a subset, use only as an offline brainstorming tool, or drop it. Quest generation is out of scope."

---

## 16. Parked blueprint questions (M, not answered here)

1. Does the reconciliation matrix stay a standalone deliverable or become the evidence layer of this blueprint? (This draft treats the per-section conflict notes as a first evidence layer.)
2. Are labelled illustrative example declarations allowed? (This draft includes one shape, the effect declaration in §10, marked PROPOSAL.)
3. Should the acceptance-test coverage extend to environmental hazards and biomes? (§4 assumes yes.)
4. Should character and species profile authoring be defined here or deferred to PC v1.2? (This draft defers to PC and only lists gaps.)
5. Schema versioning and compatibility rules for authored content. **?**

Also parked: the scope of **relationships**, **triggers**, **constraints** and **execution requirements** as blueprint terms.

---

## 17. Change log

| Date | Change |
|---|---|
| 2026-12-15 | v0.1.4: §6 TP finalized, resource refusal and minimum-health decisions locked; §14.1 Gameplay Test Bench added. |
| 2026-12-15 | v0.1.5: §14.2 Gameplay arena added. |
| 2026-12-14 | v0.1.3: §12.2 adds the owner's four research reports (P1–P4): their findings, what to keep and the conflicts. Verdict (PROPOSAL): Perchance is a prototyping sandbox, not a dependency. |
| 2026-12-14 | v0.1.2: §12.1 recovers the owner's original quest-proposal question; maps tags to the existing `quest3d_mr` vocabulary; adds the discoverable/composable requirement. |
| 2026-12-14 | v0.1.1: §11 and §12 updated from the owner (JEV never researched; the Perchance research was about quest integration, unsaved). Rolling vs authoring split added. R2 closed. Prompt 8 rewritten. |
| 2026-12-14 | v0.1 first assembly. Sources read: M, D1–D9 in full; BT handoff and spec 00–07 (03/05/06 in full, the others in part); PC v1.0 §1–§20 and §26 in part; T5 reuse/gaps and math functions; engine files cited inline. Not read: MAP, BT `elemental_reaction_matrix_v0.1.md`, BT research PDFs, the 49 BT spell files. |
