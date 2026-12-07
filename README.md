<p align="center">
  <img src="docs/images/logo.png" alt="RAImaginedStory logo" width="140" />
</p>

# RAImaginedStory

Step back into the Literature Club with **RAImaginedStory**, an unofficial fan-made AI mod for **Doki Doki Literature Club!** where every conversation, scene, and story unfolds dynamically around you.

Create your own opening prompt, define who you are playing as, and talk naturally with Sayori, Natsuki, Yuri, and Monika. They react in-character with full DDLC expressions, music, backgrounds, and sound effects, while remembering key moments across your playthrough.

> [!NOTE]
> RAImaginedStory does not include any built-in AI accounts or keys. You connect your own AI service (cloud or local) by pasting its URL, API key, and model name in **Settings -> AI API**.

![Main Menu](docs/images/main_menu.png)

---

## What You Can Do

- **Play Any Scenario You Imagine**: Start from one of the included stories or write your own opening scene and tone rules.
- **Be Yourself (or Anyone Else)**: Create custom player personas with your own name, pronouns, personality, and backstory.
- **Talk Freely or Pick Choices**: Click a suggested reply, type your own dialogue or action, or hit **Continue** to watch the club members talk among themselves.
- **Direct the Plot Anytime**: Use **Direct** (or start a message with `/ooc ...`) to nudge the story behind the scenes, like changing the mood or having someone burst into the room.
- **1-on-1 Hangouts & New Days**: Jump straight into solo hangouts, swap locations, or advance to the next day using the **Scene/Day** menu.
- **Keep a Worn Notebook**: Jot down personal thoughts, pin favorite lines from the girls, or nervously share an entry out loud with the club.
- **Rewind & Branch**: Open **Timeline** to jump back to any earlier turn and explore a different path, or hit **Undo** / **Retry** on the spot.
- **Automatic Saving**: Your progress saves automatically as you play, so you can click **Continue (Autosave)** right from the Main Menu whenever you come back.

---

## Screenshots

| Story Gameplay | API Settings |
| :---: | :---: |
| ![Gameplay](docs/images/game.png) | ![API Settings](docs/images/api_settings.png) |

| Notebook & Timeline | Story & Persona Setup |
| :---: | :---: |
| ![Notebook and Timeline](docs/images/notebook_timeline.png) | ![Story Setup](docs/images/story_setup.png) |

---

## Quick Install

