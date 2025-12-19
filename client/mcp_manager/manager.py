"""
MCP Client Manager
HTTP/stdio経由でMCPサーバと通信するための汎用的なマネージャークラス
"""
import asyncio
from typing import Any, Dict, List, Optional, Literal
from contextlib import asynccontextmanager

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.types import Tool, CallToolResult, Resource, Prompt

TransportType = Literal["http", "stdio"]


class MCPClientManager:
    """
    MCPサーバとの通信を管理する汎用クラス

    使用例 (HTTP):
        async with MCPClientManager("http://localhost:8000/mcp") as manager:
            tools = await manager.list_tools()
            result = await manager.call_tool("echo", {"message": "Hello"})

    使用例 (stdio - クラスメソッド):
        async with MCPClientManager.from_stdio("python", ["server.py"]) as manager:
            tools = await manager.list_tools()
            result = await manager.call_tool("echo", {"message": "Hello"})
    """

    def __init__(
        self,
        server_url: Optional[str] = None,
        *,
        transport: TransportType = "http",
        command: Optional[str] = None,
        args: Optional[List[str]] = None,
        env: Optional[Dict[str, str]] = None
    ):
        """
        MCPClientManagerの初期化

        Args:
            server_url: MCPサーバのURL (HTTP transport用)
            transport: トランスポートタイプ ("http" or "stdio")
            command: 実行するコマンド (stdio transport用)
            args: コマンドの引数リスト (stdio transport用)
            env: 環境変数 (stdio transport用)
        """
        self._transport = transport
        self._server_url = server_url
        self._command = command
        self._args = args or []
        self._env = env

        # 後方互換性: server_urlが渡された場合はHTTPとして扱う
        if server_url is not None and transport == "http":
            self._transport = "http"
            self._server_url = server_url

        # バリデーション
        if self._transport == "http" and not self._server_url:
            raise ValueError("server_url is required for HTTP transport")
        if self._transport == "stdio" and not self._command:
            raise ValueError("command is required for stdio transport")

        self._session: Optional[ClientSession] = None
        self._read_stream = None
        self._write_stream = None
        self._client_context = None

    @classmethod
    def from_http(cls, server_url: str) -> "MCPClientManager":
        """
        HTTP transportを使用するインスタンスを作成

        Args:
            server_url: MCPサーバのURL

        Returns:
            MCPClientManagerインスタンス
        """
        return cls(server_url=server_url, transport="http")

    @classmethod
    def from_stdio(
        cls,
        command: str,
        args: Optional[List[str]] = None,
        env: Optional[Dict[str, str]] = None
    ) -> "MCPClientManager":
        """
        stdio transportを使用するインスタンスを作成

        Args:
            command: 実行するコマンド (例: "python", "node")
            args: コマンドの引数リスト (例: ["server.py"])
            env: 環境変数

        Returns:
            MCPClientManagerインスタンス
        """
        return cls(transport="stdio", command=command, args=args, env=env)

    async def __aenter__(self):
        """非同期コンテキストマネージャのエントリー"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """非同期コンテキストマネージャのエグジット"""
        await self.disconnect()

    async def connect(self) -> None:
        """MCPサーバへ接続"""
        if self._session is not None:
            raise RuntimeError("Already connected to MCP server")

        try:
            # トランスポートタイプに応じてクライアントを作成
            if self._transport == "http":
                self._client_context = streamable_http_client(self._server_url)
                result = await self._client_context.__aenter__()
                self._read_stream, self._write_stream, _ = result
            elif self._transport == "stdio":
                server_params = StdioServerParameters(
                    command=self._command,
                    args=self._args,
                    env=self._env
                )
                self._client_context = stdio_client(server_params)
                result = await self._client_context.__aenter__()
                self._read_stream, self._write_stream = result
            else:
                raise ValueError(f"Unsupported transport type: {self._transport}")

            try:
                # セッションの作成と初期化
                self._session = ClientSession(self._read_stream, self._write_stream)
                await self._session.__aenter__()
                await self._session.initialize()
            except:
                # セッション初期化失敗時はクライアントコンテキストをクリーンアップ
                await self._client_context.__aexit__(None, None, None)
                raise
        except:
            # 例外発生時は状態をクリーンアップ
            self._session = None
            self._client_context = None
            self._read_stream = None
            self._write_stream = None
            raise

    async def disconnect(self) -> None:
        """MCPサーバから切断"""
        if self._session is not None:
            await self._session.__aexit__(None, None, None)
            self._session = None

        if self._client_context is not None:
            await self._client_context.__aexit__(None, None, None)
            self._client_context = None

        self._read_stream = None
        self._write_stream = None

    def _ensure_connected(self) -> None:
        """接続状態を確認"""
        if self._session is None:
            raise RuntimeError("Not connected to MCP server. Use 'async with' or call connect() first.")

    async def list_tools(self) -> List[Tool]:
        """
        サーバで利用可能なツール一覧を取得

        Returns:
            ツールのリスト
        """
        self._ensure_connected()
        tools_response = await self._session.list_tools()
        return tools_response.tools

    async def get_tool_names(self) -> List[str]:
        """
        サーバで利用可能なツール名の一覧を取得

        Returns:
            ツール名のリスト
        """
        tools = await self.list_tools()
        return [tool.name for tool in tools]

    async def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> CallToolResult:
        """
        指定したツールを呼び出す

        Args:
            tool_name: 呼び出すツール名
            arguments: ツールに渡す引数の辞書

        Returns:
            ツール実行結果
        """
        self._ensure_connected()

        if arguments is None:
            arguments = {}

        result = await self._session.call_tool(tool_name, arguments)
        return result

    async def get_tool_info(self, tool_name: str) -> Optional[Tool]:
        """
        特定のツールの詳細情報を取得

        Args:
            tool_name: ツール名

        Returns:
            ツール情報、見つからない場合はNone
        """
        tools = await self.list_tools()
        for tool in tools:
            if tool.name == tool_name:
                return tool
        return None

    async def list_resources(self) -> List[Resource]:
        """
        サーバで利用可能なリソース一覧を取得

        Returns:
            リソースのリスト
        """
        self._ensure_connected()
        resources_response = await self._session.list_resources()
        return resources_response.resources

    async def list_prompts(self) -> List[Prompt]:
        """
        サーバで利用可能なプロンプト一覧を取得

        Returns:
            プロンプトのリスト
        """
        self._ensure_connected()
        prompts_response = await self._session.list_prompts()
        return prompts_response.prompts


class MCPToolExecutor:
    """
    MCPツールの実行を簡素化するヘルパークラス
    """

    def __init__(self, manager: MCPClientManager):
        """
        MCPToolExecutorの初期化

        Args:
            manager: MCPClientManagerインスタンス
        """
        self.manager = manager

    async def execute(self, tool_name: str, **kwargs) -> Any:
        """
        ツールを実行し、結果を取得

        Args:
            tool_name: ツール名
            **kwargs: ツールに渡す引数

        Returns:
            ツール実行結果の内容
        """
        result = await self.manager.call_tool(tool_name, kwargs)
        return result.content

    async def execute_multiple(self, calls: List[Dict[str, Any]]) -> List[Any]:
        """
        複数のツールを順次実行

        Args:
            calls: [{"tool": "tool_name", "args": {...}}, ...] の形式のリスト

        Returns:
            各ツール実行結果のリスト
        """
        results = []
        for call in calls:
            tool_name = call.get("tool")
            args = call.get("args", {})
            result = await self.execute(tool_name, **args)
            results.append(result)
        return results
