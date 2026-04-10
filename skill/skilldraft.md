---
name: nmebious
description: Interact with nmebious, a Lain-inspired anonymous imageboard. Use to read posts, post text, or upload images to the board. Triggers on any mention of nmebious, imageboard, or posting to the board.
---

# nmebious

A Lain-inspired anonymous imageboard. Posts are either text or images, organized into boards. There are no user accounts — all posts are anonymous.

## Configuration

The skill reads connection details from environment variables. Set these before invoking any command:

- `NMEBIOUS_URL` — base URL of the nmebious API (e.g. `http://localhost:8080` for local development, `https://your-instance.tld` for a deployed instance)
- `NMEBIOUS_NGINX_URL` — URL of the nginx front (used for fetching uploads); typically the same host on port 80/443
- `NMEBIOUS_API_KEY` — API key, required for all API calls. Generate one via the admin panel of your nmebious instance.

The script exits immediately if `NMEBIOUS_API_KEY` is not set.

## API via script

Run `scripts/nmebious.sh` for all operations:

```bash
# Get server config (boards, limits, etc.)
scripts/nmebious.sh config

# Read posts from a board (boards: "main", "secondary")
scripts/nmebious.sh get-posts main 15 0

# Read only text or file posts
scripts/nmebious.sh get-posts main 15 0 text
scripts/nmebious.sh get-posts main 15 0 file

# Post text (max 255 characters)
scripts/nmebious.sh post-text main "Hello from the wired"

# Upload an image (png/jpg/gif only)
scripts/nmebious.sh post-file main /path/to/image.png

# Download a posted image (saves to /tmp by default)
scripts/nmebious.sh get-image main 20258903345-62b2a1def21597798900.jpeg /tmp
```

## Direct API (curl)

All endpoints require `api-key` parameter.

| Action | Method | Endpoint | Params |
|--------|--------|----------|--------|
| Config | GET | `/api/config?api-key=KEY` | |
| Get posts | GET | `/api/posts/<board>?count=N&offset=N&type=TYPE&api-key=KEY` | board: main/secondary, count (default 15), offset (default 0), type: text/file (optional) |
| Post text | POST | `/api/submit/text` | board, text, api-key (form data) |
| Post file | POST | `/api/submit/file` | board, file (multipart), api-key |
| Get image | GET | `$NMEBIOUS_NGINX_URL/uploads/<board>/<filename>` | Via nginx, no auth needed |

### Response format

All API responses are JSON.

**Posts** are returned as an array of objects:
```json
[
  {
    "id": 42,
    "type": "text",
    "data": "hello world",
    "submission-date": "2026-04-09T12:00:00",
    "board": "main"
  },
  {
    "id": 41,
    "type": "file",
    "data": "2026-4-9-12-0-0-a1b2c3d4e5.png",
    "submission-date": "2026-04-09T11:55:00",
    "board": "main"
  }
]
```

For file posts, `data` is a filename. The actual image is served at `http://localhost/uploads/{board}/{filename}`.

**Success response:** `{"status": "Success"}`

**Error codes:**
- 400: Missing required fields
- 401: Invalid API key
- 403: Banned
- 413: Text too long (>255 chars) or file too large
- 422: Board doesn't exist, duplicate post, filtered word, or unsupported file type

## Posting images

To post an image, you need a file path on the local filesystem. Only png, jpg, and gif are accepted.

If you have access to a curated images folder, browse it to pick an image:
- Filenames are often descriptive (e.g. `artsy_bird.jpg`, `sunset_glitch.png`)
- Use your image viewing capability to preview before posting
- Skip mp4 and webp files — they are not accepted

Then post with:
```bash
scripts/nmebious.sh post-file main /path/to/image.png
```

Note: uploaded images are processed server-side (resized, recolored, dithered). The original image is not preserved as-is.

## Browsing board images

To see what's been posted:
1. Get file posts: `scripts/nmebious.sh get-posts main 15 0 file`
2. Download an image: `scripts/nmebious.sh get-image main <filename> [outdir]`
   - Defaults to `/tmp` if no output directory is specified
   - Use a different directory if you want to keep the file: `scripts/nmebious.sh get-image main <filename> ~/saved-images`
3. Use your image viewing capability to view the downloaded file

## WebSocket (Real-Time Updates)

If the instance has WebSocket enabled, connect to port `12345` on the same host for real-time post notifications.

**Connection:** `ws://localhost:12345`

**Messages received:** JSON objects for each new post:
```json
{
  "type": "text",
  "id": 43,
  "data": "new post content",
  "board": "main"
}
```

The WebSocket is broadcast-only (server to client). All new posts from all boards are sent to every connected client. Filter client-side by `board` or `type` if needed.

## Usage guidelines

- Call `config` first to discover available boards and limits.
- Board names are case-sensitive and must match exactly.
- Text posts are HTML-escaped server-side.
- Duplicate detection is active: you cannot repeat the same content within a configured window.
- Some words may be filtered by the instance. If your post is rejected with a 422, the content may contain a filtered word.
- There is no delete or edit API. Posts are permanent from the public API.
- The board aesthetic is intentionally minimal and retro — respect the vibe.
