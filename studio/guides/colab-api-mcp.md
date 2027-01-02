# Colab through the Google Colab API MCP server (set up 2026-12-17)

This is a second way for Claude Code to use a Colab GPU, next to `colab-mcp`. Claude Code talks to Google's remote MCP
server at `https://colaboratory.googleapis.com/mcp`. That server can:
- list the runtime specs (GPUs) you are eligible for, then create, list and delete runtimes;
- open Jupyter sessions and run Python in them (`execute_code`);
- move files over HTTP with `get_runtime` → `connectionInfo`, so results can come straight to `D:\`.

It is the same consumer Colab service with the same tier (free, Pro or Pro+). **The free-Colab rules in `COLAB-PLAN.md`
still apply:**
- cells only;
- no SSH, tunnels or web UIs;
- `nvidia-smi` first;
- delete the runtime at the end.

The GCP project is used only for the login (OAuth client and quota project). Colab runtimes are not billed to it.

## Change of 2 January 2027: Personal mode

The sign-in now uses a new project made with Google's **Personal** mode (https://console.cloud.google.com/auth/overview/personal), with a Desktop app client and the Colab API switched on. The name of that project's ID stands in the token helper as `x-goog-user-project`. It needs no branding, no test users and no verification. Listing runtimes, making a T4 and running code were tested on that day. Google says that its sign-ins do not have the 7-day limit of Testing mode; we have not waited long enough to see it. The sections below describe the older project, which still works as a backup for 7 days at a time.

## What was set up

| Item | Value |
|---|---|
| GCP project | `ignou-final-year` (Colab API `colaboratory.googleapis.com` enabled) |
| OAuth client | Desktop app type, JSON downloaded by the owner. Keep it out of the repo and out of chat |
| OAuth consent | Google Auth Platform, publishing status **Testing**, owner's Google account added as a **test user** |
| Login folder | `%USERPROFILE%\.config\gcloud-colab` (separate gcloud config, so the default ADC file is not replaced) |
| Token helper | `C:\Users\user\.claude\colab-api\headers.ps1` |
| Claude Code server | `colab-api`, user scope, HTTP, with `headersHelper` |

## Setup steps (in order)

1. In the Cloud Console for the project, enable the Colab API:
   `gcloud services enable colaboratory.googleapis.com --project ignou-final-year`.
2. In **Google Auth Platform > Audience**, leave the publishing status on **Testing**. Under **Test users**, add the exact
   Google account that owns the Colab. Do not publish to production: the Colab scope would then need Google's
   verification.
3. In **Google Auth Platform > Clients**, create an OAuth client of type **Desktop app** and download its JSON.
4. In your own PowerShell window (a browser opens), log in with the Colab scope into the separate config folder:

   ```powershell
   $env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-colab"
   gcloud auth application-default login --client-id-file="C:\path\to\client_secret_xxx.json" --scopes="https://www.googleapis.com/auth/colaboratory,https://www.googleapis.com/auth/cloud-platform,openid,https://www.googleapis.com/auth/userinfo.email"
   ```

   On "Google hasn't verified this app", click **Continue**, then allow every permission.
5. The token helper (`headers.ps1`) prints the request headers with a fresh token each time Claude Code connects:

   ```powershell
   $env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-colab"
   $token = (gcloud auth application-default print-access-token 2>$null)
   if (-not $token) { exit 1 }
   @{ "Authorization" = "Bearer $token"; "x-goog-user-project" = "ignou-final-year" } | ConvertTo-Json -Compress
   ```

6. Register the server **from Git Bash**, not PowerShell (see the troubleshooting table):

   ```bash
   claude mcp add-json colab-api '{"type":"http","url":"https://colaboratory.googleapis.com/mcp","headersHelper":"powershell -NoProfile -ExecutionPolicy Bypass -File C:\\Users\\user\\.claude\\colab-api\\headers.ps1"}' --scope user
   ```

7. Check it: `claude mcp get colab-api` should say `✔ Connected`. In a session, `/mcp` reconnects it.

## Troubleshooting (what went wrong and the fix)

| Symptom | Cause | Fix |
|---|---|---|
| Tool calls return 403 `insufficient_scope`, `WWW-Authenticate` asks for `https://www.googleapis.com/auth/colaboratory`. `tools/list` still works | The token came from the normal `gcloud auth login`, which has `cloud-platform` but not the Colab scope | Log in with your own OAuth client and the Colab scope (step 4) |
| Browser: "Error 403: access_denied", "has not completed the Google verification process … can only be accessed by developer-approved testers" | The OAuth app is in Testing mode and the signed-in account is not a test user | Add that exact account under **Audience > Test users** (step 2), then run step 4 again |
| `claude mcp get`: "Incompatible auth server: does not support dynamic client registration" | The helper printed no token (not logged in yet, or the login expired), so Claude Code fell back to OAuth discovery, which Google does not support | Run step 4, then reconnect with `/mcp` |
| `claude mcp add-json` in PowerShell: "Invalid configuration: not a JSON object" | Windows PowerShell 5.1 strips the double quotes when it passes JSON to a native program | Run the command from Git Bash |
| `gcloud` in Git Bash: "Python was not found; run without arguments to install from the Microsoft Store" | On this PC, gcloud's launcher only finds Python from PowerShell | Run `gcloud` from PowerShell |
| It stops working about a week later | Google gives Testing-mode OAuth apps refresh tokens that expire after 7 days | Run step 4 again |

To test the endpoint by hand from PowerShell, run `tools/list` (no scope needed) and then `get_subscription` (needs the Colab scope):

```powershell
$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-colab"
$t = gcloud auth application-default print-access-token
$h = @{ Authorization = "Bearer $t"; "x-goog-user-project" = "ignou-final-year"; Accept = "application/json, text/event-stream" }
Invoke-WebRequest -Uri "https://colaboratory.googleapis.com/mcp" -Method Post -Headers $h -ContentType "application/json" -UseBasicParsing `
  -Body '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_subscription","arguments":{}}}'
```

## Using it

- Pick a GPU: `list_runtime_specs`, then `create_runtime` with an eligible spec and a new UUID as `requestId`. Reuse a
  runtime from `list_runtimes` instead of creating another.
- Run code: `create_session`, then `execute_code` with a new UUID as `executionId` for every call. A call is cut off
  after 600 s, but the code keeps running; repeat the identical call to reattach.
- Files: `get_runtime` gives `connectionInfo.url` and a token, valid for about an hour. Download with
  `GET {url}/files/content/...` and the header `X-Colab-Runtime-Proxy-Token`. Upload with `PUT {url}/api/contents/...`
  in pieces under 50 MB. Do not pass file bytes through tool calls.
- End: `delete_runtime` when the session is over. Deleting can't be undone, so save results first.
- Godot renders on the T4: `godot-on-colab.md`.
