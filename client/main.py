import os
import argparse
import asyncio
from mcp_manager import MCPClientManager
from mcp_manager import mcp_session, mcp_session_http, mcp_session_stdio, MCPClientSupporter


async def main_http():
    async with mcp_session_http(server_url='http://localhost:8000/mcp') as session:
        res = await session.list_tools()
        tools = res.tools
        print('== executable tools ==')
        for tool in tools:
            print(tool.name, tool.description)

        sup = MCPClientSupporter(session=session)
        res = await sup.call_tool(name='echo', arguments={'message': 'hello'})
        print()
        print('== call tool "echo" ==')
        print(res)

        res = await sup.call_tool(name='get_current_time')
        print()
        print('== call tool "get_current_time" ==')
        print(res)


async def main_stdio():
    args = [
        os.path.join(
            os.path.dirname(__file__),
            '..',
            'mcp-server',
            'main.py'
        )
    ]
    async with mcp_session_stdio(command='python3', args=args) as session:
        res = await session.list_tools()
        tools = res.tools
        for tool in tools:
            print(tool)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='')
    parser.add_argument('-t', '--transport', default='http')
    args = parser.parse_args()

    if args.transport == 'http':
        asyncio.run(main_http())
    elif args.transport == 'stdio':
        asyncio.run(main_stdio())
