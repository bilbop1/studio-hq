# Studio HQ

Walk down a row of offices. Each has a numbered sign, a status board and a screen for one short video. Change the JSON on the host and every connected room view refreshes within a polling cycle.

## First walk

Use Python 3.10 or later and Godot 4.5.1 standard. The server uses the Python standard library. In a new checkout run

```
python -c "from shutil import copyfile as cp; cp('hq_projects.example.json','hq_projects.json')"
python -m feed_server --check
python -m feed_server
```

In a second terminal run `godot --path client_godot ++ BASE`. Replace BASE with the exact printed address without a trailing slash. Use WASD to walk and arrow keys to look. Step back into the aisle to change offices. Press E to start or stop the nearest preview. Esc exits.

## Add a project

Edit hq_projects.json. Array order sets the office numbers. Use 1 to 40 entries. Each needs a name up to 32 characters, a status up to 120 characters and an existing folder relative to the config or absolute. For example

```json
{"projects":[{"name":"Prototype","folder":"work","status":"Check the opening","video":"cut.ogv"}]}
```

Create work first. Leave out video until you have an Ogg Theora preview of at most 32 MiB inside that folder. If you have FFmpeg, try `ffmpeg -i input.mp4 -an -c:v libtheora -q:v 5 work/cut.ogv` on your own footage.

Clients poll /projects every three seconds. The server returns board text and clip routes. It never lists folders. A changed list rebuilds the rooms and stops playback. A screen downloads the whole clip on demand. It uses a temporary file in Godot user data. Run one client per user profile. A crash can leave review.ogv there. Use silent previews.

## Another device

The feed listens only on loopback. Anyone with local access can read the boards and clips. Keep sensitive material out. To mirror the boards over an existing authorized SSH connection, run `ssh -N -L 127.0.0.1:LOCAL:127.0.0.1:HOSTPORT HOST` on the second machine. Substitute a free local port, the printed server port and your trusted SSH alias. Use the local forwarded address as BASE. Keep the tunnel private. Stop it and the feed with Ctrl+C.

Press R to toggle a shared review mark. GET /api/hq/sync returns the revision and reviewed names. POST JSON with name and a boolean reviewed to set a mark. All connected users can change marks. Use distinct stable names and one server per checkout. The host saves reviews.json locally. Camera position and playback stay local. Run python -m unittest -v for the feed tests. See [agent setup](AGENT-INSTALL.md). MIT licensed.
