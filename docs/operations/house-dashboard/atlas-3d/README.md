# House Atlas 3D

Before changing House, pick the behavior to preserve from [Design](DESIGN.md) and a matching check from [Performance](PERFORMANCE.md). Update the rule and its check together when a decision changes. Remove advice that no longer applies.

Home Assistant opens `custom:house-atlas-3d` at `/house-atlas/home`. Its controls operate real devices through the signed-in user's session. Append `?classic` to use the flat map. The standalone preview simulates commands but can show live weather and doorbell events. Open House → Test mode in the standalone `?ui` preview to change the sun, weather and device reports.

Rooms with a file in `rooms/` are modeled and lit in full; other rooms use the floor plan. When the doorbell sees someone, Chance sits by the door for ten minutes. For a package he stays until the door opens or two hours pass. Tap the parcel outside the front door or Chance’s “Package” bubble in the foyer to open the camera. Standalone benchmarks ignore doorbell events.

## Home Assistant release

The House Atlas theme enables shared WebGL lighting on the native menu, Settings overview and light controls once the card module loads. Other themes keep the stock surfaces. The integration follows Home Assistant's shadow roots, so check these three surfaces on frontend upgrades. Scroll the list and drag a dimmer: the highlights should move with the content and the touch light should fade on release or scroll cancellation.

The preview's `/glass.html` compares scrolling and dimming with and without the shader. It uses the Settings row styles and lighting with simulated data. Tap Start, keep the phone in one orientation for 20 seconds, then try the slider by hand. Look for `kind: "glass"` in the daily `metrics/` log. Width spread compares the widest and narrowest rows. Drift compares every row's position and size to the pane supplied to the shader, in CSS pixels. Frame gaps measure browser scheduling, not physical display latency.

With `PORT` set to the preview port, run `node capture/shot.mjs shots ./glass.mjs` after layout changes. Chromium can show perfectly aligned rows under floating browser controls. The check also compares the rows and action button with the rightmost usable edges observed in Lens on the Duo (382 of 466 CSS pixels closed, 597 of 669 open in portrait, 879 of 951 open in landscape). These are measured clearance limits, not a simulation of Lens. For browser or layout changes, run the test in Lens in all three layouts. Confirm the browser controls clear the rows and button as you scroll, and check that scroll width spread, final right edge spread and drift are all zero. Check the real Settings list separately: the benchmark uses simulated rows.

With the packed rooms in `dist/`, run `node build-ha.mjs ../dashboard.json`. Copy `ha-stage/media/local/atlas/` to `/media/atlas/` first. Only `ha-stage/local/atlas/` goes in `/config/www/atlas/`. Never publish the staging root. The loader checks the application bundle's SHA-384 integrity before running it. The bundle and model require authenticated media access.

Update module resource `1607c653e0a34b52b0394ace4c0af959` to `/local/atlas/house-atlas-3d.js?v=<sha256 prefix>` using the loader's first eight hash digits. Keep `house-atlas.js` registered for fallback. Verify both views signed in. Use `capture/ha.mjs` with a disconnected fixture for command checks.

Media filenames include a content hash, so only new files need copying. Keep the previous files on the server for open tabs. On secure origins the card keeps a separate browser cache per HA user and removes obsolete entries after the first frame. It stores the opening view without its gzip wrapper so returning users can skip decompression. Room detail stays compressed. The card checks the content hash on read and fetches missing or damaged files through HA. In DevTools, `performance.getEntriesByName("atlas:first-frame").at(-1).detail` shows the last startup, including HA media transfer bytes, cache hits, shader preparation and GPU uploads. `totalInflateMs` sums concurrent decompression times, so it can exceed elapsed time.

## Private inputs

This repository is public. `site/` (coordinates, survey, map data), `photos/` and `scan/` are ignored here and symlinked from `.amp/in/atlas3d/` in the main checkout. Photos and scans are for measuring and interpretation; models are always drawn clean.

### Matic maps

Before `build-ha.mjs`, fit each robot's scan to the walls in `dist/house.json`. Start from the previous private `matic.local.json`. For a first fit, give `main` and `second` each an approximate origin (`x` and `z` in plan inches) and `angle` in radians. From this directory on pod042, with both robots on their usual floors:

```sh
umask 077
out=../../../../.amp/in/matic
mkdir -p "$out"
HA_TOKEN=$(../../../../scripts/fnox-host get HOMEASSISTANT_API_KEY) sh py.sh tools/matic-fit.py "$out" > "$out/fit.json"
```