1. Start with a clean copy of **Doki Doki Literature Club!** (the free version from [ddlc.moe](https://ddlc.moe) or Steam).
2. Copy the `game/` folder from this repository into your DDLC folder so its contents merge into DDLC's `game/` folder. Do not delete DDLC's original `.rpa` files.
3. Run `DDLC.exe` (Windows) or `DDLC.sh` (Linux/macOS).

---

## Getting Started Tutorial

### 1. Connect Your AI
1. From the Main Menu, open **Settings** and click the **AI API** tab.
2. Fill in the three required fields:
   - **URL**: Click **Edit URL** and paste your AI service's Chat Completions address.
   - **Key**: Click **Paste Clipboard** (or **Type Key**) to add your API key. If you are running a local AI on your own PC, you can leave the key blank.
   - **Model**: Click **Edit Model** and enter the exact model name you want to use.
3. Click **Test API Connection**.
   - When everything is working, you will see `Connection OK!`.
   - If you use a thinking/reasoning model and the test says it ran out of tokens while thinking, raise **Max Tokens** (for example to `1400` or `2000`) before starting a story.

### 2. Choose Your Persona & Story
1. Open **Settings -> Personas** to pick a preset persona or create your own. You can use `{{ user }}` inside story prompts and it will automatically fill in your active persona's name.
2. Open **Settings -> Story & Prompt** to pick a story or click **+ New Story**:
   - Edit the **Beginning Prompt** to set the opening moment.
   - Choose whether the game displays your opening prompt word-for-word first, or lets the AI expand it right away.
   - Toggle which club members are in the scene, plus your starting background and music.

### 3. Start Playing
1. Click **New Game** on the Main Menu (or **Start This Story** at the bottom of Story & Prompt).
   - Want to play normal DDLC again without removing the mod? Switch **New Game Button Launches** to **Classic Vanilla DDLC** under **Settings -> General**.
2. During gameplay, use the bottom bar whenever you want extra control:
   - **Undo** / **Retry**: Step back or ask for a fresh take on the last reply.
   - **Direct**: Give a hidden stage instruction without speaking as your character.
   - **Scene/Day**: Move to another room, start a 1-on-1 hangout, or start the next day.
   - **Notebook**: Write notes, pin memorable quotes, or share a page with the club.
   - **Timeline**: Jump back and branch from any earlier turn.
   - **Settings**: Tweak AI settings or manage manual save slots under **Saves** (where you can also export a `.txt` transcript of your story).

---

## Troubleshooting

- **Pasting into text boxes**: Press `Ctrl+V` or click the **Paste** button inside any input box.
- **Test connection says "HTTP 401" or fails**: Double-check your API key, make sure your URL ends with the full chat completions path (such as `/v1/chat/completions`), and verify the exact model name.
- **Model returns empty replies**: If you are using a reasoning model, increase **Max Tokens** under **Settings -> AI API** so it has room to finish thinking and write dialogue.
- **Normal DDLC starts when clicking New Game**: Open **Settings -> General** and make sure **New Game Button Launches** is set to **RAImaginedStory**.

---

## Technical Details

### How Memory, Speed, and Streaming Work
- **OpenAI-Compatible Streaming & TLS Fallback**: Sends streaming SSE requests (`stream: true`) to any `/v1/chat/completions` endpoint and parses JSON `beats` incrementally as tokens arrive. On legacy Ren'Py 6.99 (Python 2.7), failed `urllib2` TLS handshakes automatically fall back to `curl.exe` and cache that transport preference per URL in memory.
- **KV-Cache-Friendly Prompt Layout**: `build_system_prompt()` keeps the system prompt (`messages[0]`) deterministic and cached in `_SYS_PROMPT_CACHE`, while keeping prior conversation turns immutable. Per-turn dynamic state (day, background, music, relationship scores, KV facts, and recalled memories) is prepended as a `[STATE]` block only on the latest user message, allowing server-side KV prefix caches to reuse earlier tokens.
- **History Compaction & Chunked Eviction**: Assistant replies are compacted via `compact_assistant_history()` before saving to `history`, and older turns are evicted in blocks once `len(history) > context_turns + 4` to avoid busting the prompt prefix on every turn.
- **Client-Side KV Memory & Retrieval**: `ai_session["memory_kv"]` stores durable key-value facts (`kv`) plus up to 80 keyword-indexed episodic `events` generated client-side as turns happen or roll out of `history`. On each turn, `retrieve_relevant_memories()` scores stored events and `story_memory` locally by keyword overlap, active cast, pinned status, and recency.
- **Punctuation Cleanup & Async Autosave**: `_humanize_punctuation()` strips stray em/en dashes and double hyphens from model output client-side. `ai_autosave_current()` snapshots session state and writes `autosave.json` on a background thread while updating the in-memory save list.

### Project Structure

```text
game/
├── ai_mod/
│   ├── __init__.py          # Public backend exports
│   ├── constants.py         # Defaults, stage options, character guides, compiled regexes
│   ├── storage.py           # Atomic JSON config, stories, personas, saves, autosave
│   ├── memory.py            # Static prompt cache, KV memory store, client-side retrieval
│   ├── parser.py            # JSON/SSE beat extraction and punctuation cleanup
│   └── client.py            # OpenAI-compatible HTTP/SSE client (urllib + curl fallback)
├── gui/
│   └── logo.png             # Custom RAImaginedStory main menu logo
├── ai_mod_stage.rpy         # Sprite expression map, stage rebalancing, BG/music/SFX, textbox
├── ai_mod_engine.rpy        # Session helpers, stream worker, undo/timeline/input logic
├── ai_mod_story.rpy         # Session defaults, load hook, story entry and main loop
├── ai_mod_overlays.rpy      # Styles, choices, notebook, timeline, scene popups
├── ai_mod_prefs.rpy         # Settings panels (Stories, Personas, AI API, Saves)
└── z_ai_mod_menu.rpy        # Main Menu navigation, Settings tabs, and text input screen
```

Runtime files (`config.json`, `stories.json`, `personas.json`, and `saves/*.json`) are created at `game/raimagined_story_data/` and excluded by `.gitignore` so personal API keys and saves are not committed.

---

## Disclaimer

RAImaginedStory is an unofficial fan-made mod for **Doki Doki Literature Club!** and is not affiliated with, endorsed by, sponsored by, or associated with Team Salvato or any AI service provider. All original DDLC characters, assets, and trademarks belong to Team Salvato, and you must own or download the official base game separately to play.
