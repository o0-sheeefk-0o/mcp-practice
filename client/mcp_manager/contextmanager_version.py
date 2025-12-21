"""
@asynccontextmanager を使ったMCPクライアント実装例
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional, List, Dict, Literal

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.types import Tool, CallToolResult

TransportType = Literal["http", "stdio"]


@asynccontextmanager
async def mcp_session(
    server_url: Optional[str] = None,
    *,
    transport: TransportType = "http",
    command: Optional[str] = None,
    args: Optional[List[str]] = None,
    env: Optional[Dict[str, str]] = None
) -> AsyncGenerator[ClientSession, None]:
    """
    MCPセッションを管理するコンテキストマネージャ

    使用例:
        # HTTP
        async with mcp_session(server_url="http://localhost:8000/mcp") as session:
            tools = await session.list_tools()

        # stdio
        async with mcp_session(transport="stdio", command="python3", args=["server.py"]) as session:
            tools = await session.list_tools()

    Args:
        server_url: MCPサーバのURL (HTTP transport用)
        transport: トランスポートタイプ ("http" or "stdio")
        command: 実行するコマンド (stdio transport用)
        args: コマンドの引数リスト (stdio transport用)
        env: 環境変数 (stdio transport用)

    Yields:
        ClientSession: 初期化済みのMCPクライアントセッション
    """
    # バリデーション
    if transport == "http" and not server_url:
        raise ValueError("server_url is required for HTTP transport")
    if transport == "stdio" and not command:
        raise ValueError("command is required for stdio transport")

    # トランスポート作成
    if transport == "http":
        client_context = streamable_http_client(server_url)
    elif transport == "stdio":
        server_params = StdioServerParameters(
            command=command,
            args=args or [],
            env=env
        )
        client_context = stdio_client(server_params)
    else:
        raise ValueError(f"Unsupported transport type: {transport}")

    # ネストされたコンテキストマネージャで自動クリーンアップ
    async with client_context as streams:
        # HTTPと stdio でストリーム数が違う
        if transport == "http":
            read_stream, write_stream, _ = streams
        else:
            read_stream, write_stream = streams

        # セッション作成と初期化
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            yield session


@asynccontextmanager
async def mcp_session_http(server_url: str) -> AsyncGenerator[ClientSession, None]:
    """
    HTTP transport用のヘルパー関数

    使用例:
        async with mcp_session_http("http://localhost:8000/mcp") as session:
            tools = await session.list_tools()

    Args:
        server_url: MCPサーバのURL

    Yields:
        ClientSession: 初期化済みのMCPクライアントセッション
    """
    async with mcp_session(server_url=server_url, transport="http") as session:
        yield session


@asynccontextmanager
async def mcp_session_stdio(
    command: str,
    args: Optional[List[str]] = None,
    env: Optional[Dict[str, str]] = None
) -> AsyncGenerator[ClientSession, None]:
    """
    stdio transport用のヘルパー関数

    使用例:
        async with mcp_session_stdio("python3", ["server.py"]) as session:
            tools = await session.list_tools()

    Args:
        command: 実行するコマンド (例: "python3", "node")
        args: コマンドの引数リスト (例: ["server.py"])
        env: 環境変数

    Yields:
        ClientSession: 初期化済みのMCPクライアントセッション
    """
    async with mcp_session(transport="stdio", command=command, args=args, env=env) as session:
        yield session


# ========================================
# ヘルパークラス（既存のMCPToolExecutorのような使い勝手を提供）
# ========================================

class MCPClient:
    """
    ClientSessionをラップしてより使いやすいAPIを提供
    """
    def __init__(self, session: ClientSession):
        self._session = session

    async def list_tools(self) -> List[Tool]:
        """ツール一覧を取得"""
        response = await self._session.list_tools()
        return response.tools

    async def get_tool_names(self) -> List[str]:
        """ツール名一覧を取得"""
        tools = await self.list_tools()
        return [tool.name for tool in tools]

    async def call_tool(self, tool_name: str, arguments: Optional[Dict] = None) -> CallToolResult:
        """ツールを呼び出す"""
        return await self._session.call_tool(tool_name, arguments or {})


@asynccontextmanager
async def mcp_client(
    server_url: Optional[str] = None,
    *,
    transport: TransportType = "http",
    command: Optional[str] = None,
    args: Optional[List[str]] = None,
    env: Optional[Dict[str, str]] = None
) -> AsyncGenerator[MCPClient, None]:
    """
    MCPClientをラップしたコンテキストマネージャ（より使いやすいAPI）

    使用例:
        async with mcp_client(server_url="http://localhost:8000/mcp") as client:
            tools = await client.list_tools()
            result = await client.call_tool("echo", {"message": "Hello"})

    Args:
        server_url: MCPサーバのURL (HTTP transport用)
        transport: トランスポートタイプ ("http" or "stdio")
        command: 実行するコマンド (stdio transport用)
        args: コマンドの引数リスト (stdio transport用)
        env: 環境変数 (stdio transport用)

    Yields:
        MCPClient: 使いやすいAPIを提供するクライアント
    """
    async with mcp_session(
        server_url=server_url,
        transport=transport,
        command=command,
        args=args,
        env=env
    ) as session:
        yield MCPClient(session)


@asynccontextmanager
async def mcp_client_http(server_url: str) -> AsyncGenerator[MCPClient, None]:
    """HTTP transport用のヘルパー"""
    async with mcp_client(server_url=server_url, transport="http") as client:
        yield client


@asynccontextmanager
async def mcp_client_stdio(
    command: str,
    args: Optional[List[str]] = None,
    env: Optional[Dict[str, str]] = None
) -> AsyncGenerator[MCPClient, None]:
    """stdio transport用のヘルパー"""
    async with mcp_client(transport="stdio", command=command, args=args, env=env) as client:
        yield client
