# To The Millimiter

**[Play in your browser](https://manow17.github.io/To-The-Millimiter/)**

Drive a GS 300 from the driver's seat, through an Italian hill town and the 16 km² of country around it, or across a concrete proving ground. The dashboard gauges and mirrors work in real time. Press V to switch to a chase camera behind your own car.

## Maps

Press B, or click Maps in the top-right corner, to open the departures board. Pick a destination and punch the ticket.

- **Borgo Vespro**: narrow cobbled streets, a piazza with a church and fountain, a market and a town wall with three gates. Outside them, 20 km of road run past vineyards, sunflowers, lavender and farms, over a viaduct, around a lake and up a mountain pass. 84 drivers in ten kinds of local car queue, indicate, give way and honk when you hold them up; on the open road they pick up speed and brake for the bends. Café tables, pots, cones and scooters go flying if you hit them, and the pigeons get out of your way.
- **Proving Ground**: clear the gap from the kicker to the landing ramp, crawl the wave field, or drop into the 8 m pit (R gets you out).

## Crashes

Every car is a ring of crush zones that spring back from a nudge, then fold for good. The zones follow the average of NHTSA barrier tests of 425 cars, so a 56 km/h barrier hit folds the nose by about half a metre, peaks at 56 g and bounces the car off at a sixth of its speed. At 5 km/h nothing stays bent.

- The dent sits where the hit was and is as deep as the energy says: a pole goes in further than a wall, and a small car loses against a big one. Your car, the traffic and your friends' cars all bend, and everyone in the room sees the same dents.
- Bonnets fold, glass cracks and bursts, lamps go dark, sparks fly, shards stay on the road and the airbags fire at about the speed they really would.
- Damage counts: a bent wheel pulls to one side and rubs, a tyre can go flat, and a broken radiator steams until the engine gives up. Traffic that is hit hard stays put with its hazards on.

The car cannot roll onto its roof. The mechanics are in `GS-Drive/dist/crash.mjs`, the bending of the bodywork in `GS-Drive/dist/dents.mjs`.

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
| Repair on the spot | X, square on a controller, or the Repair chip once the car is bent |
| Restart with a fresh car | R, or the Restart chip once the car is bent |
| Pause or resume | P |
| Mute or unmute | M |
| Fullscreen | F |
| Horn | H |
| Traffic on or off | T or the chip in the top-right corner |
| Change map | B |
| Multiplayer | N |
| Third person | V or the chip in the top-right corner |

Use a modern browser with WebGL 2 and hardware acceleration. Click inside the game or press a driving key to enable audio. On a touchscreen, drag to look around. Steering buttons sit bottom-left and the gas, brake, handbrake and horn bottom-right; slide a thumb between them without lifting.

## Multiplayer

Press N or click the chip in the top-left corner. Choose a name and paint, then create a room and send the invite link, or join with a friend's five-letter code. Up to 8 drivers share a map, and cars collide. The first driver's map counts for the whole room; if anyone picks another one, everybody travels along. In the town, the first driver's browser runs the traffic for all, and anyone can switch it on or off for the whole room.

It is peer to peer: browsers connect directly over WebRTC, and [Trystero](https://github.com/dmotz/trystero) uses public Nostr relays only to introduce them, so no game server exists. Each driver simulates their own car and streams its pose 20 times a second. Some strict corporate or mobile networks block direct connections.

## Run locally

From the repository root, run `python -m http.server 8317 --bind 127.0.0.1 --directory GS-Drive/dist` and open [the local game](http://127.0.0.1:8317/). The playable files are self-contained. Run `python pack_drive.py` to build a single offline HTML file. Other drivers appear as the Blender S140 exterior. After changing `Lexus GS 300 - S140.blend`, rebuild that model with `blender -b "Lexus GS 300 - S140.blend" --factory-startup --python GS-Drive/export_car.py`. The map comes from `Proving ground.blend`: rebuild it with `blender -b "Proving ground.blend" --factory-startup --python GS-Drive/export_map.py`. Faces steeper than about 72° are walls and the rest is drivable ground.

Borgo Vespro is modelled entirely by the scripts in `GS-Drive/town`. In that folder, with `blender` standing for `blender -b --factory-startup --python`:

| Command | Builds |
| --- | --- |
| `python textures.py` | the surface textures |
| `blender cars/<name>.py` | one traffic car, plus a preview sheet in `build/cars` |
| `blender people.py` | the drivers |
| `blender pack_cars.py` | `traffic.json` and both `traffic*.bin` files from all of the above |
| `blender town.py` | the town with its baked light (add `-- draft` for a quick, noisy bake) |

The country around it comes from `GS-Drive/land`, laid out in [LAYOUT.md](GS-Drive/land/LAYOUT.md). Run these in that folder, the last one after any of the others:

| Command | Builds |
| --- | --- |
| `python ground_textures.py` | grass, straw, soil, forest floor, rock and gravel |
| `python plant_textures.py` | leaves, needles and flowers |
| `blender plants.py` | 17 trees, bushes and crops, each in two or three levels of detail |
| `python sign_textures.py` | the road signs |
| `blender country.py` | farms, bridges, guardrails, signs and the petrol station |
| `python terrain.py` | the hills, roads and fields, and where everything stands (about four minutes) |

The sky, its clouds and the shadows they cast are made on the graphics card while you drive (`GS-Drive/dist/sky.mjs`).

## Checks and deployment

Run `node GS-Drive/checks.mjs` for vehicle behavior on both maps, the roads and the traffic in town and country, `node GS-Drive/crash_checks.mjs` for barrier, pole, car-to-car and 600 random crashes, and `node GS-Drive/driver_checks.mjs 240` for the driver's movement and belt attachments.

GitHub Pages serves the root of the `gh-pages` branch. After committing changes on `main`, publish the game with `git subtree push --prefix=GS-Drive/dist origin gh-pages`.

See the [asset credits](GS-Drive/dist/credits.txt) and [Three.js license](GS-Drive/dist/THREE-LICENSE.txt).
