import { illuminate } from "./controls/glass.js";
import row from "./controls/glass.css" with { type: "text" };

const frost = `background:linear-gradient(135deg,#f2faff13,transparent 50%,#ffdeb90a),color-mix(in srgb,var(--house-atlas-pane) 64%,transparent)!important;
  backdrop-filter:blur(24px) saturate(175%);box-shadow:var(--ha-card-box-shadow)`;

// Follow just the HA components that can own this layer. HA mounts the dialog
// outside the dashboard and keeps the navigation drawer alive between routes.
export function installGlass() {
  const ha = document.querySelector("home-assistant");
  if (!ha) return;
  let active, layer, pending, controls = [], day;
  const styles = [], changes = new MutationObserver(schedule), values = new MutationObserver(() => layer?.redraw());
  const theme = new MutationObserver(schedule);
  theme.observe(document.documentElement, { attributeFilter: ["style"] });
  function schedule() { pending ??= requestAnimationFrame(sync); }
  function watch(root) {
    if (root) changes.observe(root, { childList: true, subtree: true, attributeFilter: ["open", "selected"] });
    return root;
  }
  function inside(root, selector) {
    const el = root?.querySelector(selector);
    if (el && !customElements.get(el.localName)) customElements.whenDefined(el.localName).then(schedule);
    return watch(el?.shadowRoot);
  }
  function css(root, text) {
    const style = document.createElement("style");
    style.textContent = text; root.append(style); styles.push(style);
  }
  function sync() {
    pending = undefined;
    changes.disconnect();
    const home = watch(ha.shadowRoot), main = inside(home, "home-assistant-main");
    const mode = getComputedStyle(document.documentElement).getPropertyValue("--house-atlas-glass").trim();
    const drawer = main?.querySelector("ha-drawer"), side = inside(main, "ha-sidebar");
    const menu = inside(watch(drawer?.shadowRoot), "wa-drawer")?.querySelector("dialog[open]");
    const adaptive = inside(home, "ha-more-info-dialog"), dialog = inside(adaptive, "ha-adaptive-dialog");
    const modal = inside(inside(dialog, "ha-bottom-sheet,ha-dialog"), "wa-drawer,wa-dialog")?.querySelector("dialog[open]");
    const info = inside(inside(adaptive, "ha-more-info-info"), "more-info-content");
    const lamp = inside(info, "more-info-light");
    const brightness = inside(lamp, "ha-state-control-light-brightness")?.querySelector("ha-control-slider");
    const toggle = inside(lamp, "ha-state-control-toggle")?.querySelector("ha-control-switch");
    const settings = inside(main, "ha-config-dashboard");
    const lists = [...settings?.querySelectorAll("ha-config-navigation") ?? []].map(el => inside(watch(el.shadowRoot), "ha-config-navigation-list")).filter(Boolean);
    const scroll = inside(settings, "ha-top-app-bar-fixed")?.querySelector(".top-app-bar-fixed-adjust");
    // The bottom shortcuts stay fixed when the navigation entries overflow.
    const nav = menu && side?.querySelector(".before-spacer");
    const menuRoot = nav && nav.scrollHeight > nav.clientHeight ? nav : side?.querySelector(".panels-list");
    const root = mode && (modal ? lamp?.querySelector(".controls") : menu ? menuRoot : scroll);
    const items = !root ? [] : modal ? [brightness ?? toggle].filter(Boolean) : (menu ? [root] : lists).flatMap(list => [...list.querySelectorAll("ha-list-item-button")]);
    const lightMode = mode === "light";
    if (active === root && day === lightMode && items.length === controls.length && items.every((el, i) => controls[i] === el)) return;
    layer?.remove(); values.disconnect();
    for (const style of styles.splice(0)) style.remove();
    active = root; controls = items; day = lightMode;
    if (!root || !items.length) return;
    if (modal) {
      css(modal.getRootNode(), `dialog[open] > .body { ${frost} }`);
      css(lamp, `.controls {position:relative;isolation:isolate}`);
      const el = items[0];
      values.observe(el, { attributes: true, attributeFilter: ["aria-valuenow", "aria-checked", "checked", "style"] });
      if (toggle?.shadowRoot) values.observe(toggle.shadowRoot, { subtree: true, attributes: true, attributeFilter: ["aria-checked"] });
      layer = illuminate(root, [{ el, level: () => ({ fraction: brightness ? brightness.value / 100 : Number(toggle.checked), rgb: lamp.host.stateObj?.attributes.rgb_color ?? [255, 176, 81] }) }], day);
    } else if (menu) {
      css(menu.getRootNode(), `dialog[open] { ${frost}; border-start-end-radius:28px;border-end-end-radius:28px }`);
      css(side, `:host {--sidebar-background-color:transparent;--sidebar-menu-button-background-color:transparent} .panels-list,.before-spacer {position:relative;isolation:isolate;color-scheme:${mode}} ${row}`);
      layer = illuminate(root, items.map(el => ({ el, icon: el.matches(".selected") && el.querySelector('[slot="start"]') })), day);
    } else {
      css(scroll.getRootNode(), `.top-app-bar-fixed-adjust {position:relative;isolation:isolate;background:var(--ha-panel-background);padding-top:25px!important} .top-app-bar {${frost}}`);
      // HA transitions card margins after measurement without resizing the rows.
      css(settings, `ha-card {transition:none!important;margin:10px 0!important;box-shadow:none!important;background:transparent!important;color-scheme:${mode}}`);
      for (const list of lists) css(list, row);
      layer = illuminate(root, items.map(el => ({ el, icon: el.querySelector(".icon-background") })), day);
    }
  }
  addEventListener("location-changed", schedule);
  addEventListener("resize", schedule);
  addEventListener("popstate", schedule);
  schedule();
}
