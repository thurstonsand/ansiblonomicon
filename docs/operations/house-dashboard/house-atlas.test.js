// Browser contract checks. Pass a disconnected preview card and its hass fixture.
export async function checkThermostatControls(card, hass) {
  const calls = [];
  const fixture = {
    ...hass,
    states: structuredClone(hass.states),
    callService: async (...args) => calls.push(args),
  };
  const root = card.shadowRoot;
  const toggle = root.querySelector(".control-toggle");
  const wasOpen = toggle.getAttribute("aria-pressed") === "true";
  const zoneConfig = card.config.thermostats[0];
  const entity = zoneConfig.entity;
  const statusEntity = zoneConfig.statusEntity;
  const zone = root.querySelector('.zone[data-zone="0"]');
  const control = (field) => zone.querySelector(`[data-field="${field}"]`);
  const assert = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const settle = () => new Promise((resolve) => setTimeout(resolve, 750));
  const report = (state, attributes, statusAction = undefined) => {
    fixture.states[entity] = {
      entity_id: entity,
      state,
      last_changed: "2026-11-24T05:00:00Z",
      attributes: {
        min_temp: 50,
        max_temp: 90,
        current_temperature: 74,
        hvac_modes: ["off", "heat", "cool", "heat_cool"],
        ...attributes,
      },
    };
    if (statusEntity && statusAction !== undefined) {
      fixture.states[statusEntity] = {
        entity_id: statusEntity,
        state,
        last_changed: "2026-11-24T05:00:00Z",
        attributes: {
          hvac_action: statusAction,
        },
      };
    }
    card.hass = { ...fixture };
  };
  try {
    report(
      "heat_cool",
      { current_temperature: 69, target_temp_low: 73, target_temp_high: 76 },
      "heating",
    );
    if (!wasOpen) toggle.click();
    assert(
      control("temperature")?.hidden &&
        !control("target_temp_low")?.hidden &&
        !control("target_temp_high")?.hidden,
      "Heat/cool exposes separate lower and upper targets",
    );
    assert(
      zone.querySelector(".action").hidden &&
        zone.querySelector(".action").textContent === "",
      "Available thermostats omit temperature and HVAC status from the header",
    );
    assert(
      control("target_temp_low").dataset.role === "heat" &&
        control("target_temp_high").dataset.role === "cool",
      "Heat and cool rules carry distinct color roles",
    );
    assert(
      !control("target_temp_low").querySelector(".deadband-zone").hidden &&
        control("target_temp_low")
          .querySelector('.tick[data-temp="75"]')
          .classList.contains("oob") &&
        !control("target_temp_low")
          .querySelector('.tick[data-temp="74"]')
          .classList.contains("oob") &&
        !control("target_temp_high").querySelector(".deadband-zone").hidden &&
        control("target_temp_high")
          .querySelector('.tick[data-temp="68"]')
          .classList.contains("oob") &&
        !control("target_temp_high")
          .querySelector('.tick[data-temp="69"]')
          .classList.contains("oob"),
      "Heat and cool rules shade the unreachable 3°F deadband ends",
    );
    if (statusEntity) {
      assert(
        control("target_temp_low").classList.contains("active") &&
          !control("target_temp_low").querySelector(".active-span").hidden &&
          !control("target_temp_low").querySelector(".setpoint-value").hidden &&
          control("target_temp_low").querySelector(".setpoint-value")
            .textContent === "73°F" &&
          !control("target_temp_high").classList.contains("active") &&
          control("target_temp_high").querySelector(".active-span").hidden &&
          control("target_temp_high").querySelector(".setpoint-value").hidden &&
          control("target_temp_high").querySelector(".setpoint-value")
            .textContent === "",
        "Heating hvac_action highlights the heat rule, span, and inline target while hiding cool target text",
      );
      report(
        "heat_cool",
        { current_temperature: 77, target_temp_low: 71, target_temp_high: 74 },
        "cooling",
      );
      assert(
        !control("target_temp_low").classList.contains("active") &&
          control("target_temp_low").querySelector(".setpoint-value").hidden &&
          control("target_temp_high").classList.contains("active") &&
          !control("target_temp_high").querySelector(".active-span").hidden &&
          !control("target_temp_high").querySelector(".setpoint-value")
            .hidden &&
          control("target_temp_high").querySelector(".setpoint-value")
            .textContent === "74°F",
        "Cooling hvac_action highlights the cool rule, span, and inline target while hiding heat target text",
      );
      report(
        "heat_cool",
        { current_temperature: 73, target_temp_low: 73, target_temp_high: 76 },
        "idle",
      );
      assert(
        !control("target_temp_low").classList.contains("active") &&
          !control("target_temp_high").classList.contains("active") &&
          control("target_temp_low").querySelector(".setpoint-value").hidden &&
          control("target_temp_high").querySelector(".setpoint-value").hidden,
        "Idle hvac_action clears active highlights and hides inline target text",
      );
    }
    const valueNow = (field) =>
      control(field).querySelector('[role="slider"]').getAttribute("aria-valuenow");
    assert(
      valueNow("target_temp_low") === "73" &&
        valueNow("target_temp_high") === "76",
      "Each range target positions its slider at the reported temperature",
    );
    control("target_temp_low").querySelector('[data-step="-1"]').click();
    control("target_temp_high").querySelector('[data-step="-1"]').click();
    await settle();
    assert(
      JSON.stringify(calls) ===
        JSON.stringify([
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 72,
              target_temp_high: 75,
            },
          ],
        ]),
      "Debounced downward edits to both endpoints send one range payload",
    );
    assert(
      ["target_temp_low", "target_temp_high"].every((field) =>
        control(field)
          .querySelector('[role="slider"]')
          .getAttribute("aria-valuetext")
          .includes("setting"),
      ),
      "Both unacknowledged setpoints remain visibly pending",
    );
    report("heat_cool", { target_temp_low: 72, target_temp_high: 75 });
    assert(
      ["target_temp_low", "target_temp_high"].every(
        (field) =>
          !control(field)
            .querySelector('[role="slider"]')
            .getAttribute("aria-valuetext")
            .includes("setting"),
      ),
      "Reported range acknowledges the preview",
    );
    // Raising heat within the 3°F deadband auto-pushes cool and writes cool before heat.
    calls.length = 0;
    report("heat_cool", { target_temp_low: 71, target_temp_high: 75 });
    control("target_temp_low").querySelector('[data-step="1"]').click();
    control("target_temp_low").querySelector('[data-step="1"]').click();
    assert(
      valueNow("target_temp_low") === "73" &&
        valueNow("target_temp_high") === "76",
      "Raising heat within the deadband previews the auto-pushed cool setpoint",
    );
    await settle();
    assert(
      JSON.stringify(calls) ===
        JSON.stringify([
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 71,
              target_temp_high: 76,
            },
          ],
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 73,
              target_temp_high: 76,
            },
          ],
        ]),
      "Raising both setpoints writes cooling first so Matter accepts the deadband",
    );
    report("heat_cool", { target_temp_low: 73, target_temp_high: 76 });
    // Stepping back before commit restores a non-explicit auto-pushed companion.
    calls.length = 0;
    report("heat_cool", { target_temp_low: 71, target_temp_high: 75 });
    control("target_temp_low").querySelector('[data-step="1"]').click();
    control("target_temp_low").querySelector('[data-step="1"]').click();
    control("target_temp_low").querySelector('[data-step="-1"]').click();
    assert(
      valueNow("target_temp_low") === "72" &&
        valueNow("target_temp_high") === "75",
      "Stepping back before commit restores an auto-pushed companion",
    );
    await settle();
    assert(
      JSON.stringify(calls) ===
        JSON.stringify([
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 72,
              target_temp_high: 75,
            },
          ],
        ]),
      "Restored companion sends a single range payload without moving cool",
    );
    report("heat_cool", { target_temp_low: 72, target_temp_high: 75 });
    calls.length = 0;
    const slider = control("target_temp_low").querySelector('[role="slider"]');
    for (let i = 0; i < 8; i++)
      slider.dispatchEvent(
        new KeyboardEvent("keydown", {
          key: "ArrowRight",
          bubbles: true,
          cancelable: true,
        }),
      );
    await settle();
    assert(
      JSON.stringify(calls) ===
        JSON.stringify([
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 72,
              target_temp_high: 77,
            },
          ],
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 74,
              target_temp_high: 77,
            },
          ],
        ]),
      "Keyboard edits cap heat at scale high minus deadband while pushing cool to scale high",
    );
    report("heat_cool", { target_temp_low: 74, target_temp_high: 77 });
    // Lowering cool within the deadband auto-pushes heat down in a single call.
    calls.length = 0;
    control("target_temp_high").querySelector('[data-step="-1"]').click();
    await settle();
    assert(
      JSON.stringify(calls) ===
        JSON.stringify([
          [
            "climate",
            "set_temperature",
            {
              entity_id: entity,
              target_temp_low: 73,
              target_temp_high: 76,
            },
          ],
        ]),
      "Lowering cool within the deadband auto-pushes heat down in one call",
    );
    report("heat_cool", { target_temp_low: 73, target_temp_high: 76 });
    report("heat", { temperature: 70 });
    assert(
      !control("temperature").hidden &&
        control("temperature").dataset.role === "heat" &&
        control("temperature").querySelector(".setpoint-name").textContent ===
          "Heat to" &&
        control("target_temp_low").hidden &&
        control("target_temp_high").hidden,
      "Single-target heat mode hides range controls and carries heat role",
    );
    control("temperature").querySelector('[data-step="1"]').click();
    await settle();
    assert(
      JSON.stringify(calls.at(-1)) ===
        JSON.stringify([
          "climate",
          "set_temperature",
          {
            entity_id: entity,
            temperature: 71,
          },
        ]),
      "Heat mode retains the single-temperature payload",
    );
    report("heat", { temperature: 71 });
    report("cool", { temperature: 74 });
    assert(
      !control("temperature").hidden &&
        control("temperature").dataset.role === "cool" &&
        control("temperature").querySelector(".setpoint-name").textContent ===
          "Cool to" &&
        control("temperature").querySelector(".deadband-zone").hidden,
      "Single-target cool mode carries cool role, Cool to label, and no deadband shading",
    );
    report("heat", { temperature: 71 });
    calls.length = 0;
    control("temperature").querySelector('[data-step="-1"]').click();
    const mode = zone.querySelector(".hvac-mode");
    mode.value = "cool";
    mode.dispatchEvent(new Event("change", { bubbles: true }));
    await settle();
    assert(
      JSON.stringify(calls) ===
        JSON.stringify([
          [
            "climate",
            "set_hvac_mode",
            {
              entity_id: entity,
              hvac_mode: "cool",
            },
          ],
        ]),
      "Changing mode cancels an uncommitted target instead of sending it to the new mode",
    );
    for (const state of ["cool", "unavailable"]) {
      calls.length = 0;
      report("heat", { temperature: 71 });
      control("temperature").querySelector('[data-step="-1"]').click();
      toggle.click();
      report(state, { temperature: 69 });
      await settle();
      assert(
        calls.length === 0,
        `An incoming ${state} report cancels the draft even outside Control Room`,
      );
      toggle.click();
    }
    report("heat_cool", { min_temp: 75, max_temp: 77, target_temp_low: 75, target_temp_high: 77 });
    calls.length = 0;
    const cramped = control("target_temp_high");
    assert(
      cramped.querySelector('[data-step="-1"]').disabled &&
        cramped
          .querySelector('[role="slider"]')
          .getAttribute("aria-disabled") === "true",
      "Ranges narrower than the deadband disable adjustment",
    );
    cramped
      .querySelector('[role="slider"]')
      .dispatchEvent(
        new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true }),
      );
    await settle();
    assert(
      calls.length === 0,
      "An unadjustable range cannot send a temperature command",
    );
    report("heat_cool", { target_temp_low: 70, target_temp_high: 75 });
    control("target_temp_low").querySelector('[data-step="1"]').click();
    report("heat_cool", { target_temp_low: 70, target_temp_high: 72 });
    await settle();
    assert(
      calls.length === 0,
      "A changed companion endpoint that breaks the deadband cancels send",
    );
    report("unavailable", {});
    assert(
      !zone.querySelector(".action").hidden &&
        zone.querySelector(".action").textContent === "Unavailable" &&
        [...zone.querySelectorAll(".setpoint")].every((el) => el.hidden) &&
        zone.querySelector(".hvac-mode").hidden,
      "Unavailable thermostats show Unavailable in the header and expose no controls",
    );
    // Test map thermostat icon tinting and shared map dialog outside Control Room.
    if (card.controlRoom) toggle.click();
    const prevFloor = card.floorId;
    const placement = card.config.placements?.[entity];
    if (placement && card.floorId !== placement.floor) {
      root.querySelector(`[data-floor="${placement.floor}"]`)?.click();
    }
    const mapButton = root.querySelector(`[data-device="${entity}"]`);
    assert(mapButton, "Configured thermostat renders on its floor map");
    report(
      "heat_cool",
      { current_temperature: 69, target_temp_low: 71, target_temp_high: 75 },
      "heating",
    );
    assert(
      mapButton.style.getPropertyValue("--fixture-color") ===
        "var(--atlas-heat)" &&
        mapButton.getAttribute("aria-label").includes("heating") &&
        mapButton.title.includes("heating"),
      "Map thermostat icon tints ember red and reports heating while active",
    );
    report(
      "heat_cool",
      { current_temperature: 76, target_temp_low: 71, target_temp_high: 74 },
      "cooling",
    );
    assert(
      mapButton.style.getPropertyValue("--fixture-color") ===
        "var(--atlas-cool)" &&
        mapButton.getAttribute("aria-label").includes("cooling") &&
        mapButton.title.includes("cooling"),
      "Map thermostat icon tints steel blue and reports cooling while active",
    );
    report(
      "heat_cool",
      {
        current_temperature: 69,
        target_temp_low: 71,
        target_temp_high: 75,
        hvac_action: "heating",
      },
      "idle",
    );
    assert(
      mapButton.style.getPropertyValue("--fixture-color") ===
        "var(--atlas-heat)",
      "Primary entity hvac_action takes precedence over statusEntity",
    );
    report(
      "heat_cool",
      { current_temperature: 72, target_temp_low: 71, target_temp_high: 75 },
      "idle",
    );
    assert(
      mapButton.style.getPropertyValue("--fixture-color") ===
        "var(--atlas-muted)",
      "Idle map thermostat icon stays muted",
    );
    report("unavailable", {}, "heating");
    assert(
      mapButton.style.getPropertyValue("--fixture-color") ===
        "var(--atlas-error)",
      "Unavailable map thermostat icon uses error tint",
    );
    const moreInfos = [];
    const onMoreInfo = (e) => moreInfos.push(e.detail.entityId);
    card.addEventListener("hass-more-info", onMoreInfo);
    try {
      calls.length = 0;
      report(
        "heat_cool",
        {
          current_temperature: 69,
          target_temp_low: 71,
          target_temp_high: 75,
        },
        "heating",
      );
      mapButton.click();
      const dialog = root.querySelector(
        `dialog.thermostat-dialog[open][data-thermostat="${entity}"]`,
      );
      assert(
        dialog && moreInfos.length === 0,
        "Activating a map thermostat opens the shared House Atlas dialog instead of native more-info",
      );
      const dialogLow = dialog.querySelector('[data-field="target_temp_low"]');
      const dialogHigh = dialog.querySelector(
        '[data-field="target_temp_high"]',
      );
      assert(
        dialogLow.classList.contains("active") &&
          dialogLow.querySelector(".setpoint-value").textContent === "71°F" &&
          dialogHigh.querySelector(".setpoint-value").hidden,
        "Map thermostat dialog renders the active inline target and cues",
      );
      dialogLow.querySelector('[data-step="1"]').click();
      dialogLow.querySelector('[data-step="1"]').click();
      await settle();
      assert(
        JSON.stringify(calls) ===
          JSON.stringify([
            [
              "climate",
              "set_temperature",
              {
                entity_id: entity,
                target_temp_low: 71,
                target_temp_high: 76,
              },
            ],
            [
              "climate",
              "set_temperature",
              {
                entity_id: entity,
                target_temp_low: 73,
                target_temp_high: 76,
              },
            ],
          ]),
        "Map thermostat dialog enforces 3°F auto-push and Cool-before-Heat Matter write ordering",
      );
      report(
        "heat_cool",
        {
          current_temperature: 69,
          target_temp_low: 73,
          target_temp_high: 76,
        },
        "heating",
      );
      assert(
        !dialogLow
          .querySelector('[role="slider"]')
          .getAttribute("aria-valuetext")
          .includes("setting"),
        "Map thermostat dialog clears pending state on HA acknowledgement",
      );
      dialog.querySelector(".more-info").click();
      assert(
        !root.querySelector("dialog[open]") &&
          JSON.stringify(moreInfos) === JSON.stringify([entity]),
        "More controls closes the map thermostat dialog and opens native HA details",
      );
    } finally {
      card.removeEventListener("hass-more-info", onMoreInfo);
      if (card.floorId !== prevFloor)
        root.querySelector(`[data-floor="${prevFloor}"]`)?.click();
    }
    return "PASS: deadband auto-push, ordered Matter writes, color roles, active HVAC cues, map dialog & icon tint, range/single modes, mode-change cancellation and unavailable state";
  } finally {
    root.querySelector("dialog[open]")?.close();
    card.hass = hass;
    if (card.controlRoom !== wasOpen) toggle.click();
  }
}

