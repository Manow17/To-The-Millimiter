# To The Millimiter

**[Play in your browser](https://manow17.github.io/To-The-Millimiter/)**

Drive a GS 300 from the driver's seat on a gridded concrete proving ground. Clear the gap from the kicker to the landing ramp, crawl the wave field, or drop into the 8 m pit (R gets you out). The dashboard gauges and mirrors work in real time. Press V to switch to a chase camera behind your own car.

## Controls

| Action | Input |
| --- | --- |
| Accelerate | W or ↑ |
| Brake, then reverse when stopped | S or ↓ |
| Steer | A and D or ← and → |
| Handbrake | Space |
| Look around | Drag or hold Q or E |
| Look over your shoulder | Shift + Q or E |
| Look down | C |
| Adjust field of view | + and − |
| Reset | R |
| Pause or resume | P |
| Mute or unmute | M |
| Fullscreen | F |
| Multiplayer | N |
| Third person | V or the chip in the top-right corner |

Use a modern browser with WebGL 2 and hardware acceleration. Click inside the game or press a driving key to enable audio. On a touchscreen, drag to look around. Steering buttons sit bottom-left and the gas, brake and handbrake bottom-right; slide a thumb between them without lifting.

## Multiplayer

Press N or click the chip in the top-left corner. Choose a name and paint, then create a room and send the invite link, or join with a friend's five-letter code. Up to 8 drivers share the proving ground, and cars collide.

It is peer to peer: browsers connect directly over WebRTC, and [Trystero](https://github.com/dmotz/trystero) uses public Nostr relays only to introduce them, so no game server exists. Each driver simulates their own car and streams its pose 20 times a second. Some strict corporate or mobile networks block direct connections.

## Run locally

From the repository root, run `python -m http.server 8317 --bind 127.0.0.1 --directory GS-Drive/dist` and open [the local game](http://127.0.0.1:8317/). The playable files are self-contained. Run `python pack_drive.py` to build a single offline HTML file. Other drivers appear as the Blender S140 exterior. After changing `Lexus GS 300 - S140.blend`, rebuild that model with `blender -b "Lexus GS 300 - S140.blend" --factory-startup --python GS-Drive/export_car.py`. The map comes from `Proving ground.blend`: rebuild it with `blender -b "Proving ground.blend" --factory-startup --python GS-Drive/export_map.py`. Faces steeper than about 72° are walls and the rest is drivable ground.

## Checks and deployment

Run `node GS-Drive/checks.mjs` for vehicle behavior on the map and `node GS-Drive/driver_checks.mjs 240` for the driver's movement and belt attachments.

GitHub Pages serves the root of the `gh-pages` branch. After committing changes on `main`, publish the game with `git subtree push --prefix=GS-Drive/dist origin gh-pages`.

See the [asset credits](GS-Drive/dist/credits.txt) and [Three.js license](GS-Drive/dist/THREE-LICENSE.txt).
