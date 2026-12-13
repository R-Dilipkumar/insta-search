---
name: instagram-research
description: Turn Instagram reels into checked, cited research notes and build specs, then build the picks on request. Use when the user shares Instagram reel or post links or a saved collection, asks to find reels on a topic, or wants to learn, extract, adapt or build UI effects, design patterns, tools or workflows from reels into a site or app, for example "pick some UI designs from these reels and use them on my website". Not for writing captions, posting or scheduling content, or auditing the user's own Instagram account or analytics.
compatibility: Needs the insta-search MCP server (find_reels, read_reel and get_frames) and web search. Optional - a browser tool (the desktop app's built-in browser or Claude in Chrome) for topic search pages and saved collections. No paid services.
metadata:
  version: "0.3"
---

# Instagram research

Find and read reels cheapest first, check what they claim, and write one research file that a person or an AI can build from. Build nothing until the user picks.

Tools from the `insta-search` MCP server:
- `find_reels(topic, limit, include_read, hashtags, creators, comments)`: ranked candidate links on a topic, links only (no download): caption text or Google's title and snippet, hashtags, and creator, date and counts only when a source has them (Google results don't), with a one-line reason for each rank. Leaves out reels already read unless `include_read: true`.
- `read_reel(link, overview)`: creator, date, likes, length, caption and the timed speech (Whisper, run on this PC). `overview: true` adds one image of every scene change with its time.
- `get_frames(link, start_s, end_s, count)`: one strip of `count` frames (1-16, default 12) spread from `start_s` to `end_s`, each labelled with its time. The strip is also saved as a file; its path comes back.

Modes: **Instagram + web research** (default) or **Instagram only** (the user says so: skip step 5).

## 0. Preflight (before reading any reel)

