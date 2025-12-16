# MCP サーバの作成方法

MCP サーバの動作方法には主に 2 種類ある

1. stdio（標準入出力）
2. streamable_http（http サーバ）
3. SSE サーバ：

   Server-Sent Event で行われる。ブラウザとサーバの一方向の通信。streamable http に代替されるためここでは割愛。

   参考：[公式ドキュメント](https://github.com/modelcontextprotocol/python-sdk/tree/main?tab=readme-ov-file#sse-servers)

## stdio 　サーバ

stdin/stdout の標準入出力を使用してクライアントとサーバ間で通信を行う方式。
実装も最もシンプルでローカル実行のみが可能。
開発段階での動作検証などに向いている。

## streamable http サーバ

streamable http を使用した通信方式。
バックエンドは http サーバを立てて、クライアントでは http リクエストを行う形で stream なレスポンスを受信して使用することができる。
stdio よりは複雑だが別に難しいものではない。
実際にデプロイするときに向いている。

> 参考: [3 つのトランスポート方式の概要](https://qiita.com/nogataka/items/7fbeb58339703ec98a86#3%E3%81%A4%E3%81%AE%E3%83%88%E3%83%A9%E3%83%B3%E3%82%B9%E3%83%9D%E3%83%BC%E3%83%88%E6%96%B9%E5%BC%8F%E3%81%AE%E6%A6%82%E8%A6%81)

## クライアントから streamable_http で MCP サーバにアクセスする

[Writing MCP Clients](https://github.com/modelcontextprotocol/python-sdk/tree/main#writing-mcp-clients)
