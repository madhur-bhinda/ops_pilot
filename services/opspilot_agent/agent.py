
import asyncio
import logging
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)
async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "services.opspilot_mcp.server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()

            logger.info("Available MCP tools:")
            for tool in tools.tools:
                logger.info(f"- {tool.name}")
                logger.info(f"  {tool.description}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
