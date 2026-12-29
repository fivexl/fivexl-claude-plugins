---
name: connect-mcp-gateway
description: Connect Claude Code to a remote MCP server that uses OAuth login with dynamic client registration, such as an AWS AgentCore Gateway with Amazon Cognito. Use when the user wants to add, test or fix a remote MCP server connection, or sees login or "needs authentication" problems with one.
---

# Connect Claude Code to a remote MCP server

Adding or removing an MCP server changes the user's Claude Code settings. **Show the exact command and get the user's yes before every
`claude mcp add` or `claude mcp remove`.** Never guess the server address and never ask for or paste tokens, client secrets or passwords.

## 1. Check the preconditions
- You have the server address from the user (for the `terraform-aws-agentcore-dcr` module it is the `gateway_mcp_url` output). It ends in `/mcp`.
  If you do not have it, ask. Do not guess.
- `claude --version` works. `claude mcp list` shows what is already configured (run it from the folder the user works in).
- Test the address without Claude Code. The server must answer `401` with a `WWW-Authenticate` header that points to its resource metadata:
  ```bash
  curl -s -i -X POST <address> -H 'Content-Type: application/json' -d '{}'
  ```
  Any other answer means the address or the server is wrong. Stop and tell the user.

## 2. Add the server
Use one entry with a short name, for every folder (user scope), then show the command and wait for the yes:
```bash
claude mcp add --transport http --scope user <name> <address>
```
Without `--scope user` the entry belongs only to the folder where the command ran (local scope), which is why a server can seem to be missing in other folders.

## 3. Log in
Ask the user to start `claude`, type `/mcp`, choose the server and authenticate. The tool registers itself first, so no client has to be created by hand.
The browser opens the server's login page (with Cognito: one button per login method, such as Google, GitHub or a company SAML login).
The login methods are chosen on that page. They are not separate servers.
When `/mcp` shows the server as connected, check that its tools are listed and try one.

## 4. If it fails
| What the user sees | Meaning | Do |
|---|---|---|
| The login page is skipped and the server is connected at once | The identity service remembers the browser session | Normal. Use a private window or delete the site data of the login domain to see the page again |
| "localhost refused to connect" after login | Claude Code closed its local listener after an earlier failed try | Close old tabs and try once more |
| A login button is missing | The client registered before that provider was added | Remove the entry and add it again, so it registers fresh |
| "Sign-in is limited to approved email domains" or similar | The server's own access rule refused the user | Not a connection problem. The operator of the server must allow the user |
| Server missing in some folders, or several names for one server | Entries made without `--scope user` are local to a folder | `claude mcp list` in each folder; remove extras with `claude mcp remove <name> -s local` (with the user's yes) |
| `/mcp` says "needs authentication" for a long time | Login was never finished | Authenticate again from `/mcp` |

## If this skill wasted your time
If a step here was unclear, missing or wasted effort, say so in one line and offer to file it with the `report-improvement` skill.
