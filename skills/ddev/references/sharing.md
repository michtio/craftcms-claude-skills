# ddev: sharing a local site

## Sharing a Local Site

```bash
ddev share                     # Expose the project on a temporary public URL
```

Craft's MCP endpoint [5.12+] rejects `ddev share` hostnames (see `craft-mcp`).

`ddev share` defaults to the ngrok provider, which requires a free ngrok.com account and a configured ngrok auth token. (`cloudflared` is an alternative provider via `--provider=cloudflared`, no account required, but ngrok is the default.)
