---
name: connect-mcp-gateway
description: Connect Claude Code (or Cursor) to a remote MCP server that uses OAuth login with dynamic client registration, such as an AWS AgentCore Gateway with Amazon Cognito. Use when the user wants to add, test or fix a remote MCP server connection.
---

# Connect Claude Code to a remote MCP server

Use this when the user has the address of a remote MCP server (for example the `gateway_mcp_url` output of the
`terraform-aws-agentcore-dcr` module) and wants to use its tools.

## Steps
1. Ask for the server address if you do not have it. It ends in `/mcp`.
2. Add it for every folder (user scope), with a short name:
   `claude mcp add --transport http --scope user <name> <address>`
   Without `--scope user` the entry belongs only to the folder where the command ran (local scope).
3. Tell the user to start `claude`, type `/mcp`, choose the server and authenticate.
   The browser opens the login page of the server (for the Cognito setup: Cognito's page with one button per provider,
   such as Google, GitHub or a company SAML login). The tool registers itself first, so no client has to be created by hand.
4. When `/mcp` shows the server as connected, check that its tools are listed, then test one tool.

## Check without Claude Code
- `curl -s -i -X POST <address> -H 'Content-Type: application/json' -d '{}'` must answer `401` with a `WWW-Authenticate` header
  that points to the resource metadata. A different answer means the address or the server is wrong.

## If it fails
- The login page is skipped and the server shows as connected at once: the identity service remembers the browser session. This is normal.
  Use a private window or delete the site data of the login domain to see the page again.
- "localhost refused to connect" after login: Claude Code closed its local listener after an earlier failed try. Close old tabs and try once more.
- A login button is missing: the client was registered before the provider was added. Remove the server entry and add it again.
- The server appears under several names or in only some folders: entries made without `--scope user` are local to one folder.
  List them with `claude mcp list` from the folder and remove the ones you do not need with `claude mcp remove <name> -s local`.
- Cursor: add `{"mcpServers": {"<name>": {"url": "<address>"}}}` to its `mcp.json` and log in when asked.

## Notes
- One MCP server is one entry. The login methods are chosen on the login page, they are not separate servers.
- Never paste tokens, client secrets or passwords into the chat.
