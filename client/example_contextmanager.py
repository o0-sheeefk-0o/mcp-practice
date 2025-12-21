"""
@asynccontextmanager を使った実装の使用例
"""
import asyncio
import os
from mcp_manager.contextmanager_version import (
    mcp_session_http,
    mcp_session_stdio,
    mcp_client_http,
    mcp_client_stdio,
)


async def example_session_stdio():
    """セッションレベルAPI（低レベル）"""
    print("=== mcp_session_stdio (低レベルAPI) ===\n")

    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    # ClientSessionを直接扱う
    async with mcp_session_stdio("python3", [server_path]) as session:
        # セッションAPIを直接使用
        tools_response = await session.list_tools()
        print(f"ツール数: {len(tools_response.tools)}")
        for tool in tools_response.tools:
            print(f"  - {tool.name}: {tool.description}")

        print()

        # ツール実行
        result = await session.call_tool("echo", {"message": "Hello from session!"})
        print(f"結果: {result.content}\n")


async def example_client_stdio():
    """クライアントレベルAPI（高レベル）"""
    print("=== mcp_client_stdio (高レベルAPI) ===\n")

    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    # MCPClientでラップされた使いやすいAPI
    async with mcp_client_stdio("python3", [server_path]) as client:
        # シンプルなAPI
        tools = await client.list_tools()
        print(f"ツール数: {len(tools)}")

        tool_names = await client.get_tool_names()
        print(f"ツール名: {tool_names}\n")

        # ツール実行
        result = await client.call_tool("echo", {"message": "Hello from client!"})
        print(f"結果: {result.content}\n")

        # 現在時刻
        time_result = await client.call_tool("get_current_time")
        print(f"現在時刻: {time_result.content}\n")


async def example_comparison():
    """従来のクラスベースAPIとの比較"""
    print("=== API比較 ===\n")

    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    # @asynccontextmanager版 - よりシンプル
    print("[@asynccontextmanager版]")
    async with mcp_client_stdio("python3", [server_path]) as client:
        result = await client.call_tool("echo", {"message": "Contextmanager style"})
        print(f"  {result.content}\n")

    # クラスベース版（既存）- より柔軟
    print("[クラスベース版]")
    from mcp_manager import MCPClientManager
    async with MCPClientManager.from_stdio("python3", [server_path]) as manager:
        result = await manager.call_tool("echo", {"message": "Class-based style"})
        print(f"  {result.content}\n")


async def example_nested_context():
    """ネストされたコンテキストマネージャの威力"""
    print("=== ネストされたコンテキスト ===\n")

    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    # 複数のクライアントを同時に使用（自動クリーンアップ）
    async with mcp_client_stdio("python3", [server_path]) as client1:
        async with mcp_client_stdio("python3", [server_path]) as client2:
            result1 = await client1.call_tool("echo", {"message": "Client 1"})
            result2 = await client2.call_tool("echo", {"message": "Client 2"})

            print(f"Client1: {result1.content}")
            print(f"Client2: {result2.content}\n")

    # ここで両方のクライアントが自動的にクリーンアップされている


async def example_error_handling():
    """エラーハンドリングの簡潔さ"""
    print("=== エラーハンドリング ===\n")

    server_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "mcp-server",
        "main.py"
    )

    try:
        async with mcp_client_stdio("python3", [server_path]) as client:
            # 何か処理
            tools = await client.get_tool_names()
            print(f"ツール: {tools}")

            # 例外が発生しても...
            # raise ValueError("Something went wrong")

    except Exception as e:
        print(f"エラー発生: {e}")

    # ここでクライアントは自動的にクリーンアップされている
    print("クリーンアップ完了\n")


async def main():
    """すべての例を実行"""
    try:
        await example_session_stdio()
        await example_client_stdio()
        await example_comparison()
        await example_nested_context()
        await example_error_handling()

    except Exception as e:
        print(f"\nエラーが発生しました: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
