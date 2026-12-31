# House Atlas performance

Time the trip from opening House to controlling a light, then the first trip into a detailed room. A cached dashboard can still make you wait for JavaScript, decompression, graphics uploads and the first draw. A smooth orbit can hide a freeze on entry. Measure both.

## What to aim for

| Task                            | Goal                                                                                                    | What to record                                                                                                              |
| ------------------------------- | ------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Open House on a good connection | About 3 s on first visit and 200 ms on return. These are dashboard goals, not room timings.             | Navigation to first useful picture and first working control. Also time the card alone so HA startup is visible separately. |
| Touch, drag, scroll or orbit    | Respond on the next frame. At 60 Hz that gives the whole frame about 16.7 ms.                           | Input to visible feedback, p95 frame interval, worst gap and count over 50 ms. Time HA confirmation separately.             |
| Enter a room                    | Have the correct detail and lighting ready by camera arrival.                                           | Tap to ready, time late, worst gap during flight and sharpness at rest. Separate first entry from reopening.                |
| Walk the house twice            | Settle at bounded memory, with no lost context, blank frame or growing backlog.                         | Peak and retained buffers and textures, closed detail, canceled work and retries.                                           |
| Scroll native glass             | Keep the illumination attached with zero relative drift and leave every action clear of browser chrome. | Row spread, source offset, usable edge and frame intervals with glass on and off.                                           |

## Reference measurements

These December 2026 samples have different clocks and workloads. Use them to choose a comparison, then run the unchanged build alongside the candidate. None certifies the current release.

| Environment                                           | Observation                                                                                                  | Scope                                                                                                       |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| Signed-in HA, Chromium, content-addressed release     | Cold 2.32 s, 9.2 MB of media and 372 ms of shader preparation. Repeat 1.36 s, 0 B and 0 ms respectively.     | Card startup to first draw. Even with no media transfer, the repeat visit leaves work to find.              |
| Physical iPhone, preview build `4b7f1e4b53b7`, Dec 30 | No late detail in 84 recorded opens. Nine of 44 timed views exceeded 16.7 ms, all at night. Slowest 38.2 ms. | One full tour. The cost pass forces GPU completion. It doesn’t measure the frame rate seen during the walk. |
| Physical Duo, Lens, shared glass benchmark            | 17 ms p95, 0 px row spread and 0 px drift on the cover and both inner orientations.                          | Simulated Settings and dimming workload. Check actual HA and browser clearance separately.                  |

## Keep the first picture small

1. Start with the visible floor and enough state to operate it. Bring in the other floors independently. If someone chooses a floor early, honor the latest request when it’s ready. Show progress that actually paints, and offer retry or the classic map if initialization fails or stalls.
2. Pack meshes and lighting offline. Name assets by content so a release changing one room can reuse the rest. Keep the app and household media behind HA authentication, verify the executable against the loader and isolate persistent reuse by user. A missing, evicted or unreadable cache entry must be recoverable from authenticated media.
3. Give visible requests priority over speculation. Fetch detail at the tap. Bring in the lights actually on, the relevant sun samples by day and open-door layers when needed. Prefetch into the browser cache in idle time, yielding to motion, visible work, data saving and a hidden page.
4. Test cold, immediate return, changed release and eviction separately. Record bytes on the wire, cache hits, inflate time, compile, warm-up and uploads. Concurrent work overlaps. Don’t add the phase totals to infer elapsed time. Check old tabs while a new bundle opens.