Check `main.png` and `second.png` in that directory. The red walls should follow the scan, especially at doors. The fit starts near the existing map origins. If a robot remaps from a different orientation, adjust its seed first. Copy the checked fit to `matic.local.json`. Only the authenticated house model gets the transforms. Keep scans, trails and the fit out of Git and the preview server's `dist/`.

The fit script gives a single rotation and translation per floor. Where several fixed surfaces disagree with that fit, compare them against the room scans before adding `regions` to the floor in `matic.local.json`. Each region translates by `dx`, `dz` in plan inches through `x ≤ start` and `top ≤ z ≤ bottom`. The offset falls to zero at `x = end` and over `margin` inches beyond either z edge. Overlapping offsets add. Check against separate runs, including rooms outside the correction. A fresh fit replaces these offsets. Don't carry them over to a different map.

Without a matching map or a recent fix Atlas uses the dock or the reported room. Tap a robot for the trail switch and **Recorded runs**. Home Assistant requires admin access for recordings. Replay leaves the robot alone and shows gaps where it lost track.

To check a fit independently, run `node tools/matic-clearance.mjs main <trail files...>` (or `second`) with distinct archived `runs/{entry_id}?trail={id}` JSON responses from the same map. `measured` counts poses that overlap the model. `swept` counts intervals where only the interpolation overlaps it. Neither proves an impact. The validator checks the body, wheels, neck and cleaning head separately against walls and selected fixed furniture. It assumes the pose is at body center and a four-inch kitchen toe recess, which we haven't measured. It skips door leaves and portable objects. Room counts include travel.

## Making it

| Step                                     | Command                                | Writes                                           |
| ---------------------------------------- | -------------------------------------- | ------------------------------------------------ |
| Measure the plans, light the plain rooms | `HA_TOKEN=… node bake.mjs`             | `model/house-before.json`, `dist/light.bin`      |
| Measure the land round the house         | `node bake-yard.mjs`                   | `dist/yard.json`                                 |
| Apply what the scan and photos corrected | `node patch-house.mjs`                 | `dist/house.json`, the lamps in `dist/light.bin` |
| Build the ceiling fan parts              | `sh py.sh model/fan.py`                | `dist/fan.glb`                                   |
| Build the Christmas tree                 | `sh py.sh model/tree.py`               | `dist/tree/`                                     |
| Check that this Blender works            | `sh py.sh tools/blender.py`            |                                                  |
| Draft of a room, about 35 s              | `sh bake-remote.sh ROOM 1024 48 --few` | `dist/ROOM/`, two sun positions                  |
| Final bake, about 10 min                 | `sh bake-remote.sh ROOM 1536 1024`     | `dist/ROOM/`, 57 sun positions                   |
| Pack what the page fetches               | `node pack.mjs`                        | `dist/packed/`                                   |
| Bundle the page                          | `sh build.sh`                          | `dist/index.html` and the scripts it names       |
| Serve it                                 | `PORT=… ./serve.sh`                    |                                                  |

`bake.mjs` also reads the measured sheets in `/mnt/black-box/docker/layout-studio`. Room bakes run on pod153's GPU in `~/scratch/atlas-bakes`, one folder per checkout. Full bakes take turns; drafts do not wait. Run `bake-yard.mjs` again after changing a height or outline in `rooms/front_yard.mjs` or `rooms/back_yard.mjs`. Both yards use the same grid, measured from the main floor. In plan coordinates one unit is an inch, `x` runs toward north and `z` toward east.

The basement takes a whole floor in one light map. Use `sh bake-remote.sh basement 4096 1024` for the final bake. The basement, covered deck and back yard share the window openings in `rooms/basement.mjs`. Bake all three if the windows move.

Tap the basement floor to open the room, or the lower deck boards to lift off the porch. The covered deck owns the joists and columns under both upstairs decks. Tap the back yard from the main floor to see both flights and the side path up past the condensers.

When pod153 already has a queue, `bake-colab.sh` bakes a room on a Google Colab GPU with the same arguments. Colab time is limited, so pod153 comes first.

1. Write a random token to `~/.config/atlas-colab-token`.
2. Through Executor's `google-colab` app, create an L4 runtime and run `colab-worker.py` in it, with `KEY_HASH` replaced by the token's SHA-256. It never returns while there is work, so let that call time out, then read its address from `/content/atlas/url` in a second session. If that file never appears, the tunnel hung: kill `cloudflared` there and run the cell again. The account got one GPU at a time; an L4 has the ray tracing cores that Cycles uses, an A100 does not.
3. Run `WORKER=https://… sh bake-colab.sh ROOM 1536 1024`. Several rooms can bake at once.