export function checkActiveScenes(card, hass) {
  const states = structuredClone(hass.states);
  const fixture = { ...hass, states };
  const previous = card.roomId;
  const expect = (...names) => {
    card.hass = { ...fixture };
    const active = Array.from(
      card.shadowRoot.querySelectorAll('.scene-dock [aria-pressed="true"]'),
      (button) => button.textContent,
    );
    if (active.join() !== names.join())
      throw new Error(`${card.roomId}: expected [${names}], saw [${active}]`);
  };
  try {
    card.selectRoom("breakfast_nook");
    for (const id of ["light.breakfast_nook_blue_lamp", "light.breakfast_nook_yellow_lamp"]) {
      states[id].state = "on";
      Object.assign(states[id].attributes, {
        brightness: 255,
        color_mode: "color_temp",
        color_temp_kelvin: 2702,
      });
    }
    states["select.breakfast_nook_scene"].state = "Silent night";
    states["select.breakfast_nook_christmas_tree_scene"].state = "Nutcracker";
    expect("Evening lights", "Nutcracker");
    states["light.breakfast_nook_blue_lamp"].attributes.brightness = 254;
    expect("Nutcracker");
    states["select.breakfast_nook_christmas_tree_scene"].state = "unknown";
    expect();

    card.selectRoom("living_room");
    states["select.living_room_scene"].state = "Autumn gold";
    states["light.living_room_floor_lamps"].state = "on";
    states["light.living_room_front_right_floor_lamp"].state = "on";
    states["light.living_room_rear_center_floor_lamp"].state = "on";
    expect("Evening lights");
    states["light.living_room_front_right_floor_lamp"].state = "off";
    expect();
    states["select.living_room_scene"].state = "Tokyo";
    expect();
    states["light.living_room_rear_center_floor_lamp"].state = "off";
    states["light.living_room_floor_lamps"].state = "off";
    expect("Tokyo");
  } finally {
    card.hass = hass;
    card.selectRoom(previous);
  }
}

