# House Atlas design

Someone opening House on a phone should recognize the room, see what needs attention and act without moving the camera. The miniature tells you where. The controls tell you what’s happening and what you can do about it. Either should make sense on its own.

Start with the task. For “turn down the kitchen lights”, the room, the scene and the brightness matter. The coordinates of the individual bulbs don’t. Keep the detail in the model and bring the controls forward as the task gets more specific.

## Make the house recognizable at two distances

At floor scale, preserve the outline, openings, furniture silhouettes, pools of light and landmarks you use to find your way. Isolate the selected floor. Keep the camera heading between rooms and frame the destination in the space left by the controls. Anchor markers to the house, choose which fit when the camera settles and fade the rest. An alert still needs a way in when its marker is hidden.

In a room, spend detail on the objects that distinguish it: the profile of a shade, the grain direction on a cabinet, the way a pet’s paws meet a cushion. Use the [modeling guide](MODELING.md) for construction. Measure against the plan and several landmarks. Check scans against photos, especially at mirrors, stairs and shared walls. Interpret the evidence, leave out temporary clutter and keep source imagery, scans and location data private.

- Give each shared boundary one owner. Walk through the join from both sides, including the floor above and the yard. As a wall drops, its trim, pictures and fixtures go with it. Furniture stays put. Orbit slowly through the cut to catch coincident faces, floating fragments and light leaks.
- Give an object its material before merging meshes. Reuse [finishes](finishes.js) by substance and surface treatment. A white towel, a porcelain sink and a painted door should separate under the same lamp. Move the camera to check the reflection. Keep a treatment when it reads at the distance where the object is used.
- Check moving parts through their full travel and in the neighboring view. Keep the mesh, shadow, attachment and light source together. Seasonal objects, their shadows and controls should appear and leave together.
- For robot clearance, compare recorded poses on the right floor and map against fixed geometry at the robot’s actual height. Check registration, missing samples and undercuts before moving furniture or walls. Leave the measured path alone. A model overlap isn’t evidence of an impact, and portable objects aren’t reliable landmarks.

## Light explains state

Use the local sun, season, weather and reported lamp states. Check a fixed camera and exposure in daylight with lamps off, at night with one fixture on, and in the room’s usual scene. Compare the source, the surface it lights and the spill through the next doorway. Distribute a fixture’s rated output across its emitters once, preserve the beam shape and apply actual dimming and zone colors. A diffuser should read as a luminous surface.

Keep rain, snow and reflections consistent with shelter. Compare a covered surface with an exposed one in the same frame. Keep the foreground legible in haze. For an estimated effect like the phase of a moving palette, use the reported palette and keep the estimate out of device status. A modeled fixture alone doesn’t imply a known state or a control.

## Give every action a predictable home

The floor is for quick actions and exceptions. Choose a floor directly or tap the current floor for its rooms. Rooms searches across floors. Entering from a directory raises the controls. Tapping the model leaves the room in view until you tap its name or right-click in the room. Controls expand from the bottom beside the model on desktop and below it on phones. Back goes up one level: fixture to the room’s lights, lights to room, room to its floor, either garden to Yard. Skip the list for a single light. Home returns to Main.

Matic and HomePod replace the current controls until you go back, leaving the map usable. Play or pause directly from the row. Tap the HomePod name for track controls and volume.

Group Lights and Devices by floor. Read across the plan from the back of the house toward the street, keeping rooms in place as states change. A name reveals scenes, the count reveals all the room’s lights together, and the power ring turns the room off or applies its usual scene for the current context. Respect an explicit scene choice until the user changes it or turns the room off. Show one fixture directly. Keep schedules, membership and capabilities with the [dashboard configuration](../dashboard.json).

| Gesture                                        | Result                                                                                                                                                  |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Touch a marker                                 | Show its name and useful context such as the active scene clear of the finger. A quick release acts once.                                               |
| Tap a physical light in a room                 | Toggle room power. In individual mode only, show fixture rings and toggle just the tapped light. Hold in either mode to inspect without switching.      |
| Hold a room’s light control                    | Open scenes and individual lamps without toggling. Offer the same detail by mouse and keyboard.                                                         |
| Slide off a marker or hold to inspect          | Follow the finger with names. Release without acting.                                                                                                   |
| Tap or drag a compact light row                | Tap to toggle. Drag horizontally to dim. Hold or right-click for full controls, including color where supported. Leave vertical scrolling to the sheet. |
| Tap or drag a full-size dimmer                 | Set the level at the finger, send intermediate levels during a drag and settle at release.                                                              |
| Cancel, lose the gesture or add another finger | Never transfer a press to another target. Clear feedback and discard uncommitted changes, including any linked values.                                  |

Use one large button for simple power. On adjustable controls distinguish power from level, including a remembered level while off. Keep thermostat targets within the device limits and the required separation (3 °F on the Nests). Show both values when one pushes the other. Coalesce steps, respect write order and reconcile with the latest HA report on cancellation, rejection or mode change.

Keep reported, pending and unavailable states distinct. A missing report cannot establish “Off”, “Secure” or “All idle”. Show what’s unknown, suppress commands that can’t succeed and recover on reconnect. Check the exact targets of whole-house actions, including ungrouped devices. Opening details, a doorbell image, a robot or a watering zone must never issue the device command. Show which robot or linked zones will run, the stop action and any time limit. Distinguish a still from live video and a last known location from a current fix.

