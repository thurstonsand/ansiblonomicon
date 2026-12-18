-- Extra autostart processes.
-- o.launch_on_start("my-service")

-- hypruse's doctor asks for the session accessibility switch, which at-spi2-core 2.62 resets at every login. Electron
-- apps here exposed their trees only with --force-renderer-accessibility, switch or not; it is kept on for apps that
-- do read it.
o.exec_on_start("hypruse a11y on")

-- Hex discovers the shared service but won't start it.
o.exec_on_start("opencode service start")
