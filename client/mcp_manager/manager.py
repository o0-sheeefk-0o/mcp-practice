from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Literal
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp import ClientSession, StdioServerParameters, types

TransportType = Literal['http', 'stdio']


class MCPClientManager:
    def __init__(self,
                 transport: TransportType = 'stdio',
                 server_url: Optional[str] = None,
                 command: Optional[str] = None,
                 args: Optional[List[str]] = None,
                 env: Optional[Dict] = None):
        # args
        self.transport = transport
        self.server_url = server_url
        self.command = command
        self.args = args
        self.env = env

        # Context variables
        self.client_context = None
        self.read_stream = None
        self.write_stream = None
        self.session = None

        if server_url is None and transport == 'http':
            self.server_url = server_url
            self.transport = 'http'

        if self.transport == 'http' and self.server_url is None:
            raise ValueError(
                'server url has to be specified when transport is http')

        if self.transport == 'stdio' and not self.command:
            raise ValueError(
                'command has to be specified when transport is stdio')

    @classmethod
    def from_stdio(cls, command: str, args: List[str], env: Optional[Dict] = {}):
        return cls(transport='stdio', command=command, args=args, env=env)

    @classmethod
    def from_http(cls, server_url: str):
        return cls(transport='http', server_url=server_url)

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()

    async def connect(self):
        try:
            # Client Context の初期化
            if self.transport == 'stdio':
                stdio_params = StdioServerParameters(
                    command=self.command, args=self.args, env=self.env)
                self.client_context = stdio_client(stdio_params)
                print('stdio client created')
                self.read_stream, self.write_stream = await self.client_context.__aenter__()

            elif self.transport == 'http':
                self.client_context = streamable_http_client(self.server_url)
                print('http client created')
                self.read_stream, self.write_stream, _ = await self.client_context.__aenter__()

            # Session の初期化
            try:
                self.session = ClientSession(
                    self.read_stream, self.write_stream)
                await self.session.__aenter__()
                await self.session.initialize()
            except Exception as e:
                await self.client_context.__aexit__(None, None, None)
                self.client = None
                raise

        except:
            self.client_context = None
            self.read_stream = None
            self.write_stream = None
            self.session = None
            raise

    async def disconnect(self):
        # Session クローズ
        if self.session is not None:
            await self.session.__aexit__(None, None, None)

        # Client Context のクローズ
        if self.client_context is not None:
            await self.client_context.__aexit__(None, None, None)

        self.read_stream = None
        self.write_stream = None

    def _ensure_connection(self):
        if self.session is None:
            raise RuntimeError('No Session is detected')

    async def list_tools(self):
        self._ensure_connection()
        result = await self.session.list_tools()
        tools = result.tools
        return tools


@asynccontextmanager
async def mcp_session(
        transport: Optional[TransportType] = 'http',
        server_url: Optional[str] = None,
        command: Optional[str] = None,
        args: Optional[List[str]] = [],
        env: Optional[Dict] = {}):

    # validation
    if transport == 'http' and not server_url:
        raise ValueError(
            'server url has to be specified when transport is http')

    if transport == 'stdio' and not command:
        raise ValueError(
            'command has to be specified when transport is stdio')

    client = None
    read_stream = None
    write_stream = None

    if transport == 'http':
        client = streamable_http_client(server_url)

    elif transport == 'stdio':
        params = StdioServerParameters(command=command, args=args, env=env)
        client = stdio_client(params)

    else:
        raise ValueError('weird transport detected')

    async with client as stream:
        if transport == 'http':
            read_stream, write_stream, _ = stream
        elif transport == 'stdio':
            read_stream, write_stream = stream

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            yield session


@asynccontextmanager
async def mcp_session_http(server_url: str):
    async with mcp_session(transport='http', server_url=server_url) as session:
        yield session


@asynccontextmanager
async def mcp_session_stdio(command: str, args: List[str], env: Optional[Dict] = {}):
    async with mcp_session(transport='stdio', command=command, args=args, env=env) as session:
        yield session


class MCPClientSupporter:
    def __init__(self, session: ClientSession):
        self.session = session

    async def list_tools(self):
        result = await self.session.list_tools()
        return result.tools

    async def list_resources(self):
        result = await self.session.list_resources()
        return result.resources

    async def list_prompts(self):
        result = await self.session.list_prompts()
        return result.prompts

    async def get_prompt(self, name: str, arguments: dict[str, str] | None = None):
        """
        get_prompt Usage

        prompt = await supporter.get_prompt(
            "greet_user", 
            arguments={"name": "Alice", "style": "friendly"}
        )
        """
        result = await self.session.get_prompt(name=name, arguments=arguments)

    async def call_tool(
            self,
            name: str,
            arguments: dict[str, Any] | None = None,
    ):
        result = await self.session.call_tool(name, arguments or {})
        return result.structuredContent["result"]