## Use the same glass over the house and inside Home Assistant

Use Hanken Grotesk in Atlas and the system face in native HA. Start with the [page tokens](index.html) and the [generated HA theme](../house-atlas-theme.yaml). Copied City is the light palette and City Ruins the dark one. Let the house supply the color behind neutral frosted panes. Use strong foreground text for names and values, quieter text for context, amber for light, cool blue for cooling and warm red for heat or a warning. Pair color with words, shape or a selection mark. Check both palettes over bright windows and a dark room, then in grayscale.

Light comes from the visible fill, tick, bead or icon. Its shape, hue and intensity determine what reaches the rim and neighboring panes. Use the [shared lighting](controls/light.js) with the host’s actual geometry. Keep the face, hit area and glow together through scroll, resize and external updates.

Brighten the button or the part of the control under the finger on contact without changing its size. For a tap, act on release. During a drag, keep the displayed value, fill and glow at the finger without easing. Save springs for taps, release and external changes.

Hold anywhere on a lock or garage row for 500 ms to unlock or open. Keep the sweep linear and build the light toward its leading edge. A tap can lock, close or stop. Move the rim, face and glow together over a fixed target. A new press interrupts the rebound immediately.

On a lock, flash and rebound once when the command goes out. Show the destination icon with “Locking…” or “Unlocking…” until the bolt reports back. Only a report can establish “Secure”. If the command fails, pulse red twice and leave a question mark with the failure and last known state. Keep Stop available during garage travel and wait for the end of travel to rebound. With reduced motion, keep the same hold time and use steady highlights and text instead of flashes and movement.

Move a panel as one piece from a clear origin. Dismiss it faster than it opens. Let the next action interrupt the motion and redirect it from its current position. Honor reduced motion without delaying the final state.

HA owns its drawer, Settings, more-info dialogs, navigation and service calls. Decorate native controls only under the Atlas theme. Attach pointer-transparent lighting to the content that scrolls, leaving fixed shortcuts fixed. If HA changes its markup or refuses another graphics context, the native controls still need to work. Check theme changes, opening and closing dialogs, editor preview, leaving House and returning. Restore navigation on exit. Keep the [classic map](../README.md) usable independently of 3D startup.

## Fit the usable screen

Choose the rail, sheet and camera insets together from available space. A short wide screen can spare a side; a tall screen can spare the bottom. Account for HA chrome, safe areas and floating browser controls once. Keep a panel on one side of a reported fold and keep the ordinary layout usable without segment information. Recheck when the inset changes even if width doesn’t.

Keep controls where the user reached for them. Reserve space for changing labels, counts and status messages so a late report doesn’t move the next button. If the action under a finger changes or disappears, cancel the press.

Aim for 44 × 44 CSS pixels of usable touch area. A smaller glyph can have a larger target. Check where taps land between neighbors. Fit the present Lights overview without a scroll. When content grows, let it scroll before clipping labels or shrinking targets. Test a small and a regular phone, Duo cover, inner portrait and landscape, split view on both sides, tablet and desktop. Rotate with a sheet open. Inspect the first, middle and last rows on the device: perfectly aligned rows can still be under the browser buttons.

## Operate it without seeing the canvas

An agent using Browse should be able to find a room, choose a scene, adjust a named lamp and read back the result by role and name. Give repeated verbs and scenes enough room or device context to be unique. Expose selection, pressed state, units, value and availability. Hide duplicate painted faces from the accessibility tree. Keep focus through live updates and return it to the opener on dismissal.

Try that route on a disconnected fixture, using the accessibility tree and keyboard alone. Verify the resulting state and intercepted service payload. Repeat with the lamp off and the device unavailable. A selector click proves neither discoverability nor keyboard operation.

## Review the change where it shows

Use the [capture runner](README.md#checking-it) with the matching module below. Compare before and after at the same camera, light and viewport. For motion, show video including the interruption or reversal. Reverse a drag without pausing and check that the value, fill and glow change direction with the finger. Dismiss a panel while it opens and tap the next control immediately. Keep private references out of review material.

On the disconnected fixture, hold a button down while a report makes the row above it wrap. Check that the button stays put and release acts once. Repeat with the button’s own action changing from Unlock to Lock before release. Neither command should fire.

| Change                 | Start here                                                                                     | Also check                                                                                            |
| ---------------------- | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Model, finish or light | `rooms.mjs`, `night.mjs`                                                                       | Floor, detail, cutaway and neighboring room after repacking. Check [frame cost](PERFORMANCE.md).      |
| Input or state         | `ui.mjs`, `controls.mjs`, `scenes.mjs`, `capture/climate.test.mjs`                             | Tap, hold, drag, cancel, second finger, external update and rejected write.                           |
| Layout or glass        | `poses.mjs`, `glass.mjs`, `ha.mjs`                                                             | Real browser clearance, density change, dark and light, shader unavailable.                           |
| HA or device behavior  | `ha.mjs` plus the relevant `global`, `matics`, `sprinklers`, `fans` or `porch-history` capture | Intercept commands, disconnect and reconnect, then check native navigation and `?classic` separately. |

Keep a rule here only if you’d recommend it for a new change today. When the answer changes, replace the rule and its check together. Leave construction steps in the modeling guide, release steps in the README and experiments in the review.
