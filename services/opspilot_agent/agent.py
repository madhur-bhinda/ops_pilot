
import asyncio
import logging
from pprint import pprint
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import logging
import argparse


logger = logging.getLogger(__name__)

async def main(order_id: str):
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
                if tool.name == "get_order":
                    logger.info(tool.model_dump_json(indent=2))

            result = await session.call_tool("get_order",
                                             arguments={"order_id": order_id})

            if result.is_error:
                logger.error("Tool execution failed:")

                for content in result.content:
                    if content.type == "text":
                        logger.error(content.text)
                # return because we don't want to continue if the tool failed
                return 
            
            order = result.structured_content

            if order is None:
                raise RuntimeError("Missing structured response")

            logger.info(
                "Order retrieved: order_id=%s status=%s "
                "total_amount=%s correlation_id=%s",
                order["order_id"],
                order["status"],
                order["total_amount"],
                order["correlation_id"]
            )

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s "
               "%(name)s - %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="OpsPilot MCP Client"
    )
    parser.add_argument(
        "--order-id",
        required=True,
        help="Order ID to retrieve"
    )
    args = parser.parse_args()

    asyncio.run(main(args.order_id))
    