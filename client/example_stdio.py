"""
MCPClientManager stdio transport の使用例
"""
import asyncio
import os
from mcp_manager import MCPClientManager
from mcp_manager.manager import MCPToolExecutor


async def example_stdio_basic():
    """stdio transportを使った基本的な使用例"""
    print("=== stdio transport 基本例 ===\n")

    # サーバースクリプトへのパスを取得
    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    # stdio transportを使用してMCPサーバに接続
    async with MCPClientManager.from_stdio(
        command="python3",
        args=[server_path]
    ) as manager:
        # 利用可能なツール一覧を取得
        tools = await manager.list_tools()
        print(f"利用可能なツール数: {len(tools)}")
        for tool in tools:
            print(f"  - {tool.name}: {tool.description}")

        print()

        # ツールを呼び出す
        result = await manager.call_tool("echo", {"message": "Hello from stdio!"})
        print(f"echoツールの実行結果: {result.content}\n")

        # 現在時刻を取得
        time_result = await manager.call_tool("get_current_time")
        print(f"現在時刻: {time_result.content}\n")


async def example_stdio_with_executor():
    """stdio transport + ToolExecutorの使用例"""
    print("=== stdio transport + ToolExecutor ===\n")

    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    async with MCPClientManager.from_stdio(
        command="python3",
        args=[server_path]
    ) as manager:
        executor = MCPToolExecutor(manager)

        # シンプルにツールを実行
        result = await executor.execute("echo", message="Hello from executor + stdio!")
        print(f"実行結果: {result}\n")

        # 複数のツールを順次実行
        calls = [
            {"tool": "echo", "args": {"message": "First call via stdio"}},
            {"tool": "echo", "args": {"message": "Second call via stdio"}},
            {"tool": "get_current_time", "args": {}},
        ]
        results = await executor.execute_multiple(calls)
        print("複数ツール実行結果:")
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result}")


async def example_backward_compatibility():
    """既存のHTTP interfaceが引き続き動作することを確認"""
    print("\n=== HTTP transport (後方互換性) ===\n")

    # 既存の使い方がそのまま動作する
    try:
        async with MCPClientManager("http://localhost:8000/mcp") as manager:
            tools = await manager.get_tool_names()
            print(f"HTTP経由で取得したツール: {tools}\n")

            result = await manager.call_tool("echo", {"message": "HTTP still works!"})
            print(f"実行結果: {result.content}\n")
    except Exception as e:
        print(f"HTTPサーバが起動していません（これは正常です）: {e}\n")


async def main():
    """すべての例を実行"""
    try:
        await example_stdio_basic()
        await example_stdio_with_executor()
        await example_backward_compatibility()

    except Exception as e:
        print(f"\nエラーが発生しました: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
