import * as cards from "./cards.js";
import * as sliders from "./sliders.js";

/**
 * Every style of room control the page can switch between; the first is the default. A style is one module:
 *   name                      what the switcher calls it
 *   render(host, room, act)   fills `host`, whose data-controls attribute is the key below, and returns a function
 *                             that recolors the lights in place, called on each frame while a scene drifts
 * `room.items` are lights, fans and thermostats; `room.scenes` are its Hue scenes. app.js builds both and `act`.
 */
export const SETS = { cards, sliders };