export async function checkThrowGestures(card) {
  const photo = document.createElement("div");
  // Synthetic pointers aren't in the browser's capture registry.
  photo.setPointerCapture = () => {};
  const actions = [];
  card.wireThrow(photo, 0, {
    onTap: () => actions.push("tap"),
    onThrow: () => actions.push("throw"),
  });
  const send = (type, pointerId = 1, clientX = 0, target = photo) =>
    target.dispatchEvent(
      new PointerEvent(type, { pointerId, isPrimary: pointerId === 1, clientX }),
    );
  for (const type of ["pointercancel", "lostpointercapture"]) {
    send("pointerdown");
    send(type);
    send("pointerup");
    send("pointerdown");
    send("pointermove", 1, 160);
    send(type, 1, 160);
    send("pointerup", 1, 160);
    if (photo.style.transform || photo.style.opacity)
      throw new Error("Interrupted throw did not restore the photo");
  }
  send("pointerdown");
  send("pointermove", 1, 160);
  send("pointerdown", 2, 0, document.body);
  send("pointerup", 1, 160);
  send("pointerup", 2, 0, document.body);
  send("pointerdown");
  send("pointerdown", 2);
  send("pointerup");
  send("pointerup", 2);
  if (actions.length) throw new Error("Interrupted photo gesture activated");
  send("pointerdown");
  send("pointerup");
  send("lostpointercapture");
  if (actions.join() !== "tap") throw new Error("Expected exactly one photo tap");
  send("pointerdown");
  send("pointermove", 1, 160);
  send("pointerup", 2);
  send("pointerup", 1, 160);
  if (actions.join() !== "tap") throw new Error("Throw fired before animation");
  await new Promise((resolve) => setTimeout(resolve, 350));
  if (actions.join() !== "tap,throw") throw new Error("Expected exactly one throw");
}

