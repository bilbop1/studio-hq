# Install and prove a studio


## Prerequisites

1. Check python --version and godot --version. Resolve python3 or py -3 if needed. Install missing Python 3.10+ and Godot 4.5.1 standard through an approved verified distribution. Check its digest before launch. No pip dependencies or editor plugins are required.

## Install

2. Run python -m unittest -v in the checkout. Require green config, schema, refresh and byte range tests. Copy hq_projects.example.json to hq_projects.json only if missing. Verify git check-ignore hq_projects.json. Preserve existing projects.
3. Wire the user's authorized folders and board text. Keep footage outside the checkout. Use a short silent Theora file the user owns. Verify it decodes locally. Run python -m feed_server --check. Correct invalid fields and file locations in the local config.

## Verify

4. Start python -m feed_server and capture the printed URL. If a chosen port is busy, drop --port and refresh all client addresses. Never stop another listener. Fetch /projects and the selected video route. Require 200 for each. Fetch the video again with Range set to bytes=0-2. Require 206 and the same first three bytes. If no footage is available use a temporary generated color clip in a separate sample setup and report that limitation.
5. Run godot --path client_godot ++ BASE with the printed address. Verify room count, signs, movement, R review sync and E playback. In a disposable config edit a status and confirm it changes in the running scene. Restore the original setup. For requested remote use, follow the README tunnel procedure and verify on the other device too.

## Recovery

6. Stop test processes, repeat tests and check git status --short. Return the checks run, version numbers, HTTP results and any unavailable device or media. A headless run cannot prove visual quality. Leave unverified steps marked incomplete.
