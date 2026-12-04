---
name: instagram-research
description: Turn Instagram reels into checked, cited notes (instagram-research.md) that a site or app can be built from. Use when the user shares Instagram reel or post links or a saved collection, or asks to learn, research or pick ideas (UI effects, design, tools, tips) from reels, for example "pick some UI designs from these reels and use them on my website". Needs the insta-search MCP tools read_reel and get_frames.
---

# Instagram research

Read reels cheapest first, check what they claim, and write one `instagram-research.md` that someone (or an AI) can build from.

Tools from the `insta-search` MCP server:
- `read_reel(link, overview)`: creator, date, likes, caption and the timed speech. With `overview: true`, also one image of every scene change with its time.
- `get_frames(link, start_s, end_s, count)`: one labelled strip of `count` frames (1-16) spread from `start_s` to `end_s`.

Modes: **Instagram + web research** (default) or **Instagram only** (when the user says so: skip step 5).

## 1. Get the reels

- Pasted links: use them.
- A saved collection (a name or a link): open it in a browser the user is logged in to (the built-in browser, or Claude in Chrome if the user prefers). If Instagram shows a login page, ask the user to log in themselves; never type a password. Only read the page: never like, save, unsave or comment.
- Collect the links by scrolling to the bottom, waiting about 1.5 s, and repeating until 5 scrolls in a row find nothing new. Collection pages link reels as `/CREATOR/reel/CODE/`, so match `/reel/` or `/p/` anywhere in the path:

```js
[...new Set([...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => h.includes('/reel/') || h.includes('/p/')))]
```

## 2. Read every reel: caption and speech

- Call `read_reel(link)` for each reel, one at a time. Each takes about 20 s the first time and is instant after that.
- If a reel fails (`login_required`, `rate_limited`, `not_found`, or `no_video` for a photo post, which v0.1 can't read), note it under "Gaps and doubts" and go on. After 2 rate limits in a row, stop and tell the user.
- From the caption and speech, list the items each reel teaches, with the seconds where each one is explained. Whisper can mishear names ("Poor scroll" for "Pour scroll"); the on-screen titles in the overview or frames are the better spelling.

## 3. Decide where frames are needed (your call)

Pull frames for an item only when:
- it's visual (a UI effect, motion, a look) and the request needs to see or build it;
- the speech points at the screen ("as you can see", "like this", "watch this", "here") or leaves out something only the screen can show;
- the reel has no speech (music only), so the text on screen carries it.

Shortlist first: only items that fit the user's request (for example, effects that suit their site) get frames. Don't pull frames for items that won't be used.

## 4. Pick the seconds

- The speech times are the video times (same clock).
- An item's window runs from where it's first explained until the next item starts.
- Call `read_reel(link, overview: true)` once for a reel that needs frames. The demo often starts at the first scene cut inside the item's window, after the creator talks to camera: start the strip there.
- A quick effect (2 s or less): 8-12 frames over the moment. A long walkthrough: 12-16 frames over the whole window, or several strips. If a fast moment is still unclear, get a second, denser strip of just that moment.
- Look at each strip yourself and work out what starts the effect, what moves, in what order, how fast, and how it ends.

## 5. Check and fill gaps (skip in Instagram-only mode)

- Use web search and page reading: confirm claims, find what the creator hid ("comment X and I'll DM you the link"), and find the library, repo, live demo or official docs.
- Mark every point as **from the reel**, **confirmed**, **corrected** or **not found**, with its source. Say when something is only a rule of thumb.
- Image references: the reel's own strips plus links to live demos, repos and docs. Link to other sites' images; never copy them.

## 6. Write instagram-research.md

- Save it in the project you're working in: `research/instagram-research.md` (or `research/<topic>-instagram-research.md` if that one exists). Copy each strip you cite from the path `get_frames` returned into `research/frames/`.
- Use this layout:

```markdown
# <Topic>: Instagram research
_<date> · mode: Instagram + web research · <N> reels_

## Summary
3-5 lines: what the reels agree on, what's new, what's doubtful, and your picks.

## Findings
### <Item>
- From the reels: <what was said> ([@creator, 0:12](reel link))
- Checked: confirmed / corrected / not found ([source](url))
- How it behaves: what starts it (click, scroll, hover), what moves, in what order, timing and easing, how it ends
- How it looks: colours, blur, depth; ![strip](frames/<strip file name>), [live demo](url)
- How to build it: approach (CSS, JS, canvas, WebGL, a library), repo or demo link
- Effort: small / medium / large · Page weight: light / heavy · Calm version: what it does when reduced motion is on
- Fits the site: yes / maybe / no, and why
- Build prompt:
  > A self-contained instruction an AI can build from: what to build and where, what triggers it, the structure, the exact motion (order, durations in ms, easing), the look (colours, sizes, blur), the reduced-motion and keyboard behaviour, performance care (animate transform and opacity, start only when visible), and how to check it works.

## Reels read
| # | Reel | Creator | Date | Read from | Notes |
|---|---|---|---|---|---|
| 1 | [link](...) | @creator | 2026-12-02 | caption / speech / frames | ... |

## Gaps and doubts
## Sources
```

- Be honest: if a detail wasn't visible or said, write that instead of guessing.

## 7. Then

Tell the user in a few lines what fits, the effort, and your picks. Don't build anything until the user agrees. On a live site, show the changes before anything is published.

## Rules

- Personal research: never re-post the videos or frames.
- Never log in for the user or type passwords.
- Cost: caption and speech are a few hundred tokens per reel; a strip is about 2,400-4,800 tokens.