export async function checkMapControls(card, hass) {
  await checkThrowGestures(card);
  const calls = [];
  const fixture = {
    ...hass,
    states: structuredClone(hass.states),
    callService: async (...args) => calls.push(args),
  };
  const root = card.shadowRoot;
  const assert = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const findButton = (name, scope) => {
    const found = [...scope.querySelectorAll('button, [role="button"]')].find(
      (b) => b.getAttribute("aria-label") === name || b.textContent === name,
    );
    if (found) return found;
    for (const element of scope.querySelectorAll("*")) {
      if (!element.shadowRoot) continue;
      const nested = findButton(name, element.shadowRoot);
      if (nested) return nested;
    }
  };
  const button = (name) => {
    const found = findButton(name, root);
    assert(found, `Missing control: ${name}`);
    return found;
  };
  const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const close = async () => {
    button("Close controls").click();
    await pause(0);
  };
  const event = (target, type, options = {}) =>
    target.dispatchEvent(
      new PointerEvent(type, {
        bubbles: true,
        composed: true,
        button: 0,
        clientX:
          target.getBoundingClientRect().x +
          target.getBoundingClientRect().width / 2,
        clientY:
          target.getBoundingClientRect().y +
          target.getBoundingClientRect().height / 2,
        ...options,
      }),
    );
  card.hass = fixture;
  try {
    button("Main").click();
    await pause(50);
    const tree = "scene.breakfast_nook_christmas_tree_nutcracker";
    const selector = "select.breakfast_nook_christmas_tree_scene";
    fixture.entities = { ...fixture.entities };
    for (const id of [tree, selector])
      fixture.entities[id] = {
        entity_id: id,
        platform: "hue",
        device_id: "tree",
      };
    fixture.states[tree] = {
      entity_id: tree,
      state: "unknown",
      attributes: { name: "Nutcracker" },
    };
    fixture.states[selector] = {
      entity_id: selector,
      state: "Nutcracker",
      attributes: {},
    };
    card.hass = { ...fixture };
    card.selectRoom("breakfast_nook");
    assert(
      !button("Nutcracker").disabled,
      "A tree scene without an activation timestamp can play for the first time",
    );
    const nutcracker = button("Nutcracker");
    assert(
      nutcracker.ariaPressed === "true",
      "Hue can select a scene outside HA",
    );
    fixture.states[selector].state = "unknown";
    card.hass = { ...fixture };
    assert(
      nutcracker === button("Nutcracker") && nutcracker.ariaPressed === "false",
      "Losing the Hue scene clears its check without replacing the button",
    );
    fixture.states[tree].state = "unavailable";
    card.hass = { ...fixture };
    assert(button("Nutcracker").disabled, "An unavailable scene cannot play");
    card.selectRoom(null);
    await pause(50);
    button("Living Room").dispatchEvent(
      new KeyboardEvent("keydown", {
        key: "Enter",
        bubbles: true,
        composed: true,
        cancelable: true,
      }),
    );
    assert(
      root.querySelector(".room-stage"),
      "Room selection opens focus directly",
    );
    await Promise.all(
      [...root.querySelector(".detail-body").children].map(
        (element) => element.updateComplete,
      ),
    );
    const controlsText = [...root.querySelector(".detail-body").children]
      .map((element) => element.shadowRoot?.textContent || element.textContent)
      .join(" ");
    assert(
      controlsText.includes("Ambient light") &&
        controlsText.includes("Floor lamps") &&
        !root.querySelector("details"),
      "Existing groups are directly available without a dropdown",
    );
    assert(
      root.querySelector(".g-lights").hidden,
      "House-wide off is absent in a room",
    );
    const leftLight = fixture.states["light.living_room_floor_light_left"];
    const oldFriendlyName = leftLight.attributes.friendly_name;
    leftLight.attributes.friendly_name = "Obsolete compatibility name";
    card.hass = { ...fixture };
    assert(
      root
        .querySelector('[data-device="light.living_room_floor_light_left"]')
        .getAttribute("aria-label")
        .startsWith("Floor Light Left ·"),
      "Fixture labels use registry names, not compatibility friendly names",
    );
    leftLight.attributes.friendly_name = oldFriendlyName;
    button("Living Room: turn off all lights").click();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "turn_off",
          {
            entity_id: [
              "light.living_room_ambient_light",
              "light.living_room_floor_lamps",
            ],
          },
        ]),
      "Room off includes both living-room groups but no other room",
    );
    const livingLights = [
      "light.living_room_floor_light_left",
      "light.living_room_floor_light_right",
      "light.living_room_wall_wash_right",
      "light.living_room_front_right_floor_lamp",
      "light.living_room_rear_center_floor_lamp",
    ];
    for (const id of livingLights) fixture.states[id].state = "off";
    card.hass = { ...fixture };
    button("Living Room: turn on all lights").click();
    const roomOn = calls.pop();
    assert(
      roomOn[0] === "script" &&
        roomOn[1] === "turn_on" &&
        roomOn[2].entity_id === "script.living_room_lighting",
      "An unlit Living Room delegates daylight, time, and TV decisions to HA",
    );
    fixture.states[livingLights[0]].state = "on";
    card.hass = { ...fixture };
    button("Living Room: turn off all lights").click();
    assert(calls.pop()[1] === "turn_off", "A mixed room turns everything off");
    for (const id of livingLights) fixture.states[id].state = "unavailable";
    card.hass = { ...fixture };
    assert(
      button("Living Room: turn on all lights").disabled,
      "Unavailable room power is disabled",
    );
    for (const id of livingLights)
      fixture.states[id].state = hass.states[id].state;
    card.hass = { ...fixture };
    const light = [...root.querySelectorAll("button")].find((b) =>
      b.getAttribute("aria-label")?.startsWith("Floor Light Left ·"),
    );
    assert(light, "Living Room fixture is accessible by name");
    light.click();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "toggle",
          { entity_id: "light.living_room_ambient_light" },
        ]),
      "Tap toggles the existing group instead of only the selected bulb",
    );
    assert(calls.length === 0, "Tap sends one command");

    event(light, "pointerdown");
    await pause(500);
    event(light, "pointerup");
    light.dispatchEvent(new MouseEvent("click", { bubbles: true, detail: 1 }));
    assert(
      root.querySelector('dialog[open] input[aria-label="Brightness"]'),
      "Hold opens supported brightness controls",
    );
    assert(calls.length === 0, "Hold and trailing click never toggle");
    const brightness = root.querySelector('input[aria-label="Brightness"]');
    brightness.value = "37";
    brightness.dispatchEvent(new Event("input"));
    assert(calls.length === 0, "Dragging brightness does not send a command");
    brightness.dispatchEvent(new Event("change"));
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "turn_on",
          { entity_id: "light.living_room_floor_light_left", brightness: 94 },
        ]),
      "Brightness commits an uncalibrated 37% command",
    );
    const color = root.querySelector("ha-hs-color-picker");
    color.dispatchEvent(
      new CustomEvent("cursor-moved", { detail: { value: [217, 0.63] } }),
    );
    assert(
      calls.length === 0,
      "Moving around the color wheel sends no command",
    );
    color.dispatchEvent(
      new CustomEvent("value-changed", { detail: { value: [217, 0.63] } }),
    );
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "turn_on",
          {
            entity_id: "light.living_room_floor_light_left",
            hs_color: [217, 63],
          },
        ]),
      "Color wheel converts fractional saturation to HA percent",
    );
    await close();

    light.dispatchEvent(
      new KeyboardEvent("keydown", {
        key: "Alt",
        altKey: true,
        bubbles: true,
        composed: true,
      }),
    );
    light.blur();
    light.focus();
    assert(
      getComputedStyle(light).outlineStyle === "none",
      "Restoring pointer focus after app switching does not draw a ring",
    );

    event(light, "pointerdown");
    event(light, "pointermove", {
      clientX: light.getBoundingClientRect().x + 80,
    });
    await pause(500);
    event(light, "pointerup");
    light.dispatchEvent(new MouseEvent("click", { detail: 1 }));
    assert(
      !root.querySelector("dialog[open]") && !calls.length,
      "Scrolling cancels hold and toggle",
    );
    event(light, "pointerdown");
    event(light, "pointercancel");
    await pause(500);
    assert(
      !root.querySelector("dialog[open]") && !calls.length,
      "Pointer cancellation cancels hold",
    );

    event(light, "contextmenu", { cancelable: true });
    assert(
      root.querySelector("dialog[open]") && !calls.length,
      "Right-click opens controls without a toggle",
    );
    await close();
    light.dispatchEvent(
      new KeyboardEvent("keydown", {
        key: "F10",
        shiftKey: true,
        bubbles: true,
        composed: true,
        cancelable: true,
      }),
    );
    assert(
      root.querySelector("dialog[open]") && !calls.length,
      "Keyboard context shortcut opens controls",
    );
    await close();
    assert(
      root.activeElement === light,
      "Closing controls restores fixture focus",
    );
    assert(
      getComputedStyle(light).outlineStyle !== "none",
      "Keyboard focus remains visible",
    );

    button("Evening lights").click();
    await pause(0);
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "script",
          "turn_on",
          { entity_id: "script.living_room_evening_lights" },
        ]),
      "Room dock runs the existing combined script",
    );
    fixture.states["light.living_room_floor_light_left"].state = "unavailable";
    card.hass = { ...fixture };
    light.click();
    assert(!calls.length, "Unavailable light cannot toggle");
    assert(
      light.getAttribute("aria-label").includes("Unavailable"),
      "Unavailable is not presented as off",
    );
    button("← Main").click();
    await pause(50);
    assert(
      !root.querySelector(".g-lights").hidden,
      "House-wide off returns on the full map",
    );
    fixture.states["light.living_room_floor_light_left"].state = "on";
    card.hass = { ...fixture };
    const boundary = new DOMPoint(180, 195).matrixTransform(
      root.querySelector(".light-map").getScreenCTM(),
    );
    event(
      root.querySelector(
        '[data-device="light.main_bedroom_fluff_floor_lamp"]',
      ),
      "click",
      { detail: 1, clientX: boundary.x, clientY: boundary.y },
    );
    assert(
      !calls.length && root.querySelector("dialog[open]"),
      "Overlapping targets across a wall require a choice before acting",
    );
    const boundaryChoices = [...root.querySelectorAll("dialog[open] .fixture")];
    assert(
      boundaryChoices.length === 2 &&
        boundaryChoices.some((b) =>
          b.getAttribute("aria-label").includes("Main Bedroom"),
        ) &&
        boundaryChoices.some((b) =>
          b.getAttribute("aria-label").includes("Living Room"),
        ),
      "Cross-room choices retain accessible room identities",
    );
    assert(
      !root.querySelector("dialog header") &&
        !root.querySelector("dialog .muted"),
      "Lens has no header or instruction chrome",
    );
    const lens = root.querySelector("dialog");
    const lensRect = lens.getBoundingClientRect();
    assert(
      Math.abs(lensRect.width - lensRect.height) < 1 &&
        getComputedStyle(lens).borderRadius === "50%",
      "Chooser is a circular lens",
    );
    boundaryChoices
      .find((b) =>
        b.getAttribute("aria-label").startsWith("Floor Light Left ·"),
      )
      .click();
    await pause(0);
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "toggle",
          { entity_id: "light.living_room_ambient_light" },
        ]) && !root.querySelector("dialog[open]"),
      "Choosing across the wall operates only the selected light group",
    );
    const homepod = [...root.querySelectorAll(".fixture")].find((b) =>
      b.getAttribute("aria-label").startsWith("HomePod ·"),
    );
    event(homepod, "click", { detail: 1 });
    assert(
      root.querySelector(".local-zoom[open]"),
      "Ambiguous hit opens the local close-up",
    );
    assert(!calls.length, "Opening the chooser never operates a device");
    const choices = [...root.querySelectorAll("dialog[open] .fixture")];
    assert(
      choices.length === 2,
      "Only the overlapping bedroom pair is offered",
    );
    const lamp = choices.find((b) =>
      b.getAttribute("aria-label").startsWith("Thurston Fluff Lamp ·"),
    );
    const a = choices[0].getBoundingClientRect(),
      b = choices[1].getBoundingClientRect();
    assert(
      a.right <= b.left ||
        b.right <= a.left ||
        a.bottom <= b.top ||
        b.bottom <= a.top,
      "Zoom separates full touch targets without moving the original anchors",
    );
    lamp.click();
    await pause(0);
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "toggle",
          { entity_id: "light.main_bedroom_ambient_light" },
        ]),
      "Choosing the lamp toggles its existing bedroom group",
    );
    assert(
      !calls.length && !root.querySelector("dialog[open]"),
      "Selection dismisses the chooser",
    );
    card.hass = {
      ...fixture,
      callService: async () => {
        throw new Error("Test device rejected command");
      },
    };
    event(homepod, "click", { detail: 1 });
    root
      .querySelector(
        'dialog[open] [data-device="light.main_bedroom_thurston_fluff_lamp"]',
      )
      .click();
    await pause(50);
    assert(
      [...root.querySelectorAll('[role="alert"]')].some(
        (el) =>
          el.checkVisibility() &&
          el.textContent === "Test device rejected command",
      ),
      "A rejected chooser command remains visible after the chooser closes",
    );
    card.hass = { ...fixture };
    event(homepod, "pointerdown");
    await pause(500);
    assert(
      root.activeElement === root.querySelector("dialog[open]"),
      "Pointer hold focuses the dialog, not the Close button",
    );
    event(homepod, "pointerup");
    event(homepod, "click", { detail: 1 });
    root
      .querySelector(
        'dialog[open] [data-device="light.main_bedroom_thurston_fluff_lamp"]',
      )
      .click();
    await pause(0);
    assert(
      root.querySelector('dialog[open] input[aria-label="Brightness"]') &&
        !calls.length,
      "Ambiguous hold resolves identity then opens controls without toggling",
    );
    await close();
    const door = root.querySelector(
      '.fixture[data-device="lock.foyer_front_door"]',
    );
    fixture.states["lock.foyer_front_door"].state = "locked";
    card.hass = { ...fixture };
    event(door, "click", { detail: 1 });
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "lock",
          "unlock",
          { entity_id: "lock.foyer_front_door" },
        ]),
      "A locked front door tap unlocks once",
    );
    fixture.states["lock.foyer_front_door"].state = "unlocked";
    card.hass = { ...fixture };
    event(door, "click", { detail: 1 });
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "lock",
          "lock",
          { entity_id: "lock.foyer_front_door" },
        ]),
      "An unlocked front door tap locks once",
    );
    event(door, "contextmenu", { cancelable: true });
    assert(
      root.querySelector("dialog[open] .dialog-body").firstElementChild.config
        ?.camera_view === "live",
      "Door controls open with the live camera card first",
    );
    assert(!calls.length, "Door context never operates the lock");
    await close();
    const garage = root.querySelector(
      '.fixture[data-device="cover.garage_door"]',
    );
    fixture.states["cover.garage_door"].state = "closed";
    fixture.states["cover.garage_door"].attributes.current_position = 0;
    card.hass = { ...fixture };
    const closedPanel = garage.querySelector("svg").getBoundingClientRect();
    fixture.states["cover.garage_door"].state = "open";
    fixture.states["cover.garage_door"].attributes.current_position = 100;
    card.hass = { ...fixture };
    const openPanel = garage.querySelector("svg").getBoundingClientRect();
    const openSlab = garage
      .querySelector(".garage-panel rect")
      .getBoundingClientRect();
    const garageGlyph = garage
      .querySelector(".door-state")
      .getBoundingClientRect();
    const map = root
      .querySelector("floorplan-card")
      .shadowRoot.querySelector("floorplan-element").shadowRoot;
    assert(
      !map.querySelector("#status-garage") &&
        map.querySelector("#status-foyer"),
      "Garage visualization replaces its map caption without hiding lock status",
    );
    assert(
      openPanel.width > closedPanel.width * 5 &&
        Math.abs(openPanel.left - closedPanel.left) < 1,
      "Open garage panel extends inward from the fixed doorway",
    );
    assert(
      garageGlyph.left >= openPanel.left &&
        garageGlyph.right <= openPanel.right &&
        garageGlyph.top >= openPanel.top &&
        garageGlyph.bottom <= openPanel.bottom,
      "Garage status sits on the open panel",
    );
    fixture.states["cover.garage_door"].attributes.current_position = 37;
    fixture.states["cover.garage_door"].state = "opening";
    card.hass = { ...fixture };
    const movingWidth = garage
      .querySelector("svg")
      .getBoundingClientRect().width;
    assert(
      movingWidth > closedPanel.width && movingWidth < openPanel.width,
      "Partial garage extension uses the reported position",
    );
    const movingSlab = garage
      .querySelector(".garage-panel rect")
      .getBoundingClientRect();
    assert(
      Math.abs(movingSlab.width - openSlab.width) < 1 &&
        movingSlab.left < openSlab.left,
      "Rigid garage panels translate horizontally instead of stretching",
    );
    event(
      root.querySelector('.fixture[data-device="cover.garage_door"]'),
      "click",
      { detail: 1 },
    );
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify(["cover", "toggle", { entity_id: "cover.garage_door" }]),
      "The wide garage control uses cover.toggle, including while moving",
    );
    const espresso = root.querySelector(
      '.fixture[data-device="switch.espresso_machine_power"]',
    );
    const details = [];
    const opened = (event) => details.push(event.detail.entityId);
    card.addEventListener("hass-more-info", opened);
    try {
      for (const state of ["off", "on"]) {
        fixture.states["switch.espresso_machine_power"].state = state;
        card.hass = { ...fixture };
        event(espresso, "click", { detail: 1 });
        assert(
          JSON.stringify(calls.pop()) ===
            JSON.stringify([
              "switch",
              "toggle",
              { entity_id: "switch.espresso_machine_power" },
            ]) && !details.length,
          `Espresso tap toggles power from ${state} without opening details`,
        );
      }
      event(espresso, "pointerdown");
      await pause(500);
      event(espresso, "pointerup");
      event(espresso, "click", { detail: 1 });
      assert(
        details.pop() === "switch.espresso_machine_power" &&
          !details.length &&
          !calls.length,
        "Espresso hold opens details once and release never toggles power",
      );
      event(espresso, "contextmenu", { cancelable: true });
      assert(
        details.pop() === "switch.espresso_machine_power" && !calls.length,
        "Espresso right-click opens details without toggling power",
      );
      fixture.states["switch.espresso_machine_power"].state = "unavailable";
      card.hass = { ...fixture };
      espresso.click();
      assert(!calls.length, "Unavailable espresso machine cannot toggle");
    } finally {
      card.removeEventListener("hass-more-info", opened);
    }
    for (const [floor, entity, target] of [
      [
        "Main",
        "light.living_room_front_right_floor_lamp",
        "light.living_room_floor_lamps",
      ],
      ["Main", "light.breakfast_nook_yellow_lamp", "light.breakfast_nook"],
      ["Main", "light.main_bath_tub_light", "light.main_bath_tub_light"],
      [
        "Second",
        "light.thurston_office_desk_lamp_right",
        "light.thurston_office_desk_lights",
      ],
      [
        "Second",
        "light.thurston_office_wall_wash_left",
        "light.thurston_office_ambient_light",
      ],
      ["Second", "light.thurston_office_iris", "light.thurston_office_iris"],
      [
        "Basement",
        "light.basement_under_main_bedroom_front_bulb",
        "light.basement_under_main_bedroom",
      ],
      [
        "Basement",
        "light.basement_under_living_room_right_bulb",
        "light.basement_under_living_room",
      ],
      [
        "Basement",
        "light.basement_entryway_front_bulb",
        "light.basement_entryway",
      ],
      [
        "Basement",
        "light.basement_under_kitchen_rear_bulb",
        "light.basement_under_kitchen",
      ],
    ]) {
      button(floor).click();
      await pause(50);
      root.querySelector(`[data-device="${entity}"]`).click();
      assert(
        JSON.stringify(calls.pop()) ===
          JSON.stringify(["light", "toggle", { entity_id: target }]),
        `${entity} operates its original control`,
      );
      assert(!calls.length, "Group tap sends only one command");
    }
    findButton("Basement", card.map.shadowRoot).dispatchEvent(
      new KeyboardEvent("keydown", {
        key: "Enter",
        bubbles: true,
        composed: true,
      }),
    );
    assert(
      root.querySelectorAll('.room-stage [data-device^="light."]').length === 8,
      "Basement focuses as one room with all eight bulbs",
    );
    const basementLights = [
      "light.basement_under_main_bedroom_front_bulb",
      "light.basement_under_main_bedroom_rear_bulb",
      "light.basement_under_living_room_left_bulb",
      "light.basement_under_living_room_right_bulb",
      "light.basement_entryway_front_bulb",
      "light.basement_entryway_rear_bulb",
      "light.basement_under_kitchen_front_bulb",
      "light.basement_under_kitchen_rear_bulb",
    ];
    for (const id of basementLights) fixture.states[id].state = "off";
    fixture.states["light.basement_entryway_rear_bulb"].state = "on";
    card.hass = { ...fixture };
    button("Basement: turn off all lights").click();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "light",
          "turn_off",
          { entity_id: ["light.basement"] },
        ]),
      "Basement room power covers all four groups, never upstairs or the lock",
    );
    fixture.states["light.basement_entryway_rear_bulb"].state = "off";
    card.hass = { ...fixture };
    button("Basement: turn on all lights").click();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify(["light", "turn_on", { entity_id: ["light.basement"] }]),
      "A room without a preferred scene powers its native group",
    );
    button("Main").click();
    for (const id of [
      "light.main_bedroom_fluff_floor_lamp",
      "light.main_bedroom_yanie_fluff_lamp",
      "light.main_bedroom_thurston_fluff_lamp",
      "light.main_bedroom_cloud_painting",
    ])
      fixture.states[id].state = "off";
    card.hass = { ...fixture };
    button("Main Bedroom: turn on all lights").click();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "hue",
          "activate_scene",
          {
            entity_id: "scene.main_bedroom_pensive",
            dynamic: true,
          },
        ]),
      "Room power recalls native Hue scenes with dynamic playback",
    );
    return "PASS: original lighting groups, individual hold controls, room power on/off/mixed/unavailable, pointer vs keyboard focus, unified basement with four groups, overhead garage closed/partial/open, chrome-free circular lens, tap/hold/cancel, brightness/wheel, scenes, cross-room ambiguity, lock/unlock, camera-first context, espresso tap on/off and hold/right-click without toggling";
  } finally {
    root.querySelector("dialog[open]")?.close();
    card.hass = hass;
  }
}

