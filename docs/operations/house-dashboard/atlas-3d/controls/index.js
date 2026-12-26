import * as cards from "./cards.js";
import * as sliders from "./sliders.js";

/**
 * Every style of room control the page can switch between; the first is the default. A style is one module:
 *   name                      what the switcher calls it
 *   render(host, room, act)   fills `host`, whose data-controls attribute is the key below, once for each room opened,
 *                             and returns { update, tint }
 *     update(room)            shows the same room after something changed, moving what is there instead of replacing it
 *     tint()                  recolors the lights, called on each frame while a scene drifts
 * `room.items` are lights, fans and thermostats; `room.scenes` are its Hue scenes. app.js builds both and `act`.
 * motion.js has the springs that keep every style moving alike.
 */
export const SETS = { cards, sliders };