The worker receives the model code, the plan, the yard and the house's latitude, never photos, scans or the address. It gives the runtime back 15 minutes after its last request; delete it sooner when nothing is left to bake.

## Keeping Blender and the rest up to date

`pyproject.toml` lists the Python packages and `uv.lock` pins them, for pod042, pod153 and Colab alike. Run everything through `py.sh`: it installs or updates that machine's packages whenever `uv.lock` has changed, and the bake scripts carry the lockfile with them. Renovate proposes updates to `uv.lock` and `package-lock.json` once they are three days old. NumPy, SciPy, Pillow and the npm packages need nothing more.

Blender is the `bpy` package, and Renovate gives it a pull request of its own. Before merging one:

1. Run `sh py.sh tools/blender.py`. It bakes, denoises, unwraps and exports a small scene on any computer in a few seconds, without the house's private files, and fails if this Blender can't.
2. If the pull request couldn't refresh `uv.lock` because no wheel matches, the new Blender runs on another Python, since each release supports exactly one. Set `requires-python` in `pyproject.toml` to the version uv names, such as `==3.14.*`, change the Python in the root `mise.toml`'s `deps:update:uv` to match, run `uv lock --python 3.14` here, and do step 1 again.
3. If step 1 can't load the denoiser, Blender moved or renamed it. `model/denoise.py` is the only place that looks for it.

That proves Blender still works, not that rooms look the same. Rooms already baked keep their light and never need another bake for an update. Before the next room is baked for keeps, draft one on pod153 and compare it with the page: a cloud machine has neither the GPU nor the plan.

## Adding a room

[MODELING.md](MODELING.md) is the guide, and `sh new-room.sh ROOM` makes a checkout to work in, so several rooms can be modeled at once. A room is `model/ROOM.py`, which returns its surfaces, furniture and lamps, and `rooms/ROOM.mjs`, which tells the plan and the page about it. `house.py` builds the rest of the house around a room being baked so light enters and escapes correctly.

Its walls rise to its own ceiling when it opens. Each wall's height then follows the view: full while the viewer faces it, down to a low outline once they look over it, and a picture hung on a dropped wall goes with it. The rest of the floor sinks to its plan, so nothing stands between the viewer and the room.

## Two versions of a modeled room

Each bake writes a room twice. Floor views draw `far`, about 8,000 triangles with a 512-pixel light map; an open room draws `full`. The light version copies its lighting from the nearest surface of the full bake, so both always match and nothing is traced twice.

The page opens as soon as the main floor's rooms are in, then fetches the other floors and adds each one when all of its rooms are ready. Choosing a floor before that waits for it. Until then `floors.second` and `floors.basement` do not exist, so code that reaches from one floor to another has to allow for that.

## Getting it to a phone

A phone closes a page that holds about 1.5 GB, so the page fetches and keeps only what the moment needs.

- `pack.mjs` turns bakes into `dist/packed/`: merged meshes in meshoptimizer's coding, and one file per layer of light. It also works out ahead what the page would otherwise read from the light maps, such as the light round a pet. Names come from the contents, so browsers keep the files for good. `build.sh` names the scripts the same way and puts `rooms.json`, the plan and the yard inside the page's own, so run it after every pack. Nothing in it lowers quality; positions are rounded to a hundredth of an inch.
- `stream.js` fetches those files, has `unpack.js` undo them in a worker, and hands them to the graphics card a few milliseconds per frame.
- `Detail` in `room.js` asks for layers by what is lit. A lamp's layer arrives when it is first switched on and fades in; the garage's open-door layers wait until the door moves. Lamps of the open room are fetched into the browser's cache ahead of time.
- Bounced sunlight is blended from the four nearest traced positions once per six minutes of sun, a band at a time. At night none of it is fetched.
- `dress()` in `app.js` starts fetching a room at the tap and shows it once its mesh, lit lamps and sun are ready. While one is open the others are drawn in their light versions, dimmed, up to the height the floor view cuts them at. Closed rooms keep their full version until `KEEP` bytes are used up; then those closed longest ago go. Pets' full coats go with the room they are in.

A repeat visit asks the network for nothing before it draws: the files are kept, and the page starts from the last weather it saw and corrects it a moment later. Home Assistant lets browsers keep what is in `/local`, but its iPhone app has no service worker. The preview's portal forbids keeping anything, so there `sw.js` keeps the page and its files instead; it belongs to the preview only. After a new build it reloads the page once, and it does the same when the portal has signed the visitor out, because the portal then refuses every file until the page itself has been through it.

