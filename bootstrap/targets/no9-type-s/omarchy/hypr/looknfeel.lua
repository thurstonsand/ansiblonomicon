-- Change the default Omarchy look'n'feel.

-- https://wiki.hypr.land/Configuring/Basics/Variables/#general
-- hl.config({
--   general = {
--     -- No gaps between windows or borders.
--     gaps_in = 0,
--     gaps_out = 0,
--     border_size = 0,
--   },
-- })

-- https://wiki.hypr.land/Configuring/Basics/Variables/#decoration
-- hl.config({
--   decoration = {
--     -- Use round window corners.
--     rounding = 8,
--
--     -- Dim unfocused windows (0.0 = no dim, 1.0 = fully dimmed).
--     dim_inactive = true,
--     dim_strength = 0.15,
--   },
-- })

-- https://wiki.hypr.land/Configuring/Basics/Variables/#animations
-- hl.config({
--   animations = {
--     -- Disable all animations.
--     enabled = false,
--   },
-- })

-- https://wiki.hypr.land/Configuring/Basics/Variables/#layout
-- hl.config({
--   layout = {
--     -- Avoid overly wide single-window layouts on wide screens.
--     single_window_aspect_ratio = { 1, 1 },
--   },
-- })

-- https://wiki.hypr.land/Configuring/Layouts/Scrolling-Layout/
hl.config({
  general = {
    layout = "scrolling",
  },
})

-- Narrow screens (1440px-logical laptop panel) open one full-width column per
-- screen; wide screens (3440px ultrawide) keep Omarchy's two-column default.
local WIDE_LOGICAL_WIDTH = 2200
local current_column_width = nil

local function sync_scrolling_column_width()
  local monitor = hl.get_active_monitor()
  if not monitor or not monitor.scale or monitor.scale <= 0 then
    return
  end

  local width = (monitor.transform % 2 == 1) and monitor.height or monitor.width
  local target = (width / monitor.scale) >= WIDE_LOGICAL_WIDTH and 0.49 or 1.0

  if target ~= current_column_width then
    current_column_width = target
    hl.config({ scrolling = { column_width = target } })
  end
end

sync_scrolling_column_width()
hl.on("hyprland.start", sync_scrolling_column_width)
hl.on("monitor.focused", sync_scrolling_column_width)
hl.on("monitor.layout_changed", sync_scrolling_column_width)
hl.on("monitor.added", sync_scrolling_column_width)
hl.on("monitor.removed", sync_scrolling_column_width)

-- A maximized window (SUPER + ALT + F) fills its monitor edge to edge.
hl.workspace_rule({ workspace = "f[1]", gaps_out = 0, border_size = 0, no_rounding = true })

-- Opt another application in to Omarchy's standard transparency.
-- Find its class with: hyprctl clients
-- o.transparent_window("my-app")
-- o.transparent_window("my-app", "0.9 0.85") -- Custom active/inactive opacity.
