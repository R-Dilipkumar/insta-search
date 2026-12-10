# Research file layout

Use this layout for `research/instagram-research.md`. Keep each finding short; the build spec is the only long part. In a long run, fill "Reels read" and rough findings every 5 reels, then tidy everything into this layout at the end.

There are two finding shapes: **UI / Visual Mechanic** for anything seen on screen (an effect, a motion, a layout) and **Tool / Library / Technique** for anything used (an app, a library, a service, a workflow). Number findings in one list across both shapes.

````markdown
# <Topic>: Instagram research
_<YYYY-MM-DD> · mode: Instagram + web research (or Instagram only) · source: pasted links / topic search via <route> / saved collection "<name>" · <N> reels_

## Target project profile
- Stack: <framework and build, or "plain HTML, Tailwind CDN, no build step">
- Design tokens: <CSS variables or Tailwind theme: colours, fonts, spacing, radii, shadows>
- Motion and 3D already on the page: <libraries, canvas or three.js scenes, existing effects>
- Layout: <main sections, fixed or sticky parts, stacking contexts>
- Limits: <performance budget, reduced-motion choices, what must stay readable, target browsers>

## Summary
3-5 lines: what the reels agree on, what's new, what's doubtful, and the picks (direct-fit and adapt-mechanic).

## Findings

### 1. <Item name> [UI / Visual Mechanic]
- Classification: direct-fit / adapt-mechanic / skip (<the concrete conflict>)
- From the reels: <what was said or shown> ([@creator, 0:12](https://www.instagram.com/reel/CODE/)); also [@other, 0:40](link)
- Checked: from the reel / confirmed / corrected / not found ([source](url))
- Visual anatomy:
  - Trigger: <hover / click / scroll position / page load / cursor movement>
  - Structure: <elements and layers, what sits on top>
  - Sequence and timing: <what moves, in order, with ms per step and the easing; mark inferred or unknown values>
  - Look, mapped to tokens: <colour → var(--token), opacity, blur, glow, sizes>
  - Resting states: <before / after>
  - Reference: ![strip](frames/<file>) (<start>-<end> s) · [live demo](url)
- Target-stack plan:
  - Files: <exact paths to add or change>
  - Approach: <the native technique: CSS transitions, scroll-driven animation, plain JS with requestAnimationFrame, Canvas, a three.js shader ...>
  - Effort: small / medium / large · Page weight: <KB or libraries added>
  - Accessibility and performance: <reduced-motion version, keyboard and focus, transform and opacity only, paused off screen, phone behaviour>
- Build spec:
  > A self-contained instruction an AI can build from without seeing the reel: what to build and where (files, selectors), the trigger, the structure, the exact motion (order, durations in ms, easing), the look in the project's tokens, the reduced-motion and keyboard behaviour, performance care, and how to check it (what to trigger, and what it should look like next to the strip).

### 2. <Item name> [Tool / Library / Technique]
- Classification: direct-fit / adapt-mechanic / skip (<the concrete conflict>)
- From the reels: <what was claimed> ([@creator, 0:12](link))
- Checked: from the reel / confirmed / corrected / not found ([source](url))
- Reality check: price and plan limits · licence · last release and upkeep · known limits or catches
- Integration plan: <where it plugs in, setup steps, what it replaces, effort, how to test it>

## Reels read
| # | Reel | Creator | Date | Read from | Mapped finding(s) | Notes |
|---|---|---|---|---|---|---|
| 1 | [CODE](https://www.instagram.com/reel/CODE/) | @creator | 2026-12-02 | caption / speech / overview / frames | 1, 3 | ... |

## Gaps and doubts
- <reels that failed, with the reason (rate_limited, no_video ...); details not visible; claims not confirmed>

## Sources
- [title](url): what it confirmed or corrected
````