1. **Tools.** Check that `find_reels`, `read_reel` and `get_frames` are available. MCP tools can load late or be deferred: search for them (ToolSearch, "insta-search") before deciding they're missing. If they're missing, stop and tell the user to set up insta-search (its README, "Setup"; `claude mcp get insta-search` shows whether it's connected) and to start a new session. Don't improvise with curl, yt-dlp or page scraping.
2. **Target project.** If the research is for an existing site or app, read it first and write a short **Target project profile**: stack and build (`package.json`, framework, bundler, or plain HTML), entry files, design tokens (CSS variables, Tailwind theme), fonts, colour palette, animation and 3D libraries already loaded, layout (main sections, fixed or sticky parts, stacking contexts) and limits (performance budget, reduced-motion choices, what must stay readable). Note what's absent too ("no build step", "no animation library").
3. **Past runs.** If the research file exists (step 6), list the reel codes it already covers and skip those unless the user asks to re-read them. Add to that file instead of starting a new one.
4. **Frames and git.** If the project is a git repo, run `git check-ignore -q research/frames/x.jpg`. If frames would not be ignored, tell the user before saving any and suggest adding `research/frames/` to `.gitignore`: frames are the creators' work and must not be published.

## 1. Find the reels

Write every link as `https://www.instagram.com/reel/<CODE>/` or `https://www.instagram.com/p/<CODE>/`, and drop duplicates by the code: `/<creator>/reel/<CODE>/`, `/reels/<CODE>/` and query strings are the same reel, `/tv/<CODE>/` is a `/p/` link, and Instagram's own search lists reels as `/p/<CODE>/`. `read_reel` reads both forms.

**A. Pasted links.** Normalize them and go to step 2.

**B. A topic instead of links.** Try these in order; stop once you have 8-15 good candidates.
1. **`find_reels(topic)` first.** It searches Google through Serper (the user's free key, up to 3 searches a call) and returns links only, ranked. Read its notes: if a source isn't set up or stopped (out of free searches, rate limited), tell the user in one line and go to step 2. Pass `hashtags` only when the user asks for Instagram hashtag search (each new hashtag uses 1 of Meta's 30 per 7 days, so never guess them), and `creators: true` when they keep a watch list. `comments: true` adds a logged-out preview of the most-liked comments for the top 5 (5 extra Instagram requests): use it when captions hold the link back ("comment X for the link"). The ranking is a start: still pick by topic and apply the batch cap.
2. **DuckDuckGo in a browser tool, no login.** Claude's own web search returns no reel links (tested 2026-12-04 and 2026-12-10), so open `https://duckduckgo.com/?q=site%3Ainstagram.com%2Freel+<topic+words>` and run the link collector there (below); one query gave 10 reel links (2026-12-10). Try 2-3 variants: the effect's name, the technique ("css", "three.js", "gsap"), "tutorial", a likely hashtag. If a bot check appears, stop and tell the user; never solve it.
3. **Instagram's own search, only if the user opts in.** It needs a logged-in browser, and scripted use of a logged-in account breaks Instagram's terms and can get the account limited or banned: suggest a spare account, and let the user log in. Open `https://www.instagram.com/explore/search/keyword/?q=<URL-encoded query>` (`%23` for a hashtag), collect the top 15-20, and leave. Read only. (Tested 2026-12-10: 48 links in 4.5 s; logged out it sends you to the login page.)
4. **Meta AI, only if the user asks for it,** to suggest creators or links. Check every link with `read_reel`; never take code, timings or CSS from it.
5. **Otherwise** ask the user to paste links (sharing from the phone always works).

Paid Instagram search MCPs and APIs (Apify, Xpoz, paid search APIs) are not used.

**C. A saved collection.** Open it in a browser the user is logged in to (the built-in browser, or Claude in Chrome if they prefer). If Instagram shows a login page, ask the user to log in; never type a password. Read only: never like, save, unsave, follow or comment. Collect the links with the collector.

**Batch cap.** If more than 15 reels turn up, tell the user the count and ask: the top 15, narrow by a keyword, or all in batches of 15 (unless the user already gave a number). Pick by how well the title and caption match the topic, and leave out look-alikes (a marquee or hover effect in a scroll-animation search).

**Running the link collector.** Read `scripts/collect-links.js` and run its whole text with the browser's JavaScript tool. It returns `{ ready, found }` and keeps the links, in page order, in `window.__igLinks`. Then:
- Pages that load more as you scroll (Instagram search, collections): `await __igCollect.scroll({ maxLinks: 20 })`. It scrolls one screen every 1.5 s and returns `{ reason, found, links }`: `max_links` (it has `maxLinks`), `no_new_links` (5 scrolls found nothing new) or `time` (30 s passed; call it again to go on, because Claude in Chrome's JavaScript tool gives up at 45 s).
- A single results page (DuckDuckGo): `__igCollect.collect()` returns everything found so far.
- A new query or page: load it and run the script again (`__igCollect.reset()` empties the list).
- Keep the tab in front while it scrolls: a hidden or background tab may not load new rows.

## 2. Read every reel: caption and speech

- Call `read_reel(link)` for each reel, one at a time: about 20 s the first time, instant after (cached).
- On a failure, note the reason under "Gaps and doubts" and go on: `login_required` (private or login-only), `rate_limited`, `login_required_or_rate_limited`, `not_found`, `no_video` (a photo post; not readable yet) or `download_failed`. After 2 rate-limit failures in a row (either reason with "rate_limited" in it), stop and tell the user.
- From the caption and speech, list the items each reel teaches, with the seconds where each one is explained.
- Names: Whisper mishears them ("Poor scroll" for "Pour scroll"). On-screen text (overview, frames) wins for the names of effects, libraries and tools.
- No real speech (music only, song lyrics, one word repeated): treat the reel as silent and rely on the caption and the overview image. Speech in another language: use the transcript if it reads sensibly (Whisper handled Hindi), but take names from the caption and on-screen text.
- Every 5 reels, save progress to the research file (the "Reels read" rows and the raw items), so a long run survives a context reset.

## 3. Merge, shortlist, classify (adapt, don't reject)

- Merge the same idea across reels first. Cite every reel that shows it; take frames only from the clearest one.
- Never skip an item just because the reel used another tool (Webflow, Framer, GSAP, React, Tailwind, After Effects, Figma). Classify each item:
  - `direct-fit`: drops into the target's stack as it is.
  - `adapt-mechanic`: keep the visual or interaction idea and rebuild it in the target's own stack (CSS, plain JS, Canvas, three.js, or whatever the profile shows) with its tokens.
  - `skip`: only for a concrete conflict, and name it: it hides content or blocks reading, takes over scrolling, breaks the performance budget, clashes with the look, or fights an existing feature. "Wrong framework" is never a reason.
- Frame budget: frames only for visual `direct-fit` and `adapt-mechanic` items, at most 2 strips per item. Ask before going past 10 strips in one session (a strip costs about 2,400-4,800 tokens).

## 4. Visual anatomy from frames

Take frames for an item when it's visual and will be built, when the speech points at the screen ("as you can see", "like this", "watch this") or leaves out what only the screen shows, or when the reel is silent.

- Speech times are video times (one clock). An item's window runs from its first mention to the start of the next item.
- Call `read_reel(link, overview: true)` once per shortlisted reel. The demo usually starts at the first scene cut inside the item's window, after the creator talks to camera: start the strip there.
- `get_frames(link, start_s, end_s, count)`: 8-12 frames for a quick effect (2 s or less), 12-16 for a longer walkthrough. If a fast moment is still unclear, take a second, denser strip of just that moment (it counts toward the budget).
- Look at every strip yourself and write down concrete values:
  - trigger: hover, click, scroll position, page load, cursor movement;
  - structure: which elements and layers, what sits on top of what;
  - sequence: what moves, in what order, and for how long in ms (read it off the frame time labels);
  - easing: even steps mean linear; big steps first and small ones last mean ease-out; the reverse means ease-in;
  - look: colours, opacity, blur, glow, sizes, and the resting state before and after.
- Mark anything you couldn't see as `inferred` or `unknown`.

## 5. Check on the web (skip in Instagram-only mode)

- Confirm the claims and find what the creator held back ("comment X and I'll DM you the link"): their bio link, GitHub, CodePen, a live demo, the library's docs.
- For a tool or library, check its price and plan limits, licence, last release and open issues before recommending it.
- Mark each point **from the reel**, **confirmed**, **corrected** or **not found**, with the source URL. Say when something is only a rule of thumb.
- Link to other sites' images; never copy them into the project.

## 6. Write the research file

- Save it in the project as `research/instagram-research.md`. For a second, different topic in the same project use `research/<topic>-instagram-research.md`. If a matching file exists, add to it.
- Copy each strip you cite from the path `get_frames` returned into `research/frames/` (step 0.4 says whether that's safe). If no path came back, cite the reel and the seconds instead of writing a broken image link.
- Follow the layout in `references/output-template.md` (read it now).
- Be honest: if a detail wasn't visible or said, write that instead of guessing.

## 7. Present the picks, then build with care

Tell the user in a few lines: the `direct-fit` and `adapt-mechanic` picks, each one's effort and page weight, and the exact files it would touch. Don't edit the project until the user says which to build.

When building:
- **Use the project's tokens.** Reuse its CSS variables, fonts, spacing and palette from the profile. No new hard-coded colours that clash, and no heavy library for an effect that CSS or a few lines of JS can do.
- **Clean up after yourself.** Prefix the effect's classes and custom properties (for example `fx-ripple-*`). Remove listeners, observers and `requestAnimationFrame` loops when the effect goes away, pause animation that is off screen, animate `transform` and `opacity`, keep keyboard focus working, and decide the calm `prefers-reduced-motion` version while planning, not after building.
- **Check the layout.** Look at the parents' stacking (`z-index`, `overflow`, transforms that start a new stacking context) and test at 375 px and at a desktop width.
- **Check it live.** Run the dev server or open the built page in a browser tool. Confirm there are no console errors, trigger the effect, take screenshots at a few moments and compare them with its strip in `research/frames/` (timing, spacing, contrast). Test with reduced motion on and off (the system setting may already be on). Make sure the effect is clearly visible at full size: a faint effect on a dark page reads as nothing. Judge motion only where the page runs at full frame rate (a browser window behind other windows may draw a few frames a second). Fix mismatches before calling it done; with no browser tool, say it's not tested in a browser.
- **Ask before anything goes live.** Never deploy, publish or push without showing the user the preview or the diff first.

## Rules

- Personal research: never re-post the videos or frames.
- Never log in for the user or type passwords. Never like, follow, save, unsave or comment.
- No paid tools or services.
- Cost: caption and speech are a few hundred tokens per reel; a strip is about 2,400-4,800 tokens.