Judge speed in WebKit, not Chromium. Safari compiles a shader when something is first drawn with it, up to half a second each, so `warm()` in `app.js` draws once with each while nobody is touching the page. Safari keeps them for later visits, but a new build can start it over, so a bar fills over the sky while the first ones are built. A start that fails or takes over 15 seconds offers another try and reports itself. Safari can also let a worker with nothing to do sleep through a message for a second, which is why `unpack.js` keeps a timer going and light layers are undone on the page itself.

Everything that can fade is a see-through material, but `settle` in `app.js` draws what stands whole without blending, nearest first, so the graphics card works out only the surface in front. That is the largest single saving in a frame. A material that is see-through even at full opacity needs `userData.sheer`.

When idle on a floor, Atlas fetches detail for the room with the most light-map work, the last room that HA user opened there, and the breakfast nook when the Christmas tree is up. Inside a room it fetches the remaining lamp layers, then the ambient and sky layers for the two nearest rooms without loaded detail. A new room selection or a hidden page cancels that work. Data Saver skips it entirely.

Opening a room takes its graphics memory at the tap, before the camera moves, because growing or blanking it in flight drops frames. Meshes and light then go over in slices, and pets' pictures wait until the camera lands. Only the open room's shadow map is redrawn, and none at night.

### Watching how it runs

`meter.js` counts every frame the screen could have shown, by view, room and time of day, and notes hitches with what the page was doing, taps and how long the answer took, rooms that popped in after the camera stopped, late light, retries, new shaders, errors and lost 3D views. It sends them to the server every 20 seconds and when the page is left; `server.mjs` keeps a file a day in `metrics/` for a month. `node tools/perf.mjs [DAYS] [BUILD …]` sums them up by build and device.

`?bench` walks every room by day and night, then repeats the route and times each view at full sharpness. The second pass takes the median of three ten-frame batches. It waits for the GPU after every draw, so the timing bursts stutter by design and do not count as dropped frames. `PORT=… sh capture/webkit.sh` runs it in WebKit on pod153. `open`, `hop` and `ablate` in its place time each room's opening, count labels that jump while the view turns, and time a frame with one part taken away at a time.

`?bench=flights` runs just the backyard, covered deck and breakfast nook by day and night. Check the `camera` frame gaps for the two storey fades separately from `orbit` and the settled frame cost. The 3D view renders at up to 0.75 pixels per CSS pixel during flights that change storey visibility, then returns to full sharpness at rest.

The first pass uses whatever the browser already has. A warm opening needs no foreground file outside the preview cache between selecting the room and settling. Each `visit` records hits and misses, excluding speculative requests. Zero hits and zero misses means the data was already in memory. A miss may still hit the browser's HTTP cache. Check the counts on both passes before comparing timings. They say nothing about shader compilation or the separate HA cache.

## The interface over the house

`?ui` lays the interface in `ui.js` over the house; without it the page is as before. Every room has a small light switch, ringed in the color of its light. On the Duo cover and in unfolded landscape, the controls sit along the outer edge below the status icons. In unfolded portrait they sit at the bottom. Lights, climate, doors and devices open beside the rail or above the bar. Buttons are pinned to their place on the house, what shows is decided only once the view rests, and nothing glides.

A finger gets a button's name the moment it lands, plus the active scene if there is one. Lifting right away presses it. Resting on a room for half a second opens its scenes and lamps; resting on anything else, or sliding off, only looks, and names whatever the finger passes over. A mouse gets names by hovering and a room's lamps by right click. `node capture/shot.mjs shots ./ui.mjs` tests this with touches.

The lights sheet lists every room that has lights, always in the same place. A tap turns a room on in its usual scene for the hour, or off; a room with several scenes shows them beside it; holding one opens its scenes and lamps. Picking a scene lasts until the room is turned off. `controls/light.js` lights the sheet as it does a room's panel, in tiles that each count only the sources and panes near them, so a sheet can hold any number.

Dragging a brightness bar, color wheel or white temperature slider sends the lamp the latest setting while you hold it. Atlas waits at least 125 ms between previews and lets the previous request finish first. Lifting sends the final value. Cancelling after a preview asks each lamp to return to its starting setting.

## Lights that show several colors