export async function checkSprinklerControls(card, hass) {
  const calls = [];
  const fixture = {
    ...hass,
    states: structuredClone(hass.states),
    callService: async (...args) => calls.push(args),
  };
  const root = card.shadowRoot;
  const assert = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const pause = () => new Promise((resolve) => setTimeout(resolve, 0));
  const set = (entity, state, attributes = {}) => {
    fixture.states[entity] = { entity_id: entity, state, attributes };
  };
  const marker = (name) => root.querySelector(`[data-device="${name}"]`);
  const dialog = () => root.querySelector("[data-sprinkler][open]");
  const close = async () => {
    dialog().querySelector(".close").click();
    await pause();
  };
  const refresh = () => {
    card.hass = { ...fixture };
  };
  const irrigation = card.config.irrigation;
  for (const zone of Object.values(irrigation.zones)) {
    set(zone.entity, "idle");
    set(zone.running, "off");
    set(zone.enabled, "on");
  }
  set(irrigation.controller, "on");
  set(irrigation.lastRun, "2026-11-11T21:36:10Z", {
    last_run_station: 0,
    last_run_duration: 9,
  });
  set(irrigation.history, new Date().toISOString(), {
    log_available: true,
    runs: {
      0: { ended_at: "2026-11-11T21:24:31Z", duration_seconds: 15 },
      3: { ended_at: "2026-11-11T21:30:27Z", duration_seconds: 73 },
    },
  });
  try {
    refresh();
    [...root.querySelectorAll("nav button")]
      .find((b) => b.textContent === "Grounds")
      .click();
    await pause();
    assert(
      root.querySelectorAll(".floor-stage .sprinkler").length === 5,
      "Five sprinklers appear on the Grounds map",
    );
    assert(
      [...root.querySelectorAll(".floor-stage .sprinkler-water")].every(
        (water) => getComputedStyle(water).display === "none",
      ),
      "Idle sprinklers show only the head, with no water arcs or droplets",
    );
    marker("side_lawn").click();
    assert(
      calls.length === 0,
      "Tapping a sprinkler opens details without watering",
    );
    assert(
      dialog().querySelector("h2").textContent === "Back Lawn + Side Lawn",
      "Linked markers share a named control",
    );
    assert(
      dialog().querySelector("[data-run-completed]").dateTime ===
        "2026-11-11T21:30:27Z" &&
        dialog().querySelector("[data-run-duration]").textContent === "1m 13s",
      "History uses actual completion and seconds, not scheduled or requested duration",
    );
    assert(
      !dialog().innerText.includes("Manual runs bypass"),
      "The manual-run caveat is not a visible footer",
    );
    dialog().querySelector("[data-sprinkler-run]").click();
    await pause();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "opensprinkler",
          "run_station",
          {
            entity_id: "sensor.backyard_and_side_lawn_sprinkler_status",
            run_seconds: 900,
            queue_option: "append",
          },
        ]),
      "Side marker submits a controller-timed 15 minute run to the shared valve",
    );
    await close();
    marker("back_lawn").click();
    const shared = irrigation.zones.back_and_side;
    set(shared.running, "on");
    set(shared.entity, "running");
    refresh();
    assert(
      ["back_lawn", "side_lawn"].every(
        (id) =>
          marker(id).classList.contains("running") &&
          getComputedStyle(marker(id).querySelector(".sprinkler-water"))
            .display !== "none" &&
          getComputedStyle(marker(id).querySelector("time")).display === "none",
      ),
      "Both linked sprays animate and hide the idle age while watering",
    );
    assert(
      !marker("roadside").classList.contains("running") &&
        !dialog().querySelector("[data-sprinkler-stop]").disabled &&
        !dialog().querySelector("[data-sprinkler-stop]").hidden &&
        dialog().querySelector("[data-sprinkler-run]").hidden &&
        dialog().querySelector("label").hidden,
      "Other zones remain idle; the primary action becomes Stop without presenting a new-run timer as the active countdown",
    );
    dialog().querySelector("[data-sprinkler-stop]").click();
    await pause();
    assert(
      JSON.stringify(calls.pop()) ===
        JSON.stringify([
          "opensprinkler",
          "stop",
          { entity_id: "sensor.backyard_and_side_lawn_sprinkler_status" },
        ]),
      "Back marker stops the same shared valve",
    );
    set(shared.running, "off");
    set(shared.entity, "idle");
    const end = new Date().toISOString();
    set(irrigation.lastRun, end, {
      last_run_station: 3,
      last_run_duration: 17,
    });
    refresh();
    assert(
      ["back_lawn", "side_lawn"].every(
        (id) =>
          !marker(id).classList.contains("running") &&
          getComputedStyle(marker(id).querySelector(".sprinkler-water"))
            .display === "none" &&
          marker(id).querySelector("time").textContent === "Just stopped",
      ),
      "Both sprays disappear and idle ages reset from the reported stop before log backfill",
    );
    assert(
      dialog().querySelector("[data-run-duration]").textContent === "0m 17s" &&
        dialog().querySelector("[data-run-completed]").dateTime === end,
      "An open modal updates to actual elapsed time after Stop",
    );
    const duration = dialog().querySelector("input");
    duration.value = "7";
    duration.dispatchEvent(new Event("input"));
    assert(
      dialog().querySelector("output").textContent === "7 min" &&
        calls.length === 0 &&
        !dialog().querySelector("[data-sprinkler-run]").hidden &&
        !dialog().querySelector("label").hidden &&
        dialog().querySelector("[data-sprinkler-stop]").hidden,
      "The duration slider previews minutes without watering and the primary action returns to Run",
    );
    dialog().querySelector("[data-sprinkler-run]").click();
    await pause();
    assert(
      calls.pop()[2].run_seconds === 420,
      "Intermediate slider durations use controller-timed seconds",
    );
    duration.value = "1";
    dialog().querySelector("[data-sprinkler-run]").click();
    await pause();
    assert(
      calls.pop()[2].run_seconds === 60,
      "Short manual runs keep seconds/minutes conversion correct",
    );
    set(shared.entity, "waiting");
    refresh();
    assert(
      dialog().querySelector("[data-sprinkler-run]").disabled &&
        !dialog().querySelector("[data-sprinkler-stop]").hidden &&
        getComputedStyle(marker("side_lawn").querySelector(".sprinkler-water"))
          .display === "none",
      "A queued station offers Stop but cannot be requeued or falsely shown spraying",
    );
    set(shared.entity, "idle");
    set(irrigation.controller, "off");
    refresh();
    assert(
      dialog().querySelector("[data-sprinkler-run]").disabled &&
        !dialog().querySelector("[data-sprinkler-stop]").disabled,
      "Controller disable prevents Run without withholding Stop",
    );
    set(irrigation.controller, "on");
    set(shared.running, "unavailable");
    refresh();
    assert(
      dialog().querySelector("[data-sprinkler-run]").disabled &&
        dialog().querySelector("[data-sprinkler-stop]").disabled &&
        dialog().querySelector("input").disabled &&
        marker("side_lawn").querySelector("time").textContent === "Offline",
      "Unavailable stations do not pretend to be idle or accept commands",
    );
    fixture.states[irrigation.history].attributes.log_available = false;
    set(irrigation.lastRun, "2026-11-11T21:36:10Z", {
      last_run_station: 0,
      last_run_duration: 9,
    });
    refresh();
    assert(
      !dialog().querySelector("[data-log-warning]").hidden &&
        dialog().querySelector("[data-log-warning]").getAttribute("role") ===
          "img" &&
        !dialog().innerText.includes("History offline") &&
        dialog().querySelector("[data-run-duration]").textContent === "1m 13s",
      "Offline history uses an accessible indicator without footer prose or discarding the known completion",
    );
    await close();
    marker("front_plants").click();
    assert(
      dialog().querySelector("[data-run-completed]").textContent ===
        "Not recorded",
      "A zone with no evidence does not invent a run",
    );
    await close();
    marker("roadside").click();
    assert(
      dialog().querySelector("[data-run-duration]").textContent === "0m 9s",
      "Latest native completion takes precedence over older persisted history",
    );
    assert(
      calls.length === 0,
      "No incidental commands are sent during status/history updates",
    );
    return "PASS: five positioned markers, linked valve, actual stop/duration, live modal updates, finite 1/15-minute payloads, Stop, queued/disabled/unavailable and stale-history states";
  } finally {
    root.querySelector("dialog[open]")?.close();
    card.hass = hass;
  }
}

