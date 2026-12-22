# Layout studio

A page for placing furniture and lights on the house's floor plans, at `https://layout.thurstons.house/<token>/`. The token is the only key: every other path returns 404, and anyone with the link can edit.

`layout-studio` runs it as the user service `dev.mise.layout-studio`, from a copy of the code in `~/.local/share/layout-studio`. The page reloads from that copy on every request, but a reconcile does not restart the service for a change to `server.py`; run `systemctl --user restart dev.mise.layout-studio`. The tunnel route is `layout` in `terraform/cloudflare/locals.tf`.

This repository is public, so the token, floor plans, and saved marks live only in `/mnt/black-box/docker/layout-studio`, which Sanoid snapshots hourly. The server also keeps a copy of `marks.json` in `backups/` before a save, at most every ten minutes. On a rebuilt host, restore that directory first; the service fails and retries until it exists.

`render.py` draws each floor's marks to a PNG through the running service.

## Removing it

1. Delete this directory, `mise.layout-studio.toml`, the `layout-studio` line in `scripts/pod042_reconcile.py`, and the `layout` route, then merge and apply Terraform.
2. On pod042, run `mise bootstrap services remove layout-studio` and `rm -r ~/.local/share/layout-studio`.
3. Delete `/mnt/black-box/docker/layout-studio` once nobody needs the marks.