The two floor lights, the wall washer, the TV strip, the strip behind the cloud painting and the porch's string of bulbs are baked one zone at a time. The bake keeps each zone's share of the light on every surface, so the page can color the zones separately without another trace. A state's `segments` lists five colors, matching Home Assistant's `_segment_1` to `_segment_5` entities.

The living room's Ambient light group includes `light.living_room_tv`. Hold the TV strip to adjust it separately. The [Hue Play gradient strip light Pro](https://www.philips-hue.com/en-us/p/lightstrips-philips-hue-play-gradient-strip-light-pro-100/046677611880) comes as a 4 m strip. The bridge reports 1,300 lumens and 28 pixels. The model assumes 3.5 m after cutting, starting at the lower left as you face the screen, crossing the top and ending at the lower right. The wall wash blends between two bakes as the mount moves. The strip can stay on with the screen off.

## Dynamic Hue scenes

While a dynamic scene plays, the Hue bridge reports its palette and speed but not the colors the lamps have reached, so neither the bridge nor Home Assistant can say what a lamp shows right now. `scenes.js` holds the palettes as the bridge stores them and walks each light through its scene's colors. The palette is right; the moment is a guess, and so is the pace, which was judged from two photos. A light's `scene` state turns this on, and choosing a color turns it off.

`ROOMS` in `scenes.js` lists each room's scenes and picks the usual one by the hour and whether the TV is on, as Home Assistant's scripts do. Rooms without scenes just turn on. A scene can also hold some of a room's lamps at one color, turn them on, or keep them off, while the rest drift.

## Styles of controls

The panel for an open room can be drawn in several styles, picked from the menu in its header and remembered on that device. Each style is one module in `controls/` with its own stylesheet; `controls/index.js` lists them and says what a module must export. `app.js` hands every style the same room, made of lights, fans, thermostats and scenes, and the same set of actions, so a new style only decides how things look and feel. Dropping one is deleting its files and its line in the list.

A style draws a room once and then moves what is there, so nothing blinks or loses its place. `motion.js` holds the springs all styles share: a value can be sent somewhere new halfway through a move without a jolt, follows a finger closely while dragged, and jumps straight there for people who ask their device for less motion. In Cards, touch shows as light and never as a change of size: holding a control makes its own lit part shine harder, and the ticks a handle passes cool slowly behind it. A lamp that dims is a slider with a power button; one that is only on or off is a single button.

`climate.js` holds the thermostat rules every style shares: which targets each mode has and the 3 °F the Nests keep between them. It also stands in for the thermostat's answer (heating, cooling or idle) while the page is simulated.

## Light in the controls

`controls/light.js` lights an open Cards panel from the controls themselves. A source is something visibly lit: the filled length of a bar, the bright line at its end, the lamp set in a switch, the tube and bead of the thermostat. Nothing follows the finger. Each control registers its sources and its panes of glass, and one shader works out the rest for every pixel:

- light falls off by inverse square from the nearest part of a source, so a bar throws a bar-shaped glow and a round bead a round one;
- inside its own pane light is trapped and carried sideways, so it reaches further than it does through air;
- a pane's near edge mirrors the source, and its far edges let the carried light out;
- the frosted panel scatters what lands on it more than clear glass does.

Shadows and light bouncing between panes are left out.

## Fitting the screen

Layout follows the shape of the space, never the device. A page wider than tall puts the panel at the side; a tall one brings it up from the bottom. Floors sit in a rail at the side, except on a page that is tall enough to spare the bottom edge. This follows Apple's guidance for iPhone Duo, whose closed screen is short and wide. `upright()` in `app.js` and the media queries in `index.html` have to agree.

Half folded, the panel keeps to its own side of the fold. That relies on the Viewport Segments API, which Safari 27.1 has only behind a feature flag, so by default a folded Duo gets the flat layout.

## Checking it

With the page served on `$PORT`, run one at a time:

```sh
node capture/shot.mjs shots ./checks.mjs   # gestures
node capture/shot.mjs shots ./controls.mjs # styles switch, thermostats answer
node capture/shot.mjs shots ./smooth.mjs   # frame gaps during each interaction; SLOW=4 slows the processor
node capture/shot.mjs shots ./poses.mjs    # nothing cut off or too small to tap, on Duo, slab phones and tablet
node capture/shot.mjs shots ./budget.mjs   # triangles, draw calls, download
NAME=mine HOUR=13 DATE=7-15 LINK=away node capture/shot.mjs shots ./measure.mjs   # seconds, bytes, memory and pauses on a simulated phone, room by room
node capture/shot.mjs shots ./fans.mjs     # fans turn, stop and answer the panel
node capture/shot.mjs shots ./scenes.mjs   # scenes drift, stop, and the lamp cards answer
node capture/shot.mjs shots ./heading.mjs  # the view keeps its heading between rooms, and a slow page ends up sharp
node capture/shot.mjs shots ./detail.mjs   # full detail only for the room that is open
node capture/shot.mjs shots ./tree.mjs     # the Christmas tree's season, and nothing left of it afterwards
ROOM=main_bedroom ONLY=open,night node capture/shot.mjs shots ./rooms.mjs   # named views of a room; at most four
ONLY=c-table,s-day node capture/shot.mjs shots ./lamps.mjs   # named views; at most four
```

