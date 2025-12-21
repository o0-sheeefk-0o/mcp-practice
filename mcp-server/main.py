"""
最小限のMCPサーバー実装
"""
import sys
import argparse
from mcp.server.fastmcp import FastMCP

# サーバーインスタンス作成
mcp = FastMCP("minimal-mcp-server")

# エコーツール定義


@mcp.tool()
def echo(message: str) -> str:
    """入力されたメッセージをそのまま返す簡単なツール"""
    return f"Echo: {message}"

# 日時ツール追加


@mcp.tool()
def get_current_time() -> str:
    """現在の日時を取得するツール"""
    from datetime import datetime
    now = datetime.now()
    return f"現在の日時: {now.strftime('%Y-%m-%d %H:%M:%S')}"


# メイン実行部分（直接実行する場合）
if __name__ == "__main__":
    arg_transport = 'stdio'

    parser = argparse.ArgumentParser()
    parser.add_argument('--transport')
    args = parser.parse_args()
    transport = args.transport

    if transport and transport == 'http':
        arg_transport = 'streamable-http'
    elif transport and transport == 'stdio':
        arg_transport = 'stdio'

    mcp.run(arg_transport)
