# Insta Search

**Let Claude find and read Instagram reels (caption, speech, key frames) and turn them into notes you can build from.**

[![Release](https://img.shields.io/github/v/release/R-Dilipkumar/insta-search)](https://github.com/R-Dilipkumar/insta-search/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![Windows](https://img.shields.io/badge/platform-Windows-lightgrey)

**Status:** v0.2.0 is the latest release. The reel finder (`find_reels`) is new on `main` and not in a release yet. Reading is tested on real reels with a real MCP client; the finder is tested with one live Google search; the Instagram Graph API options are not tested. Research and design: [research page](https://r-dilipkumar.github.io/insta-search/research.html).

You ask Claude something like *"pick some UI designs from these reels and use them on my website"*. Claude finds or takes the reels, reads each one on your PC, looks at frames only where it needs to, checks the claims on the web, and writes `research/instagram-research.md` in your project. It builds nothing until you pick.

## Features

- **Finds reels on a topic, links only.** `find_reels` searches Google through Serper's free tier and returns ranked links with a one-line reason for each. It never downloads video and leaves out reels you already read.
- **Reads a reel from its link:** creator, date, likes, the caption, and the speech as timed text, made on your PC with Whisper (captions often leave things out).
- **Sees only what it needs:** one overview image of every scene change, then strips of 1-16 frames from any stretch of seconds, each labelled with its time. Frames only when the content needs them: a UI effect, motion, "as you can see", or no speech.
- **Writes checked notes:** what each reel teaches, each claim marked confirmed, corrected or not found (with sources), how each effect behaves and looks, the effort, and a build spec. An "Instagram only" mode skips the web checks.
- **Adapts instead of rejecting:** an effect shown in Webflow, Framer or GSAP is rebuilt in your project's own stack, or skipped only for a real conflict that it names.
- **Builds only what you pick,** then checks it in a browser (no console errors, phone and desktop widths, reduced motion) and shows you the diff before anything goes live.
- **Saved collections:** Claude copies the reel links from a collection in a browser you're logged in to, then reads each reel logged out.
- **Free only.** No paid services. Without a Serper key, Claude searches DuckDuckGo in a browser instead.
- **Cached:** each reel is downloaded and transcribed once; reading it again is instant.

Optional extras: Instagram hashtag search and a creator watch list through your own free [Instagram Graph API](docs/graph-api-setup.md) app, and the most-liked comments of the top 5 finds.

Planned: photo and carousel posts, remembering which saves were already read, and searching everything read so far.

## Quick start

Needs Windows, [Python 3.12+](https://www.python.org/downloads/) (tested on 3.14), [uv](https://docs.astral.sh/uv/) and [ffmpeg](https://www.gyan.dev/ffmpeg/builds/) on PATH (tested on 8.1), and Claude Code.

1. Get the code from the [latest release](https://github.com/R-Dilipkumar/insta-search/releases/latest) (or clone the repo) and, in its folder, install it:

   ```powershell
   uv sync
   ```

2. Connect it to Claude Code once, with the full path to your copy:

   ```powershell
   claude mcp add --scope user insta-search -- C:\path\to\insta-search\.venv\Scripts\insta-search.exe serve
   ```

3. Install the skill (run it again after every update):

   ```powershell
   Copy-Item -Recurse -Force skills\instagram-research $env:USERPROFILE\.claude\skills\
   ```

4. Optional, for topic search without a browser: sign up at [serper.dev](https://serper.dev) (free, no card), then save your key for your user only, never in a file in the repo:

   ```powershell
   [Environment]::SetEnvironmentVariable("SERPER_API_KEY", "<your key>", "User")
   ```

5. Start a new Claude Code session so the tools load.

## Use

In Claude Code, open the project you want ideas for and ask, for example:

- "Find reels about CSS scroll animations and tell me what fits my portfolio."
- "Pick some UI designs from these reels and use them on my website: <links>"
- "Research my saved collection 'Web inspo'."

Claude uses the skill on its own when you share reel links or ask for reels on a topic. To call it directly, type `/instagram-research` (in the desktop app: **+** → **Slash commands**; it's a skill, not a plugin).

### Command line

The tools also work on their own:

```powershell
.venv\Scripts\insta-search find "css scroll animation" --limit 15
```

```text
Reels on "css scroll animation": 9 shown of 9 found. Links only: nothing was downloaded.
Already read, left out: 1 (include_read shows them).
- serper: 10 reel results from 3 searches (each uses 1 of your free searches)

1. https://www.instagram.com/reel/DfDwafPh6XP/ · score 3.0 · via serper
   why: matches css, scroll, animation
   caption: snap scroll animation with a diagram ... | Modern CSS scroll-driven animation. ...
```

`find` also takes `--include-read`, `--comments`, `--hashtag <tag>` (up to 3) and `--creators`.

```powershell
.venv\Scripts\insta-search read <reel link> --overview
```

```powershell
.venv\Scripts\insta-search frames <reel link> 12 14 --count 12
```

### MCP tools

| Tool | What it returns |
|---|---|
| `find_reels(topic, limit, include_read, hashtags, creators, comments)` | Ranked reel links with caption text, a reason for each rank and notes on each source. No download. |
| `read_reel(link, overview)` | Creator, date, likes, caption and the timed speech; with `overview`, one image of every scene change. |
| `get_frames(link, start_s, end_s, count)` | One strip of 1-16 labelled frames between two seconds. |

## How it works

```mermaid
flowchart LR
    A[Topic or links] --> B[find_reels<br/>Serper / Graph API / DuckDuckGo]
    B --> C[read_reel<br/>yt-dlp logged out, Whisper on your PC]
    C --> D[get_frames<br/>ffmpeg, only where needed]
    D --> E[Web checks]
    E --> F[research/instagram-research.md]
    F --> G[Build only your picks]
```

A small Python program runs on your PC and talks to Claude over MCP (the standard way Claude apps call local tools). The Claude skill holds the routine: find, then caption and speech, then frames only where needed, then web checks, then the research file. The finder's ranking uses no AI: topic words in the caption and hashtags, a boost for teaching words ("how to", "step", "tutorial", "code"), a cut for comment bait ("comment X for the link", "DM me"), and, when a source gives them, likes compared with the same creator's other reels and a small boost for newer ones.

## Good to know

- **What leaves your PC:**
  - Instagram gets the reel requests (logged out). Hugging Face sends the Whisper `small` model once (about 460 MB). The speech never leaves your PC as sound; Claude gets text and the images it asks for.
  - Topic search with `SERPER_API_KEY`: your key and up to 3 search lines built from the topic (like `site:instagram.com/reel css scroll animation`) go to Serper, which asks Google. Without a key, the topic words go to DuckDuckGo in the browser, or to Instagram if you turn on its search.
  - Graph API (only if you set it up): your token, your Instagram user id, the hashtags you pass and the usernames in `creators.txt` go to Meta.
  - Keys stay in environment variables; the tool never writes them to a file.
- **Free limits:**
  - **Serper:** 2,500 free searches, once (no card, no monthly refill; checked on the Serper dashboard, 2026-12-14). Each find uses up to 3, so about 800 finds. When they run out, `find_reels` says so; use the DuckDuckGo route.
  - **Google results through Serper** carry only a title, sometimes a short snippet, and the link: no creator, date or counts. `read_reel` gives those for any reel you pick.
  - **Instagram Graph API:** free; 30 different hashtags per rolling 7 days per account (the tool counts them and refuses a 31st); recent hashtag media covers only the last 24 hours; hashtag search may need Meta's App Review ([setup page](docs/graph-api-setup.md)).
  - **Comments:** logged out, Instagram shows only a preview of about 12 per reel (tested: 12 of 107 and 11 of 18,101), and each reel is one more Instagram request.
- **Stops, never works around:** on a rate limit, a refused key, a login wall or a bot check, that source stops and the result says why. No proxies, no fake browsers, no private Instagram APIs.
- Only public reels from creator or business accounts can be read logged out. Photo posts aren't read yet.
- Instagram limits anonymous requests, so heavy use will hit a wall. Not tested at volume.
- Whisper can mishear names ("Poor scroll" for "Pour scroll"); the routine prefers the spelling shown on screen.
- **Disk:** videos stay in `%LOCALAPPDATA%\insta-search` (about 5 MB for a 35-second reel) until you delete the folder.
- **Instagram's terms** forbid automated collection without permission. The tool stays logged out and is meant for personal research. Instagram's own search needs a logged-in browser, so it's off unless you ask; use a spare account. Don't re-post creators' videos or frames.

## For developers

- `src/insta_search/`: the reader (`reel_source`, `speech`, `frames`, `reader`), the finder (`finder`, `ranker`, and the sources `serper_source` and `graph_source`, listed in `sources`), the MCP server (`server.py`) and the command line (`cli.py`).
- `skills/instagram-research/`: the routine Claude follows (`SKILL.md`), the research file layout and the browser link collector.
- Tests: `.venv\Scripts\python -m unittest discover -s tests` (finder, on saved responses, no network); `.venv\Scripts\python tests\smoke_mcp.py <reel link>` (starts the server and calls the reading tools the way Claude does).
- `spikes/`: the scripts the design was tested with. `docs/research.md`: the full research.

Questions and bug reports: [open an issue](https://github.com/R-Dilipkumar/insta-search/issues).

## License

MIT. See [LICENSE](LICENSE).
