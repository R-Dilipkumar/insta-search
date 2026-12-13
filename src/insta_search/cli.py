import argparse
import sys

from insta_search import finder, reader, reel_source, report, sources
from insta_search.reel_source import ReelUnavailable


def main():
    parser = argparse.ArgumentParser(prog="insta-search", description="Read Instagram reels for Claude: caption, speech and chosen frames.")
    commands = parser.add_subparsers(dest="command", required=True)
    read_parser = commands.add_parser("read", help="details, caption and timed speech of one reel")
    read_parser.add_argument("link")
    read_parser.add_argument("--overview", action="store_true", help="also make one image of every scene change")
    frames_parser = commands.add_parser("frames", help="one strip of frames between two seconds")
    frames_parser.add_argument("link")
    frames_parser.add_argument("start_s", type=float)
    frames_parser.add_argument("end_s", type=float)
    frames_parser.add_argument("--count", type=int, default=reader.DEFAULT_STRIP_FRAMES)
    frames_parser.add_argument("--width", type=int, default=reader.DEFAULT_STRIP_WIDTH_PX)
    find_parser = commands.add_parser("find", help="links to reels on a topic, ranked (no download)")
    find_parser.add_argument("topic")
    find_parser.add_argument("--limit", type=int, default=finder.DEFAULT_LIMIT)
    find_parser.add_argument("--include-read", action="store_true", help="keep reels already read")
    find_parser.add_argument("--hashtag", action="append", default=[], help="Instagram Graph API hashtag search (up to 3; uses Meta's 30 per 7 days)")
    find_parser.add_argument("--creators", action="store_true", help="check the creators.txt watch list with the Instagram Graph API")
    find_parser.add_argument("--comments", action="store_true", help="add the top comments of the first 5 (logged-out preview)")
    commands.add_parser("serve", help="run the MCP server over stdio")
    arguments = parser.parse_args()

    if arguments.command == "serve":
        from insta_search.server import main as serve
        serve()
        return

    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if arguments.command == "find":
            finds = finder.find_reels(
                arguments.topic, sources.finder_sources(arguments.hashtag, arguments.creators), limit=arguments.limit,
                include_read=arguments.include_read, read_comments=reel_source.fetch_comments if arguments.comments else None,
            )
            print(report.finds_text(finds))
            if not finds["sources_answered"]:
                sys.exit(2)
        elif arguments.command == "read":
            print(report.reading_text(reader.read_reel(arguments.link, with_overview=arguments.overview)))
        else:
            strip = reader.get_frames(arguments.link, arguments.start_s, arguments.end_s, arguments.count, arguments.width)
            print(report.strip_text(strip))
    except (ReelUnavailable, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