The [HA release](README.md#home-assistant-release) and the standalone preview use different loaders. In the HA host, inspect `performance.getEntriesByName('atlas:first-frame').at(-1).detail`. Its clock starts at `loadApp()` and stops at the first draw. It excludes earlier navigation and doesn’t prove the frame reached the display. Use a timed interaction or recording for that. Test refusal, a stalled request and a failed decode on the isolated HA fixture.

## Spend a frame on what’s visible

- Derive overview and detail from the same bake. Keep other rooms light while one opens. Allocate large resources before flight, unpack away from the interaction path, and upload in bounded slices. Keep the previous usable picture until its replacement is coherent. Cancel superseded work and release partially loaded resources.
- Bound recently closed detail by bytes. Check the [retention policy](app.js) with `detail.mjs`. Its allowance covers closed rooms only. Count the open room, overview, coats, shadows, render targets and other contexts when investigating peak memory. A compressed download size says little about that peak.
- Warm shader variants with a real draw in the relevant render state. WebKit can defer work past compilation. Yield between batches so input and progress paint. Measure the first use after a new build as well as steady motion.
- Draw opaque surfaces nearest first and blend only what needs it. Limit shadows, reflections and foliage to the views that use them. Refresh a cached reflection when its lighting changes, including when a flash ends. Check an unaffected room for extra passes.
- Redraw on visible change. Let quiet scenes sleep. Coalesce glass updates, restrict work to nearby light sources and stop animation when its cause ends. A reduced motion setting should settle immediately. Restore sharpness after motion, resize or a density change, even when the CSS dimensions stay the same. On a desktop at one pixel to a point, draw at two and drop to the screen’s own density once the frames prove slow. Thin foliage and edges crawl in motion otherwise.

When cost grows, isolate the pass, transfer or allocation first. Compare the [same view](DESIGN.md#review-the-change-where-it-shows) with one effect changed. Preserve the silhouette, light and material response at normal viewing distance. Judge an effect’s value in motion as well as in a still.

## Pick the smallest check that can catch the regression

Run captures one at a time from this directory with the [preview prepared](README.md#checking-it) and `PORT` set. For example, `node capture/shot.mjs shots ./detail.mjs` exercises interruptions and re-entry. Use the same revision of the assets unless the assets are the change.

For room controls, run `ui.mjs` to check map and directory entry, Back, fixture gestures and cancelled touches. Build the staged card and run `ha.mjs` to check service calls and focus through device updates without operating the house.

| Question                                  | Check                                                                                                                                                                                                                                                                                                                             |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Did the room or download grow?            | `budget.mjs` compares unique asset demand with actual encoded responses before and after the first draw and on entry to each room. It includes lamp requests and disables speculative room downloads. Use `measure.mjs` with `NAME`, `HOUR`, `DATE` and `LINK=home` or `LINK=away` for the same simulated route before and after. |
| Does it stay sharp and responsive?        | `heading.mjs`, `detail.mjs` and `smooth.mjs` for camera, residency and input. `film.mjs` steps a clock for visual comparison and cannot detect dropped frames.                                                                                                                                                                    |
| Is the first trip slow on Apple hardware? | From the preview host, run `sh capture/webkit.sh open` to time room entry in WebKit on pod153. Use `hop` for jumping labels and `ablate` to isolate frame cost. Confirm on the physical phone.                                                                                                                                    |
| Is the whole house affected?              | Compare `?bench` and `?bench=reverse` on the same device. Let it cool between runs. Keep the screen awake and note interruptions. Compare walkthrough gaps separately from the forced timing pass. Check whether a slow view stays slow when it comes first.                                                                      |
| Does glass add work?                      | Run `/glass.html` in each orientation. Compare scrolling and dimming separately, then check `glass.mjs` and the native drawer, Settings and light dialog. Include context refusal and rotation during use.                                                                                                                        |

For the preview, `node tools/perf.mjs 2` groups recent reports by build and device. Correlate hitches with input, upload, compilation, new light, retry and room arrival. Keep telemetry free of household payloads. For HA use the card mark and a browser trace. Check the [phone layouts](DESIGN.md#fit-the-usable-screen) affected by the change and include the wall tablet for shared rendering changes.

Report build and asset revision, engine, device, viewport, pixel ratio, cache and network conditions, scene, run count, median and worst case. Alternate before and after on the same device. If the difference is within run-to-run variation, report that. Keep a measured gain only when the visual and interaction checks still pass.

Replace a reference row when a comparable run better represents the product. Change a goal only when the task or its acceptable wait changes. Keep a technique only while you’d recommend it for new work today. When a browser or pipeline change removes the reason, rerun the affected case and remove the advice. Retain the behavior check if users still rely on it.