export async function checkDirectionalRadiosity(card, hass) {
  const assert = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const root = card.shadowRoot;
  const fixture = {
    ...hass,
    states: structuredClone(hass.states),
    callService: async () => {},
  };

  const floorButton = (name) =>
    [...root.querySelectorAll(".floors button")].find(
      (button) => button.textContent.trim() === name,
    );

  // Config validation for beam & reflectance
  const probe = document.createElement("house-atlas-card");
  const badConfigs = [
    [
      () => {
        const c = structuredClone(card.config);
        c.placements["light.living_room_floor_light_left"].beam = {
          angle: "bad",
        };
        return c;
      },
      /Invalid beam/,
    ],
    [
      () => {
        const c = structuredClone(card.config);
        c.placements["light.living_room_floor_light_left"].beam = {
          angle: 90,
          spread: 0,
        };
        return c;
      },
      /Invalid beam/,
    ],
    [
      () => {
        const c = structuredClone(card.config);
        c.placements["lock.foyer_front_door"].beam = { angle: 90 };
        return c;
      },
      /Invalid beam/,
    ],
    [
      () => {
        const c = structuredClone(card.config);
        c.floors.find((f) => f.id === "main").rooms.find(
          (r) => r.id === "living_room",
        ).reflectance = 1.5;
        return c;
      },
      /reflectance must be between 0 and 1/,
    ],
    [
      () => {
        const c = structuredClone(card.config);
        c.placements["light.main_floor_w_i_c_lights"].extraPoints = [
          { x: -5, y: 240 },
        ];
        return c;
      },
      /Invalid extraPoints entry/,
    ],
    [
      () => {
        const c = structuredClone(card.config);
        c.floors.find((f) => f.id === "basement").rooms.find(
          (r) => r.id === "basement",
        ).solidPartitions = "no";
        return c;
      },
      /solidPartitions must be boolean/,
    ],
    [
      () => {
        const c = structuredClone(card.config);
        c.placements["light.breakfast_nook_christmas_tree_lights"].gradient =
          "spiral";
        return c;
      },
      /Invalid gradient mode/,
    ],
  ];
  for (const [makeBad, pattern] of badConfigs) {
    let error = null;
    try {
      probe.setConfig(makeBad());
    } catch (e) {
      error = e;
    }
    assert(
      error && pattern.test(error.message),
      `Expected ${pattern}, got ${error?.message ?? "no error"}`,
    );
  }

  const livingLights = [
    "light.living_room_floor_light_left",
    "light.living_room_floor_light_right",
    "light.living_room_wall_wash_right",
    "light.living_room_front_right_floor_lamp",
    "light.living_room_rear_center_floor_lamp",
  ];
  const prevFloor = card.floor.name;
  const prevRoom = card.roomId;
  try {
    floorButton("Main").click();
    card.selectRoom(null);

    const img = root.querySelector('[data-radiosity="living_room"]');
    assert(img, "Living Room renders a radiosity <image>");
    assert(
      !root.querySelector('[data-glow="light.living_room_floor_light_left"]'),
      "Radiosity room does not render legacy radial circles",
    );
    assert(
      root.querySelector('[data-glow="light.screened_porch_string_lights"]'),
      "Non-beam rooms keep legacy radial circles",
    );
    const wicButtons = root.querySelectorAll(
      '[data-device="light.main_floor_w_i_c_lights"]',
    );
    assert(
      wicButtons.length === 2 &&
        wicButtons[0].style.top !== wicButtons[1].style.top,
      "extraPoints renders and positions a second fixture button for the same light entity",
    );

    for (const id of livingLights) {
      fixture.states[id] = { entity_id: id, state: "off", attributes: {} };
    }
    card.hass = { ...fixture };
    assert(
      img.style.display === "none" && !img.getAttribute("href"),
      "All-off radiosity room hides image and clears href",
    );

    // Turn on only Signe Right (at 189.4, 89, aimed 225° toward top-left corner)
    fixture.states["light.living_room_floor_light_right"] = {
      entity_id: "light.living_room_floor_light_right",
      state: "on",
      attributes: { brightness: 255, rgb_color: [255, 80, 180] },
    };
    const t0 = performance.now();
    card.hass = { ...fixture };
    const firstRenderMs = performance.now() - t0;
    const singleHref = img.getAttribute("href") || "";
    assert(
      singleHref.startsWith("data:image/png;base64,") &&
        img.style.display === "",
      "Active radiosity room renders a visible PNG data URL",
    );

    // Compare two pixels equidistant (12 units) from Signe Right (189.4, 89):
    // ahead along 225° (-8.5, -8.5 -> 180.9, 80.5) vs behind along 45° (+8.5, +8.5 -> 197.9, 97.5).
    const entry = card.roomRadiosity(
      card.floor.rooms.find((r) => r.id === "living_room"),
    );
    const alphaAtWorld = (wx, wy) => {
      const gx = Math.max(
        0,
        Math.min(
          entry.gw - 1,
          Math.floor(((wx - entry.minX) / entry.width) * entry.gw),
        ),
      );
      const gy = Math.max(
        0,
        Math.min(
          entry.gh - 1,
          Math.floor(((wy - entry.minY) / entry.height) * entry.gh),
        ),
      );
      return entry.img.data[(gy * entry.gw + gx) * 4 + 3];
    };
    const aheadAlpha = alphaAtWorld(180.9, 80.5);
    const behindAlpha = alphaAtWorld(197.9, 97.5);
    assert(
      aheadAlpha > behindAlpha * 1.4,
      `Expected equidistant ahead alpha (${aheadAlpha}) to clearly exceed behind alpha (${behindAlpha})`,
    );

    // Verify unchanged ticks and room focus reuse cache without re-encoding canvas
    let encodes = 0;
    const origToDataURL = entry.canvas.toDataURL.bind(entry.canvas);
    entry.canvas.toDataURL = (...args) => {
      encodes++;
      return origToDataURL(...args);
    };
    try {
      card.hass = { ...fixture };
      card.selectRoom("living_room");
      const focusImg = root.querySelector('[data-radiosity="living_room"]');
      assert(
        encodes === 0 &&
          focusImg?.getAttribute("href") === singleHref &&
          focusImg.style.display === "",
        `Expected 0 canvas re-encodes on unchanged tick + focus, got ${encodes}`,
      );
    } finally {
      entry.canvas.toDataURL = origToDataURL;
    }

    // Verify multi-segment gradient ring renders distinct live segment colors around the tree
    card.selectRoom(null);
    fixture.states["light.breakfast_nook_yellow_lamp"] = {
      entity_id: "light.breakfast_nook_yellow_lamp",
      state: "off",
      attributes: {},
    };
    fixture.states["light.breakfast_nook_blue_lamp"] = {
      entity_id: "light.breakfast_nook_blue_lamp",
      state: "off",
      attributes: {},
    };
    const segIds = [1, 2, 3, 4, 5].map(
      (n) => `light.breakfast_nook_christmas_tree_lights_segment_${n}`,
    );
    const segColors = [
      [255, 40, 20],
      [255, 220, 40],
      [30, 255, 110],
      [30, 180, 255],
      [60, 40, 255],
    ];
    fixture.states["light.breakfast_nook_christmas_tree_lights"] = {
      entity_id: "light.breakfast_nook_christmas_tree_lights",
      state: "on",
      attributes: {
        brightness: 255,
        rgb_color: segColors[0],
        group_entities: segIds,
      },
    };
    segIds.forEach((id, k) => {
      fixture.states[id] = {
        entity_id: id,
        state: "on",
        attributes: { brightness: 255, rgb_color: segColors[k] },
      };
    });
    card.hass = { ...fixture };
    const bnEntry = card.roomRadiosity(
      card.floor.rooms.find((r) => r.id === "breakfast_nook"),
    );
    const rgbAtWorld = (e, wx, wy) => {
      const gx = Math.max(
        0,
        Math.min(e.gw - 1, Math.floor(((wx - e.minX) / e.width) * e.gw)),
      );
      const gy = Math.max(
        0,
        Math.min(e.gh - 1, Math.floor(((wy - e.minY) / e.height) * e.gh)),
      );
      const p = (gy * e.gw + gx) * 4;
      return [e.img.data[p], e.img.data[p + 1], e.img.data[p + 2]];
    };
    // Segment 1 aims north (-90° -> 320, 468); Segment 5 aims upper-left (198° -> 300, 480)
    const northRgb = rgbAtWorld(bnEntry, 320, 468);
    const westRgb = rgbAtWorld(bnEntry, 300, 480);
    assert(
      northRgb[0] > northRgb[2] && westRgb[2] > westRgb[0],
      `Expected segment 1 north pixel (${northRgb}) red-dominant and segment 5 west pixel (${westRgb}) blue-dominant`,
    );

    return `PASS: config validation, radiosity vs legacy coexistence, off-state clearing, equidistant directionality (${aheadAlpha} vs ${behindAlpha}), zero-redraw cache reuse, 5-segment ring colors (${northRgb} vs ${westRgb}) (first render ${firstRenderMs.toFixed(1)} ms)`;
  } finally {
    floorButton(prevFloor)?.click();
    card.selectRoom(prevRoom);
    card.hass = hass;
  }
}
