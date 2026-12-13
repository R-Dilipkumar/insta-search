from mcp.server import MCPServer
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError

from insta_search import finder, reader, reel_source, report, sources
from insta_search.reel_source import ReelUnavailable

server = MCPServer("insta-search")

READ_REEL_DESCRIPTION = (
    "Read one public Instagram reel without logging in: creator, date, likes, the caption, and the speech as a timed "
    "transcript made on this computer with Whisper. Set overview to true to also get one image of every scene change "
    "with its time, to see which part of the video shows what. Accepts a reel or post link or a bare code. "
    "Results are cached, so reading the same reel again is instant."
)

GET_FRAMES_DESCRIPTION = (
    "Get one image strip of frames from a reel, spread evenly from start_s to end_s (seconds from the start), each "
    "labelled with its time. Use it to see how something looks or moves. For a quick moment use a short window; for a "
    "long walkthrough use a wide window. count is 1 to 16 frames (12 by default); the strip is sized to stay within "
    "one image's token limit. The strip is also saved as a file, whose path is returned."
)

FIND_REELS_DESCRIPTION = (
    "Find candidate Instagram reels on a topic and return links only, ranked: caption text or search snippet, hashtags, "
    "and creator, date and like, comment or view counts when the source has them (Google results don't), with a one-line reason for each rank. Never downloads video; "
    "use read_reel on the picks. Reels already read are left out unless include_read is true. Uses Google results "
    "through Serper when SERPER_API_KEY is set (up to 3 searches per call from the free allowance). Optional, with the "
    "user's own Instagram Graph API token: hashtags (up to 3, without #) searches those hashtags' top and last-24-hour "
    "media, and each new hashtag uses 1 of Meta's 30 per 7 days, so pass hashtags only when the user wants them; "
    "creators=true checks the user's creators.txt watch list. comments=true adds the most-liked comments of the top 5 "
    "(a logged-out preview of about 12 per reel; 5 extra requests to Instagram). If a source is not set up or hits a "
    "limit, the result says so."
)


@server.tool(description=FIND_REELS_DESCRIPTION, structured_output=False)
def find_reels(topic: str, limit: int = finder.DEFAULT_LIMIT, include_read: bool = False, hashtags: list[str] | None = None, creators: bool = False, comments: bool = False) -> list:
    try:
        finds = finder.find_reels(
            topic, sources.finder_sources(hashtags or (), creators), limit=limit, include_read=include_read,
            read_comments=reel_source.fetch_comments if comments else None,
        )
    except ValueError as error:
        raise ToolError(str(error)) from error
    return [report.finds_text(finds)]


@server.tool(description=READ_REEL_DESCRIPTION, structured_output=False)
def read_reel(link: str, overview: bool = False) -> list:
    try:
        reading = reader.read_reel(link, with_overview=overview)
    except (ReelUnavailable, ValueError) as error:
        raise ToolError(str(error)) from error
    content = [report.reading_text(reading)]
    if overview:
        content.append(Image(path=reading["overview"]["path"]))
    return content


@server.tool(description=GET_FRAMES_DESCRIPTION, structured_output=False)
def get_frames(link: str, start_s: float, end_s: float, count: int = 12) -> list:
    try:
        strip = reader.get_frames(link, start_s, end_s, count)
    except (ReelUnavailable, ValueError) as error:
        raise ToolError(str(error)) from error
    return [report.strip_text(strip), Image(path=strip["path"])]


def main():
    server.run()
