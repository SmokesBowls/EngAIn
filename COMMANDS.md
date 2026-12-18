EngAIn — Chapter extraction

Effect: Runs the December 2025 Mettaext pipeline on one chapter, chosen through
the Tier 1 catalog. If that chapter (same text) already has a receipt.json,
nothing runs: it prints the existing receipt and changes nothing. Otherwise it
writes candidate output and receipt.json to
tier3/mettaext/stageroom/output/narrative_to_game/catalog/<book>/<chapter>/<sha12>/
(new files show up in git as untracked). Doesn't touch the vault, 8765 or 8080.


Stageroom — test a real regeneration without touching the repo
Working directory:

cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn
//

PYTHONPATH=. python3 -m tier1.engainos.tools.run_chapter_extraction --catalog-id "book_16_fragmented_beginning/086_sanctuary_to_storm.md" --stageroom /tmp/stageroom_test
//

Effect: Runs the full pipeline into /tmp/stageroom_test instead of the repo.
Compare against the committed folder with:
diff -r /tmp/stageroom_test/output/narrative_to_game/catalog tier3/mettaext/stageroom/output/narrative_to_game/catalog/
(diff will report receipt.json and run.log as different, plus every chapter
you didn't regenerate as "Only in"; the output files themselves should match)
Changes: nothing in the repo.
///

EngAIn — Git: bring main up to a branch, then push
Working directory:

cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn

git switch main
git merge --ff-only <branch-name>
git push
///
Effect: Moves main forward to the branch's commits. If the histories have
split, it stops with an error instead of creating a merge commit.
Changes: main only. git push publishes it to GitHub.

///
Addition: A way to test regeneration without modifying EngAIn
Claude added this command:

cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn

PYTHONPATH=. python3 -m tier1.engainos.tools.run_chapter_extraction \
  --catalog-id "book_16_fragmented_beginning/086_sanctuary_to_storm.md" \
  --stageroom /tmp/stageroom_test
///

Instead of writing into the repository's Stageroom, the command directs the output to /tmp/stageroom_test.

That gives you a separate location to inspect experimental output before deciding whether it belongs in Git.
///

The comparison command:

diff -r \
  /tmp/stageroom_test/output/narrative_to_game/catalog \
  tier3/mettaext/stageroom/output/narrative_to_game/catalog
///

compares the temporary output against the repository's existing results. It will also report unrelated folders and expected receipt differences, so it isn't a clean pass/fail test by itself.
///


///
Ob-Scene — Sheetsmith layouts: regenerate from the generator
Working directory:

cd /mnt/data-drive/Ob-Scene-EngAIn/unified-codex-prototype

python3 tools/sheetsmith/build_layouts.py
///
Effect: Rewrites the four Ob-Scene layouts (Profile, Environment, Item, Element) in
codex_vault/Sheetsmith layouts/ and their note templates in codex_vault/Templates/,
from the Profile Contract + registry + v1.2 rules in the script. Edit the script,
not the generated files. Run the check below afterwards.
Changes: those eight files only. Ob-Scene Character, Starter 5e and character notes are untouched.

///
Ob-Scene — Sheetsmith layouts: check with Sheetsmith's own code
Working directory:

cd /mnt/data-drive/Ob-Scene-EngAIn/unified-codex-prototype

node tools/sheetsmith/check_layouts.js
///
Effect: Loads the vault's Sheetsmith 0.12.0 plugin under Node and checks every layout:
parse, component types, overlaps, grid bounds, unique ids/labels, and a sample
write/read round trip of every value-holding component.
Output: one line per layout, then "no problems" (exit 0) or PROBLEM lines (exit 1).
Changes: nothing.

///
Engionality — effect ticker test (one clock for bleeding, frost, spell DoT)
Working directory:

cd /home/mytruelove/Desktop/burdens_of_a_forgotten_past/EngAIn

PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tier2.engionality.tests.test_effect_ticker -v
///
Effect: Runs Engionality's tick loop in memory: hit + bleeding (seconds), potion (HP only),
bandage (stops bleeding), frostbite (turns, ends after 2). All numbers are PLACEHOLDER test values.
Output: 4 tests, OK. Anchor files go to a temp dir that is deleted afterwards.
Changes: nothing.

Runtime — start on the Engionality clock (opt-in; default is still D18's own 60 Hz clock)
Working directory:

cd /home/mytruelove/Desktop/burdens_of_a_forgotten_past/EngAIn

python3 -m tier2.godotsim.sim_runtime --engionality-clock
///
Effect: Starts the runtime on port 8080 with Engionality's host loop as the only clock (D18's
60 Hz thread is not started). Startup prints a [CLOCK] ACTIVE line naming the clock; the 0.25 s
stall cap is PLACEHOLDER, NOT TUNED; Engionality state is IN-MEMORY, NOT A SAVE. If the clock
dies, the log shows [CLOCK] FATAL and GET /health returns ok:false with the error.
Check: curl -sS http://127.0.0.1:8080/health   (look for "clock": {... "state": "running"})
Stop: Ctrl+C (releases port 8080).
Changes: nothing on disk.

Clock tests:
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tier2.engionality.tests.test_host_loop tier2.godotsim.test_enginality_clock_bridge tier2.godotsim.test_sim_runtime_clock_flag tier2.godotsim.test_clock_health_failure -v

///
EngAIn — Lexicon: build or extend the manuscript ledger
Working directory:

cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m tier3.lexicon.manuscript ~/Downloads/obsidianburdenNov25 \
  --out <ledger-dir> --exclusions tier3/lexicon/config/obsidianburdenNov25.exclusions.json
///
Effect: Gives every word and punctuation mark in the manuscript an ID (one shared counter, first
appearance order) and numbers each occurrence per chapter. Chapters are keyed by book title +
chapter title, so renumbering never changes a key. If <ledger-dir> already has a vocab.json, existing
IDs are kept and only new words are added at the end ("mode": "append").
Output: one JSON summary line. In <ledger-dir>: vocab.json, counts.tsv (manuscript-wide count per ID),
manifest.json (token-stream hash, per-chapter sha256, history of earlier runs),
chapters/<book>/<chapter>/occurrences.tsv + anomalies.json (unclosed quotes etc., never repaired).
Changes: only <ledger-dir>. If any chapter fails, nothing is written.
Tests: PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m unittest tier3.lexicon.tests.test_lexicon -v

Gen2 with the ledger (common words like "Can't"/"Feel" stop being read as names):
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m tier3.mettaextgen2.orchestrator --chapter-id <id> \
  --scene-id <id> --chapterroom-root <root> --lexicon-ledger <ledger-dir> --output <file>
///

///
EngAIn — Canon locks: list scenes, lock, check (owner only for add/amend/unlock)
Working directory:

cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn

List a chapter's scenes with their numbers and hashes (read-only):
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m tier1.engainos.tools.canon_lock_cli scenes \
  --manuscript-root ~/Downloads/obsidianburdenNov25 --chapter-key the_ragnarok/ummade_army

Lock one scene (writes tier1/engainos/authority/CANON_LOCKS_V1.json):
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m tier1.engainos.tools.canon_lock_cli add \
  --manuscript-root ~/Downloads/obsidianburdenNov25 --chapter-key <book_title/chapter_title> \
  --scene-ordinal <N> --note "<why>"
Then: git diff tier1/engainos/authority/CANON_LOCKS_V1.json, and commit if right.

Changed a locked scene on purpose:  ... amend ... --scene-ordinal <N> --old-hash <old sha256>
Release a lock:                     ... unlock --chapter-key <key> --hash <sha256>

Check every lock against the manuscript (read-only):
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m tier1.engainos.tools.canon_lock_cli check \
  --manuscript-root ~/Downloads/obsidianburdenNov25
///
Effect: A lock pins one scene's exact text (Lexicon chapter key + sha256). Renumbering chapters keeps
locks; a scene that moved is reported MOVE_DETECTED and stays locked. check prints one status per lock
(MATCH, MOVE_DETECTED, TEXT_CHANGED, MISSING, AMBIGUOUS_LOCK_MATCH) and exits 1 if any lock is not
MATCH/MOVE_DETECTED, 2 if the lock file is invalid.
Runtime: sim_runtime reads the file at start and never writes it. If the file is missing or invalid,
every scene load is refused (409 canon_locks_unavailable). A scene document that calls itself
canon/FINALIZED is refused (409 canon_claim_without_lock) until scenes carry source provenance.
Changes: add/amend/unlock change only CANON_LOCKS_V1.json; scenes/check change nothing.
Tests: PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -m unittest tier1.engainos.tests.test_canon_lock_cli tier2.godotsim.test_canon_lock_guard
///

///
Ob-Scene — Check every project folder for git status at once (read-only)
Working directory: any

for d in /mnt/data-drive/Ob-Scene-EngAIn/*/ /mnt/data-drive/Ob-Scene-EngAIn/devvm-projects/*/; do if [ -e "$d.git" ]; then echo "$(basename "$d") | $(git -C "$d" branch --show-current) | changed=$(git -C "$d" status --porcelain | wc -l) | unpushed=$(git -C "$d" rev-list --count @{u}..HEAD 2>/dev/null || echo no-upstream)"; fi; done
///
Effect: one line per folder that is a git repo: branch, number of uncommitted files, commits not yet
pushed. Folders without git are skipped silently. Changes nothing.
///

///
All repos — commit and push everything with one command
Working directory:

cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn

./git-push --check                 # show what would happen; changes nothing
./git-push "what changed"          # show the plan, ask once, then commit + push every repo
./git-push --yes "what changed"    # same, without the question
Installed globally: ~/.local/bin/git-push is a link to this script, so `git-push ...` (no ./) works
from any folder. If the link goes missing: ln -s ~/Desktop/burdens_of_a_forgotten_past/EngAIn/git-push ~/.local/bin/git-push
///
Effect: goes through every repo listed in git-push.repos (EngAIn root; one folder per line, # to
disable, a line ending in /* = every repo inside that folder). Each repo ends as OK, NOTHING or
ERROR with the reason; the others still run; exit 1 if any error.
Refuses (and leaves uncommitted): possible secret files (.env, *.key, *.pem, id_rsa, *-token,
credentials.json), files over 95 MB, a repo with no GitHub remote, two list entries pushing to the
same GitHub repo+branch, a merge/rebase in progress, detached HEAD. Never pulls, merges or
force-pushes: if GitHub has newer commits it says so and you run git pull there.
Changes: git add -A + commit + push in each repo marked PLAN.
///

///
Gameplay Test Bench — check, compare and load test values from a SheetSmith note
Working directory:

cd /mnt/data-drive/Ob-Scene-EngAIn/unified-codex-prototype

python3 integration/engain/testbench.py check   "PLACEHOLDER mechanics check"
python3 integration/engain/testbench.py compare "PLACEHOLDER mechanics check"            # vs approved values
python3 integration/engain/testbench.py compare "Note A" "Note B"                        # two configs
python3 integration/engain/testbench.py original "PLACEHOLDER mechanics check"           # fill 'original' column
python3 integration/engain/testbench.py reset   "PLACEHOLDER mechanics check" "heal MP"  # drop rows (none named = all)
python3 integration/engain/testbench.py compile "PLACEHOLDER mechanics check"            # -> out/testbench/<id>.json
python3 integration/engain/testbench.py load    "PLACEHOLDER mechanics check" --runtime http://127.0.0.1:8080
python3 integration/engain/testbench.py clear   --runtime http://127.0.0.1:8080
///
Effect: NOTE is a name in codex_vault/Test Bench/ (or a path); only notes with sheet-layout: Ob-Scene Test Bench
are accepted. check/compile/compare print every validation problem by row and exit 1 on any. load sends the
validated config through the runtime gateway as Tier 2 "owner" (--actor/--tier to change; Tier 1 is refused); it
applies at the next tick and stays loaded across scene changes until clear. Each gameplay result while loaded is
logged with config id + revision to EngAIn .engain_logs/testbench_results.log (override: ENGAIN_TESTBENCH_LOG).
Changes: original and reset rewrite only that Test Bench note's tables; compile writes out/ (git-ignored).
Never writes tier1/engainos/aproom/gameplay/PRODUCTION_BALANCE_V0.json (the owner edits that by hand).
///

Gameplay arena — open the test encounter (Geralt vs two enemies) against the running runtime
Working directory:

cd /mnt/data-drive/Ob-Scene-EngAIn/unified-codex-prototype

# once per runtime start: signed scene activation must be on (Reset encounter uses it)
#   cd ~/Desktop/burdens_of_a_forgotten_past/EngAIn && ENGAIN_SCENE_ACTIVATION_AUTH=1 python3 -m tier2.godotsim.sim_runtime --engionality-clock
python3 integration/engain/testbench.py load "PLACEHOLDER mechanics check" --runtime http://127.0.0.1:8080   # optional: TP + costs
python3 integration/engain/arena.py build      # scene document only -> out/engain/arena/arena_scene.json
python3 integration/engain/arena.py run        # build, check the runtime, open the arena window
///
Effect: builds the arena scene from the Codex Geralt profile plus integration/engain/arena_roster.json (every
number there is a TEST-ONLY PLACEHOLDER; a value the profile declares wins; the scene records which was used), then
opens res://arena/arena.tscn in the EngAIn Godot app (engain-chapter-selector). In the window: WASD/arrows move
(local only), F attack, Enter end turn, R reset encounter (signed re-activation, all pools restored, then the first
turn), Tab next target, Q act as the next character. All numbers come from EngAIn; refusals show EngAIn's reason.
run refuses to start if 8080 is down or was started without ENGAIN_SCENE_ACTIVATION_AUTH=1, and says how to start it.
Changes: activating the arena replaces the runtime's active scene. A loaded Test Bench stays loaded. build writes
out/ (git-ignored). Nothing is written to the vault, the profile or EngAIn's files. The activation key EngAIn mints
(runtime/engain_transport/, git-ignored) is passed to Godot by path only.
Check: cd /mnt/data-drive/Ob-Scene-EngAIn/devvm-projects/engain-chapter-selector && python3 tests/arena_check.py
(isolated runtime on a spare port; add --screenshot=PNG under xvfb-run for a picture).
///
