def reading_text(reading):
    details = reading["details"]
    transcript = reading["transcript"]
    handle = f" (@{details['handle']})" if details.get("handle") else ""
    likes = f"{details['likes']:,} likes" if details.get("likes") is not None else "likes unknown"
    lines = [
        f"Reel: {details['link']}",
        f"Creator: {details.get('creator') or 'unknown'}{handle} · {details.get('date') or 'date unknown'} · {likes} · {details.get('duration_s')} s long",
        "",
        "Caption:",
        details.get("caption") or "(no caption)",
        "",
    ]
    segments = transcript.get("segments") or []
    if segments:
        lines.append(f"Speech ({transcript.get('language')}), seconds from the start:")
        lines += [f"[{segment['start_s']:.1f}-{segment['end_s']:.1f}s] {segment['text']}" for segment in segments]
    else:
        lines.append("Speech: none found (music only or silent), so the text on screen probably carries this reel: look at the overview or frames.")
    overview = reading.get("overview")
    if overview:
        cuts = ", ".join(f"{cut_s:.1f}" for cut_s in overview["scene_cuts_s"]) or "none found"
        lines += ["", f"Scene cuts (s): {cuts}", f"Overview image: {overview['path']} ({overview['tokens']} tokens)"]
    return "\n".join(lines)


def strip_text(strip):
    times = ", ".join(f"{time_s:.1f}" for time_s in strip["times_s"])
    width_px, height_px = strip["size_px"]
    return (
        f"Frames of {strip['code']} from {strip['start_s']:.1f} s to {strip['end_s']:.1f} s (reel is {strip['duration_s']} s long), at: {times} s\n"
        f"Saved: {strip['path']} ({width_px}x{height_px} px, {strip['tokens']} tokens)"
    )


CAPTION_PREVIEW_CHARS = 220


def count_text(count, unit):
    return f"{count:,} {unit}" if count is not None else None


def finds_text(finds):
    reels = finds["reels"]
    lines = [f'Reels on "{finds["topic"]}": {len(reels)} shown of {finds["total_found"]} found. Links only: nothing was downloaded.']
    if finds["already_read_dropped"]:
        lines.append(f"Already read, left out: {finds['already_read_dropped']} (include_read shows them).")
    lines += [f"- {note}" for note in finds["notes"]]
    for number, reel in enumerate(reels, start=1):
        facts = [
            f"@{reel['creator']}" if reel["creator"] else None,
            reel["date"],
            count_text(reel["likes"], "likes"),
            count_text(reel["comments"], "comments"),
            count_text(reel["views"], "views"),
            f"score {reel['score']}",
            f"via {', '.join(reel['found_by'])}",
        ]
        caption = " ".join(reel["caption"].split())
        if len(caption) > CAPTION_PREVIEW_CHARS:
            caption = caption[:CAPTION_PREVIEW_CHARS].rstrip() + "…"
        lines += ["", f"{number}. {reel['link']} · " + " · ".join(fact for fact in facts if fact), f"   why: {reel['why']}", f"   caption: {caption or '(none)'}"]
        if reel.get("top_comments"):
            lines.append(f"   top comments: {' | '.join(reel['top_comments'])}")
    if not reels:
        lines += ["", "No reels found. Try other words, or the DuckDuckGo browser route in the instagram-research skill."]
    return "\n".join(lines)
