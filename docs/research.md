# Instagram reel search: research and decision

_Researched and tested 2026-12-04 on Dilipkumar's PC (Windows 11, i5-12450H, RTX 2050 4 GB, 16 GB RAM). Redesign, saved-collection test and the last open research 2026-12-05._

## The goal

Instagram reels hold fresh, practical tips (UI/UX, AI, tools) that blogs and YouTube don't have yet, and normal web search can't read them. The goal: a knowledge repository. Find reels on a topic (or take the ones you saved), pull out what's in them (caption, speech, what's shown on screen), check and fill the gaps with web research, and keep the result as cited notes (`instagram-research.md`) to use in design, websites, research or legal work, without spending tokens on whole videos.

## Short answer

- **No Instagram account needed.** Public reels from creator and business accounts can be found through web search engines and read logged out. Tested today on real reels.
- **Build one tool with three parts:** a Python engine that does the work, a local MCP server so Claude (Desktop, Code, other apps) can call it and get text and images back, and a Claude skill that teaches the cheap-first routine. Ship them together as a Claude Code plugin.
- **Read each reel cheapest first:** the caption and the timed transcript for every reel (a few hundred tokens; the speech often holds what the caption leaves out), then frames only when the content needs them: one strip of 12-16 frames is ~3,600-4,800 tokens. Sending every frame of a 1-minute reel costs 32,000-42,000 tokens.
- **Don't trust the reel alone:** Claude checks claims and fills gaps with its own web search, adds sources and image references, and writes one `instagram-research.md` per topic. An "Instagram only" mode skips the web step.
- **Saved collections work:** Claude opens the collection in a browser you're logged in to, copies the links, and the tool reads each reel logged out (tested on a real collection).
- **Finding the best reels is the hard part.** Two small open-source tools already read reels; neither has its own topic search. That's where this project adds the most.

## What I tested on this PC

| Test | Result |
|---|---|
| Find reels with `site:instagram.com/reel <topic>` in a real browser | Google, Brave and DuckDuckGo: 10-15 reel links each. Google's results also show creator, likes, age, length and caption text. Bing: none |
| Same search through Claude Code's own web search | No reel links (profile and help pages only) |
| Free search library `ddgs` 9.16 | 3 of 15 tries answered, the rest blocked. Unreliable |
| Read 4 reels found by search, logged out (yt-dlp 2026.11.23) | 3 of 3 live reels: full caption, likes, comments, date, creator, video and audio streams. No view counts, no subtitles. The 4th had been deleted (search results go stale) |
| Plain page download of a reel | 620 KB app shell, no caption, no preview tags. yt-dlp is needed |
| Download a 44 s / 55 s reel | 2.4 s (2.2 MB) / 2.3-6.7 s (7.5 MB), logged out |
| Speech to text, Whisper `small` int8 on the CPU | 6.6 s for 44 s, 11.1 s for 55 s (5-7x faster than real time), language detected, word timings |
| Scene-change frames with ffmpeg | 14 frames in 0.9 s (44 s reel), 37 frames in 1.8 s (fast-cut 55 s reel) |
| On-screen text (RapidOCR, CPU) | 125 s for 14 frames on default settings; about 1-2 s per frame after tuning. Catches big overlay text, plus noise from software screens |
| Contact sheet (all frames in one image, with timestamps) | Readable: big overlay text and example screens are clear |

### The matching idea works

Reel tested: "Neumorphism vs Skeuomorphism vs Glassmorphism" by Web D School. The transcript says each style name at a known second, the frames right after show an example, and the on-screen labels fix the spelling:

| Spoken (Whisper) | Frame shown | On-screen text (OCR) |
|---|---|---|
| 14.5 s "Then came Neomorphism" | 17.0 s soft-shadow "Today's activity" app | "Today's activity", "My favorite activity" |
| 21.2 s "And now, Glassmorphism" | 24.5 s frosted-glass panels over a phone | "Airplane Mode" and other control labels |
| 31.2 s "Use Skeomorphism for function" | 32.4 s title card | "Skeuomorphism" (fixes Whisper's spelling) |
| 37.1 s "Use Neomorphism for background elements" | 38.3 s title card, then soft card layouts at 39.6-41.0 s | "Neumorphism" |
| 41.8 s "Use Glassmorphism for layers or overlays" | 42.8 s title card, 47.2 s glass side panel | "Glassmorphism" (OCR read "Classmorphism") |

Claude can do this matching itself from the timed transcript plus the contact sheet, then ask for the exact frames at full size. In an After Effects tutorial reel (Kashu Universe), Whisper heard "Bevel and Impulse" where the screen said "Bevel and Emboss": speech and screen text correct each other.

A trap found while testing: removing "repeat" frames by comparing small thumbnails also removed the three title cards, because dark frames that differ only by a line of text look alike. Keep every scene change except blank frames and back-to-back near-copies.

## Finding reels

### Search engines

Public posts from professional (creator or business) accounts have been reported as indexed by Google and Bing since 10 July 2025; personal and private accounts are not. Today's tests confirm reels show up for `site:instagram.com/reel <topic>`.

| Route | Status (Dec 2026) | Fit |
|---|---|---|
| Google Custom Search API | Closed to new customers since 2026-01-20, shuts down 2027-01-01 | No |
| Bing Search API | Retired 2025-08-11 | No |
| Brave Search API | No free plan; a $5 credit each month at about $5 per 1,000 searches, so ~1,000 free searches a month. Official | Best official route; needs a sign-up (not tested yet) |
| Serper.dev (Google results) | 2,500 free searches once, then paid | Backup |
| `ddgs` free library | 3 of 15 tries answered | Last-resort fallback |
| Real browser (Google, Brave, DuckDuckGo) | Works well by hand; automating it is unofficial scraping and fragile | Manual use only |
| Claude's own web search | Doesn't return reel links | No |

Search tips from the tests: keep only `/reel/<code>` and `/p/<code>` links, check each one still exists, and rank by likes, age and caption match, not by search order. Several query variants per topic (synonyms, "tips", "tutorial", "vs", hashtags) find more.

**Update 2026-12-10 (skill v0.2):** until the API route is built, the skill finds reels on a topic by opening DuckDuckGo in Claude's browser for 2-3 queries (no login) and collecting the reel links with a small script: one query returned 10 reel links. Claude's own web search still returned no reel links, also when limited to instagram.com. Instagram's in-app search works in a logged-in browser at `instagram.com/explore/search/keyword/?q=<query>` (48 links in 4.5 s, every result linked as `/p/<code>`), but stays opt-in because of the account risk. Paid search MCPs: Apify has Instagram reels search actors (about $0.40-3 per 1,000 results; $5 free credit a month); Xpoz covers Instagram (12 credits a query; 500 one-time free credits, then from $16 a month); HasData's Instagram MCP looks up profiles and posts by handle, so it can't search a topic.

**Update 2026-12-14 (reel finder):** free sources only. The Brave Search API now needs a card, so `find_reels` uses Serper (Google results; 2,500 free searches at sign-up, no card; up to 3 searches per find) and returns ranked links only, with no download. Instagram's official Graph API is an opt-in extra with your own Creator account and Meta app: hashtag search (30 different hashtags per rolling 7 days; recent media covers 24 hours; no username comes back) and Business Discovery for a creator watch list (likes, comments, views). Paid search MCPs are not used. Logged out, yt-dlp returns only a preview of about 12 comments per reel.

### Instagram's own routes

| Route | What it gives | Catch |
|---|---|---|
| Graph API Hashtag Search | Top and recent public posts for a hashtag | Needs a Meta app, a professional account, App Review and the Public Content Access feature; 30 hashtags per 7 days; reels only included from 2027-02-16 |
| Graph API Business Discovery | Another professional account's posts with likes, comments and views | Same setup; no video file when the audio is licensed or downloads are off; no topic search |
| Meta Content Library | Keyword search over public content | Only for researchers at universities or non-profits |
| Instagram's in-app search | Instagram's own ranking | Logged in only; scripting it breaks Instagram's terms and risks the account |
| Your saved reels (Instagram's "Download your information", JSON) | A `saved_posts.json` list of saved posts (field layout to confirm on a real export) | Official and safe; Instagram's feed does the finding, the tool does the reading |
| Share a link from the phone | Any reel you meet while scrolling | Manual, but always works |

### Saved collections (checked 2026-12-04)

Saving reels into a collection and handing over its link would be the easiest way to feed the tool. What holds:

- Collections are private: only you can see them, plus the people in a collaborative collection (chosen when the collection is created, shared through a DM). No public link exists, so logged-out tools can't open one.
- yt-dlp 2026.11.23 can't read them. Its Instagram support covers single posts and reels, profiles, hashtags and stories (checked in its source).
- gallery-dl can. It reads `instagram.com/USER/saved/NAME/ID` links through Instagram's private app API, returns each post's caption, and waits 6-12 s between requests on purpose. It needs login cookies.
- Chrome 127+ encrypts its cookies so outside tools can't read them on Windows; Firefox, or a cookies.txt export, works.
- Instagram's data download is reported to include a `saved_collections.json`; its layout is unconfirmed.

| Route | How it works | Cost |
|---|---|---|
| Claude reads the collection page in your logged-in browser | You paste the link; Claude opens it in your Chrome (Claude in Chrome), scrolls, and copies the reel links; each reel is then read logged out | Needs Claude in Chrome; light automation on your account (one page); no password or cookie passes through the tool |
| A small "copy links" script you run yourself | You open the collection, run it, paste the list | One manual step; no automation on your account |
| gallery-dl as a spare account | Make a collaborative collection with a spare account and save reels into it from your main account; the tool reads it as the spare | Fully automatic; logged-in scraping breaks Instagram's terms, so the spare account carries the risk; untested whether a collaborator can read it this way |
| gallery-dl as your main account | Same, as yourself | Fully automatic; your main account carries the risk; the cookie is as powerful as your password |
| Official data download | Request JSON, read `saved_collections.json` | Safe but slow (hours); layout unconfirmed |

**Picked (2026-12-04): route 1.** Claude opens the collection in a browser you're logged in to (Claude in Chrome, or the desktop app's built-in browser after you log in there) and copies the reel links; the tool then reads each reel logged out. Reels from private accounts can't be read logged out: report them as skipped. The copy-links script is the fallback when Claude has no browser.

**Tested 2026-12-05** on a real 4-reel collection, in the desktop app's built-in browser, logged in as a spare account. The collection page listed every reel as `/CREATOR/reel/CODE/`. Scrolling until 5 scrolls found nothing new collected all 4 in about 10 s, while Instagram-Collection-Downloader's starts-with check found 0 on the same page. Each reel then read logged out with yt-dlp in 2-3 s (caption, likes, date and an audio-only stream; no duration). 2 of 4 captions carried the content (20 UX and motion principles, one line each; an open-source loading-animation library, minus the repo link, which the creator gives only by DM); 2 were teasers ("Ask your ai for these!", "Link in bio for app marketing!"), so half needed the speech step. Whisper turned both teasers into complete lists (10 website effects, 10 app animations, each with a one-line description), and the on-screen titles matched the spoken names. For motion reels like these, frames would add only how each effect looks.

The spare-account route (route 3) stays an opt-in extra for later, off by default. If it's built:

- Log in to the spare account only in your own browser (Firefox; `gallery-dl --cookies-from-browser firefox`), never inside a scraper app's browser, which would hold the login.
- Use the login only to list the links; read each reel logged out. Nothing is downloaded through the spare account.
- The cookie file is a full key to that account: keep it out of git and away from Claude.
- It lowers the risk to your main account but doesn't remove it: Instagram can link the two (same PC, shared collection), and the spare account itself can be banned.

**Prior art: [Instagram-Collection-Downloader](https://github.com/ShaadyEmad/Instagram-Collection-Downloader)** (checked 2026-12-04; last updated 2026-11-28, 23 stars). A desktop app: it opens its own Chrome window through Selenium; you log in and open a collection; it scrolls and collects every link starting with `/p/` or `/reel/` (1.5 s between scrolls, stops after 5 scrolls with nothing new), copies the login cookies out of that window into `cookies.txt`, and downloads every full video with yt-dlp while logged in. It keeps `links.txt` with a status per link (pending, downloaded, skipped, failed), and its "only new reels" scan stops after a few already-downloaded links in a row, because a collection lists the newest saves first. It reads no captions, speech or frames. Its code shows no network calls besides Instagram and yt-dlp (checked by search, not a full audit).

- Borrow for route 1: collect post and reel links while scrolling and stop after 5 empty scrolls; on later runs read only the new saves; keep a status per link and retry failed ones.
- Match `/p/` and `/reel/` anywhere in a link: yt-dlp also accepts `instagram.com/USERNAME/p/CODE` links, which a starts-with check misses.
- Skip: downloading every video while logged in as you (the heaviest use of your account), and Selenium's fresh browser profile (a new login each run, in a browser marked as automated).

## Reading a reel

Order per reel (agreed 2026-12-05): the caption, then the speech through Whisper, for every reel; frames only when needed. On the first real collection (4 reels) the caption carried the content for 2 and only the speech had it for the other 2, and speech is cheap (local, a few hundred tokens), so it always runs.

When Claude pulls frames (its call, item by item):

- the content is visual: UI, motion, a look;
- the speech points at the screen ("as you can see", "like this", "watch") or leaves out something the screen must hold;
- there's no speech (music only), so the text on screen carries the reel.

Which seconds: the speech and the picture share one clock (the sound is part of the video file), so a word at 12.6 s in the transcript is at 12.6 s in the video. An item's window runs from when it's first named or explained until the next item starts, widened by about half a second and snapped to the nearest scene cuts, because an effect can show slightly before or after it's mentioned. In the two tested teaser reels, every item that had a scene cut showed up within 0.3 s of its spoken name; 2 items had no cut detected, so their windows fall back to the speech times. When it's unclear which scene shows which item, Claude first looks at the cheap overview sheet (every scene change with its time). A quick moment gets dense frames (6 a second); a long walkthrough gets 12-16 frames spread over the whole window, or several strips. Claude picks the frames.

- **Caption and details:** yt-dlp, logged out: caption, creator, likes, comments, date and the streams. No views.
- **Speech:** no subtitles logged out (yt-dlp found none), so local Whisper (faster-whisper) with voice detection and word timings. `small` runs on the CPU at 5-7x real time; bigger models, the GPU, and Hindi and Tamil reels are still to test.
- **Motion (tested 2026-12-05):** yt-dlp `--download-sections "*START-END"` fetches only the seconds needed, logged out: a 2 s piece took 3.3 s and 682 KB (the whole video was 5 MB). ffmpeg turns it into 12 frames (6 a second, 360 px wide) in one labelled strip: 2,160x1,280 px, 3,588 tokens. On a glass-shatter page effect the strip showed the click, the cracks spreading from it, the shards falling and the next page underneath. Animated GIFs are no shortcut: Claude reads only their first frame (Claude docs, and confirmed with a test GIF). **v0.1 choice:** download each reel's whole video once (about 5 MB) and cut every strip from it, because the 2 s piece came back 2.17 s long (frame times would drift) and one download also serves the overview and later strips.
- **Screen overview:** ffmpeg scene-change frames, blanks dropped, then a contact sheet with timestamps. OCR is optional: Claude reads big overlay text from the sheet itself, and in both tested teaser reels the on-screen titles matched the spoken names; OCR helps later for searching a saved library offline.
- **Account:** not needed. Cookies from a logged-in browser would only matter for reels that need a login (private, age-limited, region-locked) and maybe for view counts and Instagram's auto-captions (reels-research-mcp says those are served only to logged-in users). Not tested.

## Getting it to Claude

MCP tool results can carry text and images (base64 with a type such as PNG or JPEG), so a local MCP server can put the transcript and frames straight into the chat. Claude's image cost is `⌈width/28⌉ x ⌈height/28⌉` tokens, capped at 2,576 px long edge and 4,784 tokens on current models.

| What is sent (55 s fast-cut reel) | Tokens |
|---|---|
| Caption + details | ~150-250 |
| Timed transcript (117 words) | ~250 |
| Contact sheet of all 35 kept frames | ≤4,784 |
| One frame at 720x1280 | ~1,196 |
| 2 s motion strip (12 frames, 360 px wide) | 3,588 |
| Cheap-first total with 3 chosen frames | ~9,000 |
| Every frame (35) / one every 2 s | ~41,900 / ~32,300 |

When the caption or transcript already holds the tip, no image is sent at all.

## Checking and filling gaps (web research)

Claude's own web search and page reading do this step (Claude Code and the Claude apps have them), so there is no extra key and nothing to build in the engine; the skill says when and how. Tested 2026-12-05 on the collection's reels:

- **A gap filled:** one reel gave its repo only "by DM". One search found it: [thinking-orbs](https://github.com/Jakubantalik/thinking-orbs) (MIT, 4,176 stars, v0.3.1, `npm install thinking-orbs`). Its README lists nine states (working, searching, solving, listening, connecting, weaving, composing, breathing, shaping), matching the reel's "nine animations", and links a live demo.
- **A claim checked:** "answer in under 400 ms" is the Doherty threshold on [Laws of UX](https://lawsofux.com/doherty-threshold/): confirmed. "Keep UI motion below 300 ms" is a rule of thumb, so the notes say so.
- **A miss:** for the glass-shatter page effect one search found only near matches (Codrops tutorials, a shattering gallery), so the reel's own strip stays the best picture of that exact effect.

Each point in the notes is marked as from the reel, confirmed, corrected or not found, with its source.

## Image references

| Source | Access (checked 2026-12-05) | Fit for UI and design topics |
|---|---|---|
| The reel's own frames (strip or contact sheet) | Made locally | Best for the exact effect; personal use only, never re-post |
| Live demos, repos and docs found by web search | Claude's web search; links only | Good: shows the real thing (e.g. the Thinking Orbs demo) |
| Brave Search API image search | Same key and credit as web search: $5 per 1,000 requests, $5 free credit a month | Web-wide images (Dribbble, blogs); keep the link and source page, don't copy |
| Openverse | No key; anonymous 100 a minute, 1,000 a day (its live response headers) | Openly licensed images only; "glassmorphism" gave 2 unrelated results |
| Wikimedia Commons | No key; a descriptive User-Agent | "glassmorphism" gave 2 files, 1 relevant |
| Unsplash, Pexels | Key; Unsplash 50 an hour in demo (5,000 once approved), must hotlink and credit; Pexels 200 an hour, 20,000 a month | Stock photos, not UI: skip |
| Google Images | No API (Custom Search is closed) | Not usable |

Decision: the reel's frames plus links found by web search by default; Brave image search when you add a key; Openverse and Wikimedia only when you need images you may reuse, with their licence.

## Output: instagram-research.md

Two modes, picked per request: **Instagram only** (reels only, every point cites its reel and second) or **Instagram + web research** (the default: also checks, fills gaps, adds sources and image references). One file per topic, saved in the project you're working on (for example `research/instagram-research.md` in your portfolio folder, with its strips in `research/frames/`), so the build step reads it directly. Each item is written so an AI building a site can work from it, ending in a ready-to-use build prompt. After the file, Claude suggests what to add, you pick, it builds, and you see the changes before anything goes live.

```markdown
# <Topic>: Instagram research
_<date> · mode: Instagram + web research · <N> reels_

## Summary
3-5 lines: what the reels agree on, what's new, what's doubtful.

## Findings
### <Item>
- From the reels: <what was said> ([@creator, 0:12](reel link))
- Checked: confirmed / corrected / not found ([source](url))
- How it behaves: what starts it (click, scroll, hover), what moves, in what order, timing and easing, how it ends
- How it looks: colours, blur, depth; ![strip](frames/<code>-12s.jpg), [live demo](url)
- How to build it: approach (CSS, JS, canvas, WebGL, a library), repo or demo link
- Effort: small / medium / large · Page weight: light / heavy · Calm version: what it does when reduced motion is on
- Fits the site: yes / maybe / no, and why
- Build prompt:
  > What to build, where it triggers, exact motion and timing, look, fallbacks, and how to check it works.

## Reels read
| # | Reel | Creator | Date | Read from | Notes |
|---|---|---|---|---|---|
| 1 | [link](...) | @creator | 2026-12-02 | caption / speech / frames | ... |

## Gaps and doubts
## Sources
```

## What already exists

| Tool | What it does | Gaps for this goal |
|---|---|---|
| [reels-research-mcp](https://github.com/jindratilk/reels-research-mcp) (MIT, TypeScript + Python, 3 stars, created 2026-10-18) | Logged-out reel reading for AI agents: details, on-device transcript (Parakeet), frames at chosen seconds, reel links pulled from web pages you give it, a research skill; Claude Code and Codex plugin | Speech model covers 25 European languages only (no Hindi, Tamil); ~1 GB setup; Mac-first docs; no topic search of its own; no library search |
| [reel-relay](https://github.com/siemd2/reel-relay) (MIT, Python, 14 stars, last push 2026-07-16) | Share a reel from the phone (Telegram bot, iOS Shortcut, Instagram DM) to your own server; Claude gets the transcript and up to ~30 frames from a remote MCP server | Speech goes to Groq's cloud when there are no captions; no search; needs a server and a tunnel |
| Paid services | Apify actors (transcript + key frames ~$0.02 per reel; search scrapers from ~$1.50 per 1,000 results), ScrapeCreators (reel search over Google's index, transcripts), Bright Data MCP (5,000 free requests a month; Instagram coverage not confirmed) | Cost, and the data goes to a third party |

Both open-source tools are small and new. Ideas worth borrowing: frames at exact seconds, clear failure reasons (`login_required`, `not_found`, `rate_limited`), polite pacing, and share-from-phone.

## Decision: what to build

**insta-search: a Python engine, a local MCP server and a Claude skill, shipped as a Claude Code plugin.**

| Part | Job | Why this form |
|---|---|---|
| Engine (Python package + command line) | Download, transcribe, cut frames, build the contact sheet, keep a library | yt-dlp, faster-whisper and RapidOCR are Python; the command line works with any AI or none |
| MCP server (same package) | Lets Claude call the engine and get text and images back | Works in Claude Desktop, Claude Code and other MCP apps; runs on your PC, using your home internet and local Whisper |
| Skill | The routine: the if-else reading order, when to pull a motion strip, web checks, saved collections through the browser, and writing `instagram-research.md` with sources (`@creator`, link, second) | Keeps Claude cheap-first and honest without long prompts each time |
| Plugin | Installs the server and skill together in Claude Code | One install for other people |

Not chosen: a script alone (Claude can't get images back neatly, nothing reusable), n8n (adds a server, no gain for one person), an artifact page (a browser can't run yt-dlp or Whisper), sending whole videos to an AI model (cost and privacy; not tested).

### Tools Claude will see

| Tool | Version | Returns |
|---|---|---|
| `read_reel(link, overview)` | v0.1 (built) | Details, caption and timed transcript; with `overview`, also one image of every scene change with its time |
| `get_frames(link, start_s, end_s, count)` | v0.1 (built) | One strip of 1-16 frames (12 by default) spread over the chosen seconds, each labelled with its time, and where the strip was saved |
| `find_reels(topic)` | v0.2 | Reel links with creator, title, likes and age; dead links dropped |
| Saved collections | v0.2 | No new tool: Claude collects the links in its browser, then calls `read_reel` for each; the library remembers what was read |
| `search_library(query)` | v0.3 | Reels read before, matched on caption, transcript and screen text |
| `import_saved(export_folder)` | v0.3 | Links from your Instagram data download |

v0.1 keeps each reel in `%LOCALAPPDATA%\insta-search\reels\<code>\` (or the folder in `INSTA_SEARCH_HOME`): `details.json`, `video.mp4`, `transcript.json`, `overview.jpg` and `strips/`, so a second read is instant. Still to come (v0.2): a read status so a collection's later runs read only new saves, and a size cap on the video cache.

## Rules, risks and limits

- **Instagram's terms** forbid collecting data in automated ways without permission. In Meta v. Bright Data (N.D. Cal., January 2024) the judge held that Meta's terms cover logged-in scraping, not logged-out scraping of public data. One district court ruling, not legal advice. Staying logged out keeps you on the safer side and your account out of it.
- **Copyright:** reels belong to their creators. Keep it personal: store notes and small frames, never re-post videos or frames.
- **Search scraping:** scraping search result pages is unofficial and gets blocked (`ddgs` failed 12 of 15 tries); the official Brave API avoids that.
- **Rate limits:** Instagram limits anonymous lookups (the earlier chat hit a login wall after a few reels). About 10 lookups today hit no limit; volume not tested. Space requests out and report `rate_limited` plainly.
- **Stale results:** 1 of 4 search hits was deleted.
- **Breakage:** Instagram changes often and yt-dlp follows; keep yt-dlp updated and show errors plainly.
- **Library quirk:** faster-whisper 1.2.1 breaks on PyAV 19 when given a file path; pass the audio as an array (done in the spike).

## Corrections to the earlier chat summary

- "Brave free tier": gone. Now a $5 monthly credit (~1,000 searches).
- "Graph API only covers your own account": mostly, but Business Discovery reads other professional accounts' posts, and Hashtag Search reads public posts by hashtag (reels from Feb 2027, App Review needed). Neither searches by topic.
- "Logged-out works for a few reels, then a login redirect": today 3 of 3 live reels worked with no redirect. Volume is untested.
- "Snippets are junk": depends on the engine. Google shows creator, likes, age, length and caption text; Brave's snippets were junk.
- Missing before: Google's and Bing's search APIs are closed; Claude's own web search can't find reels; two open-source tools already read reels; token costs; the PyAV fix.
- `reel_scraper.py` from that chat is not in this folder; `spikes/` holds today's tested scripts instead.

## Next steps

1. **v0.1 (one thin path):** `read_reel`, `get_frames` and the skill, used from Claude Code on this PC. Done when pasted reel links give an `instagram-research.md` that read each reel cheapest first (caption and speech always, a strip only when needed), checked it on the web and cites every reel and source. **Built 2026-12-05:** the MCP server, a command line and the skill, tested with a real MCP client on a real reel; not yet run inside Claude Code. Photo posts are skipped (`no_video`).
2. **v0.2:** photo and carousel posts (caption and images), saved collections through the browser, the library's read status (only new saves), and `find_reels` with Serper's free tier (needs your sign-up) and ranking.
3. **v0.3:** library search, data-download import, optional OCR index; test Whisper on Hindi and Tamil reels and on the GPU.
4. **v1.0:** plugin and Claude Desktop setup, README, GitHub release.

## Sources

- Search engine indexing of Instagram (July 2025): [Metricool](https://metricool.com/instagram-indexing-on-google/), [Kapwing](https://www.kapwing.com/resources/instagram-posts-in-google-search-what-creators-need-to-know/)
- Google Custom Search API closing: [Brave](https://brave.com/learn/google-api-shutdown/), [Apify blog](https://blog.apify.com/google-custom-search-api-alternative/)
- Bing Search API retirement: [Microsoft](https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement)
- Brave Search API pricing: [Brave API dashboard](https://api-dashboard.search.brave.com/documentation/pricing)
- Hashtag Search and the 2027 change: [Meta docs](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/hashtag-search), [Meta changelog](https://developers.facebook.com/documentation/instagram-platform/changelog)
- Business Discovery: [Meta docs](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/business-discovery)
- Meta Content Library: [Meta Transparency Center](https://transparency.meta.com/researchtools/meta-content-library)
- Meta v. Bright Data: [TechCrunch](https://techcrunch.com/2024/01/24/court-rules-in-favor-of-a-web-scraper-bright-data-which-meta-had-used-and-then-sued), [Eric Goldman's blog](https://blog.ericgoldman.org/archives/2024/01/game-on-bright-data-scores-major-victory-in-web-scraping-dispute-with-meta-guest-blog-post.htm)
- Instagram data download: [Instagram Help](https://help.instagram.com/181231772500920)
- yt-dlp releases: [GitHub](https://github.com/yt-dlp/yt-dlp/releases)
- Claude image cost: [Claude docs, Vision](https://platform.claude.com/docs/en/build-with-claude/vision)
- MCP tool results with images: [MCP spec 2025-11-25, Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- Saved collections: [Instagram Help, collaborative collections](https://help.instagram.com/iphone-app/3129045784070725), [TechCrunch, 2023](https://techcrunch.com/2023/03/29/instagram-now-lets-you-bookmark-posts-with-friends-and-store-them-in-a-dedicated-space), [gallery-dl supported sites](https://github.com/mikf/gallery-dl/blob/master/docs/supportedsites.md), [yt-dlp issue on Chrome cookies](https://github.com/yt-dlp/yt-dlp/issues/10927), [Instagram-Collection-Downloader](https://github.com/ShaadyEmad/Instagram-Collection-Downloader)
- Animated GIFs (first frame only): [Claude docs, Vision](https://platform.claude.com/docs/en/build-with-claude/vision)
- Image sources: [Openverse API](https://api.openverse.org/v1/), [Wikimedia Commons API](https://commons.wikimedia.org/w/api.php), [Unsplash API guidelines](https://help.unsplash.com/api-guidelines/unsplash-api-guidelines), [Unsplash docs](https://unsplash.com/documentation), [Pexels API docs](https://www.pexels.com/api/documentation/)
- Web research test: [thinking-orbs](https://github.com/Jakubantalik/thinking-orbs), [Laws of UX, Doherty threshold](https://lawsofux.com/doherty-threshold/)
- Existing tools: [reels-research-mcp](https://github.com/jindratilk/reels-research-mcp), [reel-relay](https://github.com/siemd2/reel-relay), [Apify reel analyzer](https://apify.com/yely/instagram-reel-analyzer), [ScrapeCreators reel search](https://scrapecreators.com/instagram/endpoints/search-reels), [Bright Data MCP](https://docs.brightdata.com/products/mcp-server/overview)
