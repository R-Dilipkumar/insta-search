from mcp.server import MCPServer
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError

from insta_search import reader, report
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
