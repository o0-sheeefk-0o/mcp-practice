"""
MCPClientManagerの使用例
"""
import asyncio
import traceback
import os
from mcp_manager import MCPClientManager
# from mcp_manager.manager import MCPToolExecutor


async def example_basic_usage():
    """基本的な使用例"""
    print("=== 基本的な使用例 ===\n")

    async with MCPClientManager(transport='http', server_url="http://localhost:8000/mcp") as manager:
        # 利用可能なツール一覧を取得
        tools = await manager.list_tools()
        print(f"利用可能なツール数: {len(tools)}")
        for tool in tools:
            print(f"  - {tool.name}: {tool.description}")

        print()

        # ツール名のみを取得
        # tool_names = await manager.get_tool_names()
        # print(f"ツール名一覧: {tool_names}\n")

        # 特定のツール情報を取得
        # echo_info = await manager.get_tool_info("echo")
        # if echo_info:
        #     print(f"echoツールの詳細: {echo_info}\n")

        # # ツールを呼び出す
        # result = await manager.call_tool("echo", {"message": "Hello, MCP!"})
        # print(f"echoツールの実行結果: {result.content}\n")

        # # 現在時刻を取得
        # time_result = await manager.call_tool("get_current_time")
        # print(f"現在時刻: {time_result.content}\n")


async def example_stdio_usage():
    async with MCPClientManager(transport='stdio', command='python3', args=[os.path.join(os.path.dirname(__file__), '..', 'mcp-server', 'main.py')]) as manager:
        await manager.list_tools()


async def example_tool_executor():
    """ToolExecutorを使った簡素化された使用例"""
    print("=== ToolExecutorを使った例 ===\n")

    async with MCPClientManager("http://localhost:8000/mcp") as manager:
        executor = MCPToolExecutor(manager)

        # シンプルにツールを実行
        result = await executor.execute("echo", message="Hello from executor!")
        print(f"実行結果: {result}\n")

        # 複数のツールを順次実行
        calls = [
            {"tool": "echo", "args": {"message": "First call"}},
            {"tool": "echo", "args": {"message": "Second call"}},
            {"tool": "get_current_time", "args": {}},
        ]
        results = await executor.execute_multiple(calls)
        print("複数ツール実行結果:")
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result}")


async def example_manual_connection():
    """手動で接続/切断する例"""
    print("\n=== 手動接続の例 ===\n")

    manager = MCPClientManager("http://localhost:8000/mcp")

    try:
        # 手動で接続
        await manager.connect()
        print("接続成功\n")

        # ツールを使用
        tools = await manager.get_tool_names()
        print(f"利用可能なツール: {tools}\n")

        result = await manager.call_tool("echo", {"message": "Manual connection test"})
        print(f"実行結果: {result.content}\n")

    finally:
        # 手動で切断
        await manager.disconnect()
        print("切断完了")


async def example_error_handling():
    """エラーハンドリングの例"""
    print("\n=== エラーハンドリングの例 ===\n")

    async with MCPClientManager("http://localhost:8000/mcp") as manager:
        # 存在しないツールの情報を取得
        nonexistent_tool = await manager.get_tool_info("nonexistent_tool")
        if nonexistent_tool is None:
            print("存在しないツールを検索: None が返されました\n")

        # 存在するツールを確認してから実行
        tool_names = await manager.get_tool_names()
        if "echo" in tool_names:
            result = await manager.call_tool("echo", {"message": "Checked before execution"})
            print(f"安全に実行: {result.content}\n")


async def main():
    """すべての例を実行"""
    try:
        # await example_basic_usage()
        await example_stdio_usage()
        # await example_tool_executor()
        # await example_manual_connection()
        # await example_error_handling()

    except Exception as e:
        traceback.print_exc()
        print(f"\nエラーが発生しました: {e}")
        print("MCPサーバが http://localhost:8000/mcp で起動していることを確認してください")


if __name__ == "__main__":
    asyncio.run(main())
