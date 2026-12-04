import asyncio
import sys
import time

from mcp import Client
from mcp.client.stdio import StdioServerParameters


def describe(result):
    parts = []
    for block in result.content:
        if block.type == "text":
            parts.append(f"text ({len(block.text)} chars): {block.text[:300]!r}")
        elif block.type == "image":
            parts.append(f"image ({block.mime_type}, {len(block.data) * 3 // 4 // 1024} KB)")
        else:
            parts.append(block.type)
    return f"is_error={result.is_error}; " + " | ".join(parts)


async def main(link):
    server = StdioServerParameters(command=sys.executable, args=["-m", "insta_search", "serve"])
    async with Client(server) as client:
        tools = await client.list_tools()
        print("tools:", [tool.name for tool in tools.tools])
        started = time.time()
        reading = await client.call_tool("read_reel", {"link": link, "overview": True})
        print(f"read_reel {time.time() - started:.1f} s:", describe(reading))
        strip = await client.call_tool("get_frames", {"link": link, "start_s": 2.0, "end_s": 4.0, "count": 8})
        print("get_frames:", describe(strip))
        failure = await client.call_tool("get_frames", {"link": link, "start_s": 999, "end_s": 1000})
        print("past the end:", describe(failure))


asyncio.run(main(sys.argv[1]))