`capture/night.mjs` stands where the photos in `photos/night/` were taken and renders the same lamps, for judging color and brightness.

`FILM=tokyo ROOM=living_room node capture/shot.mjs shots ./drift.mjs` writes 30 seconds of a scene as frames, 15 a second, for ffmpeg.

`node capture/shot.mjs shots ./walk.mjs` films a walk through four rooms and once round the living room, 30 frames a second.

`STYLE=cards node capture/shot.mjs shots ./film.mjs` films a finger using that style, 60 frames a second. It steps the page's clock frame by frame, so it shows the motion as designed and never drops a frame (`CLOSE=1` films only the grabs and ticks); only `smooth.mjs` and `?bench` say how a device keeps up.

## Trying a pendant

`sh pendants.sh 256 chronos-50,chaos-61 room,side night,day` renders candidates from `model/pendants.py` hanging where the living room fan is, into `shots/`. Each is built from its maker's line drawing and shines its published lumens; the log compares its share of light sent upward with the maker's IES file. These are still pictures, separate from the live page.

## Fans

The `fans` list in `rooms/ROOM.mjs` gives each fan's position, blade height, blade count, span, ceiling height and style. Dimensions are in inches. The living room uses `classic`, the main bedroom uses `drum`, both offices and the guest bedroom use `chains`, and the two screened porch fans use `bowl`.

## Pets

Mochi the cat and Chance the dog turn up in the places they like. `pets/` holds a rig for each, and its README says how to pose one for a new spot. Its shipped files go in `dist/pets/`: `pets.json` gives the room each pose is in, and the page fetches a pose's light version the first time the pet is there and its full one the first time that room is open, so a new spot needs neither a page change nor a room bake. `pets.js` draws each pet's day from the date: one to three hours in a spot, then either another spot or 20 to 50 minutes out of sight. Every screen in the house agrees on it. Add `?pets` to show every spot at once. The pets are lit live, from the light baked onto the furniture round them.

## The Christmas tree

It stands in the breakfast nook from the day after Thanksgiving through January 6; `treeStands` in `tree.js` is the only place that says so. `?date=12-26` or `?date=7-1` shows either season. A page left open reloads itself when the tree goes up or comes down.

The tree is not in the nook's bake. `model/tree.py` writes it as `dist/tree/full.glb` for the open room and `far.glb` for floor views, and the page lights it live and gives it its own shadows. Only the glow of its lights on the room is baked, as a layer like any other lamp's, traced with a stand-in tree that no other layer sees. Out of season the page drops its fixture, light, control and scene before anything is built, and never downloads it.

Hue scatters a scene's five colors over the string at random, so each bulb in `model/tree.py` has one of the five places in the light's `segments`, and the branches take color from the bulbs beside them. The room gets one color from all of them, weighted toward blue because that is how it looks in a photo with only the tree on.

## The garage

`garage.js` moves what moves there. The overhead door follows `cover.garage_door` at its real pace, 13 seconds up and 14.3 down, and stops wherever `current_position` says. Its button shows in the front yard as well as in the garage. Each car shows while its parking sensor is on. The charger's cable runs to the Tesla only while the car is both parked and plugged in, because the cable sensor belongs to the car and also reports other chargers.

The pickup reminder lights the cart dimly from noon the day before collection, then at full brightness from midnight until noon on pickup day. Recycling has a green lid and garbage a tan one. A strip under the lid casts baked light on the room.

## Credits

The Tesla is adapted from [Tesla M3 model](https://sketchfab.com/3d-models/tesla-m3-model-3a602469d7874d1397efa67182198705) by wintrez, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): refitted to a 2023 Model 3 Performance and repainted, with new materials, wheels, tires, spoiler and plates. Its body keeps all of the source model's detail. The license requires the credit, so the garage's panel shows it too; `credit` in a room file puts such a line there.
