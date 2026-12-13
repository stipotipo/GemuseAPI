# GemuseAPI

Turn your [muse.ai](https://muse.ai/) web account into an OpenAI-compatible API. Chat, generate images and video, and receive files muse creates — from any app that can already call OpenAI. Just change the `base_url`.

It also ships a ready-to-use chat UI at `/chat` and an admin console for accounts, tasks, and media.

> Unofficial project. Not affiliated with Meta or muse.ai. You are responsible for using it in line with the muse.ai terms of service.

Based on [Gebang-Studio/MusangAPI](https://github.com/Gebang-Studio/MusangAPI) (MIT), with additions: an MCP server, a scoped worker key, per-account pause/resume, and server-side workspace tools.

## How it works

muse.ai has no public API. GemuseAPI runs headless Chrome, signs in with your muse account cookies, and drives the muse web page over the Chrome DevTools Protocol. Replies are read directly from page events, so text, tables, and code blocks arrive intact. Each account runs in its own browser context, so several accounts can work at the same time.

## Features

- **OpenAI-compatible API**: `/v1/chat/completions` and `/v1/responses` (SSE streaming and non-streaming), `/v1/images/generations`, `/v1/images/edits`, `/v1/videos`.
- **Chat UI at `/chat`**: server-side history, Stop / Retry / Edit last message, tables and code, image attachments (button, paste, or drag), mobile layout. Message type is picked automatically; `/gambar`, `/video`, and `/chat` force a type.
- **Batch templates**: paste a numbered prompt list, confirm once, and each template becomes its own task (up to 3 running at once).
- **Files muse creates**: txt, zip, pdf, docx, csv, md, and json, downloadable via `/v1/files/…`.
- **Account pool**: multiple muse accounts at once, automatic rotation, per-account HTTP/SOCKS5 proxy, session keepalive, and per-account pause/resume.
- **Video failover**: an account refused for video because of its region is recorded, and the task moves to another account.
- **Admin console at `/admin`**: accounts, cookie import, tasks, media (single or ZIP download), API test, and endpoint docs.
- **Conversation memory**: follow-ups ("make a night version", "continue the video") reuse the last image or frame as reference, even across accounts.
- **Worker key**: a second API key scoped to chat, models, and workspace read/search. Admin, image, and video endpoints return 403 for it.
- **Workspace tools**: register server folders and list/read/search them over the API; edits are owner-key only and require an exact single match.
- **MCP server**: `mcp_server.py` exposes `muse_chat`, `workspace_list`, `workspace_read`, and `workspace_search` to MCP clients over stdio.

## Quick start

### Docker Compose

```bash
git clone https://github.com/stipotipo/GemuseAPI.git
cd GemuseAPI
cp .env.example .env        # set MUSE2API_KEY, or leave empty to auto-generate
docker compose up -d
```

Open `http://<server>:18610/chat`. If `MUSE2API_KEY` is left empty, the generated key is printed in the container log (`docker compose logs`).

### Without Docker (macOS / Linux)

Needs Python 3.10+, Chrome or Chromium, and `ffmpeg` (for video thumbnails).

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env
venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 18610
```

If Chrome is not found automatically, set `MUSE2API_CHROMIUM` to its path. On macOS: `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`.

### Behind a reverse proxy

Example systemd and Nginx configs live in `deploy/`. Behind a reverse proxy you **must** allow long requests, e.g. in Nginx:

```nginx
proxy_read_timeout 600s;     # video can take minutes
proxy_buffering off;         # keep chat streaming smooth
client_max_body_size 200M;   # reference image uploads
```

Caddy works too:

```
your-domain.example.com {
	reverse_proxy 127.0.0.1:18610
}
```

## Importing an account

1. Sign in to muse.ai in your browser.
2. Import the cookies one of these ways:
   - **Chrome/Edge extension (recommended)**: download it from Admin, Cookie tab (or the `extension/` folder). Open `chrome://extensions`, enable Developer mode, click Load unpacked, then fill in the server address and API key in the popup and import. On Android, Lemur Browser can sideload the extension zip directly.
   - **Tampermonkey userscript**: install `tools/muse2api_cookie_importer.user.js`.
   - **Manual**: paste the cookies in Admin, Accounts tab, Add account.
3. Click **Test** on the account in Admin to confirm the session is active.

Do not log out of muse.ai afterwards — that session is what GemuseAPI uses.

## API usage

Every endpoint except `/healthz`, `/readyz`, and `/v1/media/*` needs an `Authorization: Bearer <key>` header. Use the owner key (`MUSE2API_KEY`) for everything, or the worker key (`MUSE2API_WORKER_KEY`) for chat-only clients.

Models: `muse-spark` (chat), `muse-image` (images), `muse-video` (video). Popular names such as `gpt-4o`, `gpt-image-1`, or `sora` are mapped automatically.

```bash
curl http://localhost:18610/v1/chat/completions \
  -H "Authorization: Bearer $MUSE2API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"muse-spark","messages":[{"role":"user","content":"Hello"}]}'
```

### MCP server

```bash
GEMUSEAPI_URL=http://127.0.0.1:18610 GEMUSEAPI_KEY=<worker-key> python3 mcp_server.py
```

Point any MCP client at that command over stdio.

## Security notes

- Keep the server on a private network (for example Tailscale) unless you really need it public. If you do expose it, put it behind HTTPS, use long random keys, and rotate keys that have ever been shared or screenshotted.
- The worker key exists so everyday clients never hold admin power. Give clients the worker key, keep the owner key for the admin console.
- Account cookies are login credentials. Treat the `data/` directory like a password vault.

## License

MIT. Based on [Gebang-Studio/MusangAPI](https://github.com/Gebang-Studio/MusangAPI) by Gebang Studio; see `LICENSE`.
