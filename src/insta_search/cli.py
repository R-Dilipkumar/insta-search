import argparse
import sys

from insta_search import reader, report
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
    commands.add_parser("serve", help="run the MCP server over stdio")
    arguments = parser.parse_args()

    if arguments.command == "serve":
        from insta_search.server import main as serve
        serve()
        return

    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if arguments.command == "read":
            print(report.reading_text(reader.read_reel(arguments.link, with_overview=arguments.overview)))
        else:
            strip = reader.get_frames(arguments.link, arguments.start_s, arguments.end_s, arguments.count, arguments.width)
            print(report.strip_text(strip))
    except (ReelUnavailable, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
