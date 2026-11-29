# Saba

**A self-hosted AI assistant that runs locally or on your own server.**

Connect your own model provider or local model server, then use Saba from the browser, terminal ([TUI](./tui/README.md)), or messaging apps like Telegram and WhatsApp.

[What it does](#what-saba-does) · [Quick start](#quick-start) · [Screens](#webui-screens) · [Architecture](#how-it-works) · [Docs](#documentation-and-support) · [Issues](https://github.com/mikilezen/saba/issues)

<!-- <p align="center">
  <img src="./images/logo.png" alt="Saba AI" width="360">
</p> -->

<p align="center">
  <img src="./images/saba_mascot.gif" alt="Saba mascot" width="140">
</p>

<p align="center">
  <img src="./images/screens/webui-new-chat.png" alt="Saba WebUI chat workspace" width="900">
</p>

## What Saba does

- **Chat anywhere:** Start conversations in the WebUI, terminal, Telegram, or WhatsApp and pick them up later.
- **Read and edit files:** Work with local files and documents (PDF, Word, Excel, PowerPoint) inside your approved workspace.
- **Run tools with approval:** Enable shell, web, browser, MCP, skill, and scheduled automation tools when you need them.
- **Keep memory:** Save session history and selected long-term notes locally.
- **Pick any model:** Use hosted APIs, OpenAI-compatible gateways, or local servers like Ollama.
- **Ethiopian public services (`saba_et`):** Includes a separate Telegram-based assistant for Ethiopian service lookup; see [saba_et/README.md](./saba_et/README.md).

## Quick start

Requires **Python 3.11+**, **Git**, an AI provider key or local model server, and [uv](https://docs.astral.sh/uv/getting-started/installation/).

### Windows PowerShell

```powershell
uv sync
.\.venv\Scripts\saba.exe webui
```

### macOS or Linux

```bash
uv sync
./.venv/bin/saba webui
```

Open `http://127.0.0.1:8765`, go to **Settings > Models** to add a provider key or local server, and send `Hello!` in a new chat. Keep API keys and browser sign-in links private.

<details>
<summary>Other install options (pip without uv, Docker, or WebUI development)</summary>

### Install with Python and pip

**Windows PowerShell:**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\saba.exe webui
```

**macOS or Linux:**

```bash
python3.11 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install -e .
./.venv/bin/saba webui
```

Check the install with `saba --version` and `saba status`.

### Docker Compose

With Docker Desktop running:

```bash
docker compose up --build
```

Open `http://127.0.0.1:8765`. Stop with `docker compose down`.

### WebUI development and browser tests

Node.js and Bun are only needed when editing frontend code in `webui/`:

```bash
cd webui
bun install
bun run dev
```

For gateway-aware frontend development, run `saba webui --dev` from the repo root. To run frontend checks and Playwright tests:

```bash
cd webui
bun x playwright install chromium
bun run lint
bun run typecheck
bun run test
bun run test:browser
bun run build
```

</details>

## Good to know before running

- **Bring your own model:** Saba does not include an AI model or API key.
- **Review tool permissions:** Shell, browser, and file tools act on your machine; review permissions before enabling them.
- **Local by default:** Files stay in your workspace unless a tool or provider call sends them, and WebUI is bound locally (`127.0.0.1`)—configure auth before exposing it remotely.
- **Verify outputs:** Models can make mistakes; check important answers and generated code.

## How it works

1. You send a message from the WebUI, terminal UI, or a connected chat channel.
2. Saba's Python gateway sends the message and permitted context to your selected model.
3. If the model requests a tool, Saba checks permissions, runs it, and returns the result to the model.
4. The final reply streams back into the same conversation.

```mermaid
flowchart LR
    User((You)) --> WebUI["WebUI (React)"]
    User --> TUI["Terminal UI (TS)"]
    User --> ChatApps["Telegram · WhatsApp · etc."]

    WebUI -->|HTTP / WS| API["Gateway API"]
    TUI -->|WS / REST| API
    ChatApps --> Adapters["Channel adapters"] --> Bus["Message bus"]

    subgraph Gateway["Saba Python gateway"]
        API --> Bus
        Bus --> Loop["Agent loop"] --> Runner["Agent & tool runner"]
        Loop <--> State["Sessions & memory"]
        Runner --> Providers["Provider adapters"]
        Runner <--> Tools["Tools & permissions"]
        Tools --> Extensions["MCP · skills · plugins"]
    end

    Providers --> Models["Hosted or local models"]
```

Both the WebUI and terminal UI are clients of the same Python gateway—they do not run separate agent loops. `saba_et` is a standalone Ethiopia-focused app in this repository (see [its guide](./saba_et/README.md)).

## WebUI screens

<table>
  <tr>
    <td><strong>Channels</strong><br/><sub>Connect WebUI, Telegram, WhatsApp, and email.</sub><br/><img src="./images/screens/webui-channels.png" alt="Saba WebUI channels screen" width="440"></td>
    <td><strong>Plugins and tools</strong><br/><sub>Browse and manage local tools and extensions.</sub><br/><img src="./images/screens/webui-plugins.png" alt="Saba WebUI plugins and tools screen" width="440"></td>
  </tr>
  <tr>
    <td><strong>MCP tools</strong><br/><sub>Connect, import, and manage MCP servers.</sub><br/><img src="./images/screens/webui-mcp.png" alt="Saba WebUI MCP tools screen" width="440"></td>
    <td><strong>Skills</strong><br/><sub>Browse task skills and example prompts.</sub><br/><img src="./images/screens/webui-skills.png" alt="Saba WebUI skills screen" width="440"></td>
  </tr>
</table>

## Documentation and support

- [Quick start](./docs/quick-start.md) · [Configuration](./docs/configuration.md) · [Providers](./docs/providers.md)
- [WebUI guide](./docs/webui.md) · [Deployment](./docs/deployment.md) · [Troubleshooting](./docs/troubleshooting.md)
- [Python SDK](./docs/python-sdk.md) · [OpenAI-compatible API](./docs/openai-api.md) · [Development guide](./docs/development.md)
- [Report a bug](https://github.com/mikilezen/saba/issues/new?template=bug_report.yml)

Saba is released under the MIT License ([`LICENSE`](./LICENSE)). It is an independent project whose agent runtime builds on [HKUDS/Nanobot](https://github.com/HKUDS/nanobot), and is not an official project of the upstream maintainers.
