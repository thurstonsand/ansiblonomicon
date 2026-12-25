# pod042 snapshots

Native bootstrap installs Debian's Sanoid package and enables its timer every 15 minutes. Only `black-box/docker`, `black-box/agents`, and `black-box/incus`, without recursion, use the active policy: 24 hourly, 7 daily, and 1 monthly snapshot. `ark/archive` uses the nightly policy: 7 daily and 1 monthly, taken from 05:00 so they hold that night's Pinefall copy. All other periods are disabled.

Reconcile datasets before snapshots so all four dataset roots exist when the timer starts. Before either snapshot or prune execution, the adapter verifies each pool's pinned GUID and requires local `org.ansiblonomicon:layout=fresh-v1` and `org.ansiblonomicon:migration=verified` properties on every root, and rejects any filesystem or volume descendants. AnyPod and Plex are ordinary directories within Docker, not separate snapshot boundaries. A premature timer activation fails before Sanoid can touch undeclared data. If ark fails that check, the run reports failure but Sanoid still runs, so trouble on ark never stops the black-box snapshots. Monitoring owns `/etc/alerting/checks` and `hc-ping`; snapshots owns its four root-only URL files.

Debian's snapshot and prune services remain separate. Their drop-ins preserve the packaged arguments but run them through `sanoid-run.py`: stdout passes through, stderr is captured and relayed, and any stderr makes an otherwise successful command fail. Sanoid can return zero after ZFS errors, so a quiet exit zero is the success criterion. Keep the configuration warning-free rather than filtering warnings.

Each service sends an ignored-failure, finish-only Healthchecks ping. Notification failure cannot change the producer's result. The snapshot and prune checks each expect a completion every 15 minutes with 15 minutes of grace; no start ping is needed.

## Agent session copy

`pod042-agent-sessions.timer` runs `/usr/local/bin/agent-sessions` as `thurstonsand` at ten minutes to every hour, so the hourly Sanoid snapshot holds a fresh copy. The copy is at `/mnt/black-box/agents/current`, laid out like the home directory. The dataset root is owned by `thurstonsand` with mode 0700, which makes the copy and its snapshots private.

`SOURCES` in `agent-sessions.py` declares what is copied, as patterns under the home directory: session history for Claude Code, Codex, Pi, both T3 servers and Antigravity, including the Antigravity that T3 runs, and all of Roam's data and configuration. Add a tool or a new store there.

These stay out:

- Sign-ins, which need only a new login. The exception is Roam's secrets-key folder, because Roam's store holds logins sealed with that key.
- Caches, T3's provider logs, browser profiles, installed plugins and speech models.
- `node_modules` folders and compiled programs, which mostly come from Antigravity's scratch folders.

Each run builds a complete new copy in `incoming`, then exchanges it with `current` in one step. A run that fails leaves `current` untouched, and the next run discards what it left. Unchanged files are hard links to the previous copy, so they take no new space in snapshots; a changed database takes its full size. A session deleted from the home directory leaves `current` on the next run and stays in the snapshots that already hold it.

The job recognizes SQLite databases by their header and copies each one with SQLite's backup API, so a copy is consistent while its application is writing. Roam's stores are copied one after another and can differ by a few seconds. Roam tolerates that: a session's worker sends its whole state to the server store when it starts.

The run fails if any source pattern matches nothing or if `black-box/agents` is not mounted. The check `pod042-agent-sessions` reports a failed run at once, and a run that never happened after 30 minutes.

To restore, stop the application and copy what you need back from the snapshot to the same path under the home directory:

```sh
ls /mnt/black-box/agents/.zfs/snapshot/
cp -a /mnt/black-box/agents/.zfs/snapshot/<snapshot>/current/.codex/sessions ~/.codex/
```

Before restoring a database, delete its `-wal` and `-shm` files at the destination. They belong to the database being replaced. Run a restored copy of Roam only while the original is stopped, because both would use the same Radius identity.

## Pinefall copy

Pinefall's exchange lives in the home directory, on the boot disk. `pod042-pinefall.timer` runs `/usr/local/bin/pinefall-copy` as `thurstonsand` at 04:20 every night and copies the whole live home, including its event snapshots and speech model, to `/mnt/ark/archive/pod042/pinefall`. Sanoid snapshots it with the rest of `ark/archive`, which gives seven nights and one month of history. The copy holds invitations, draws and letters, so its directory is private.

The job copies both databases with SQLite's backup API while Pinefall runs, then updates everything else in place, so unchanged files take no new space in snapshots. It fails if a database is missing or damaged, if the village's Git history is incomplete or gains a build during the copy, or if `ark/archive` is not mounted. A failed run can leave a partly updated copy; the earlier Sanoid snapshots still hold the last good one. The check `pod042-pinefall` reports a failed run at once, and a run that never happened after an hour.

To restore, stop Pinefall, set the original aside, and put a snapshot's copy at the same path. The service and this job both use that path, so neither needs a change:

```sh
ls /mnt/ark/archive/.zfs/snapshot/
systemctl --user stop dev.mise.pinefall.service
cd ~/.local/share/pinefall
mv christmas-2026 christmas-2026-damaged
cp -a /mnt/ark/archive/.zfs/snapshot/<snapshot>/pod042/pinefall christmas-2026
git -C christmas-2026/exchange.sqlite.world fsck --full
systemctl --user start dev.mise.pinefall.service
```
