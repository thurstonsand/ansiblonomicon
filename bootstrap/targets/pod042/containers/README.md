# Containers

Docker plus one compose project per stack under `/etc/ansiblonomicon/containers/<stack>`, each declared as a `[bootstrap.compose.*]` resource in `mise.containers.toml` and ordered after `service:docker`. `finalize.py` fixes up the group memberships that package installation creates. Netdata reaches Docker only through the read-only socket proxy.

## Omni

UniFi points <https://omni.thurstons.house> at pod042. Caddy admits only Bunker and YoRHa, not Lunar Tear guests. On pod153, Caddy accepts only pod042 on `10.10.10.53:8189` and forwards to Omni on loopback. There's no public DNS record or tunnel route.

## Hermes

`mise pod042 hermes` runs one [Hermes Agent](https://github.com/NousResearch/hermes-agent) gateway that serves the `thurston`, `marianne` and `guest` profiles; see [design 28](../../../../docs/designs/28-hermes-voice-assistant.md). `thurston` is Hermes's `default` profile with a display name. Data lives under `/mnt/black-box/docker/hermes`, with the other profiles in `profiles/<name>`.

The image adds the Claude Code CLI and Nous's Claude subscription plugin to the upstream image, so turns draw on the Claude plan behind `CLAUDE_CODE_OAUTH_TOKEN`. Don't add an Anthropic API key or use Hermes's own Anthropic sign-in; both bill outside the plan.

`stacks/hermes/managed/config.yaml` applies to every profile, and Hermes refuses to change the keys it sets, such as the model. `guest` is declared entirely in this repo: its persona, its tools, and in `mise.hermes.toml` the shared-room entities it can control. Everything else belongs to the person using the profile.

People sign in at <https://hermes.thurstons.house> through the Cloudflare Access application in `terraform/cloudflare/hermes.tf`, whose client ID is in `managed/config.yaml`. Anyone it admits can open every profile. The voice bridge signs in with `HERMES_SESSION_TOKEN` instead, which has the same access.

On a new data directory, create the remaining profile state once:

```sh
docker exec hermes-hermes-1 hermes profile rename default Thurston
docker exec hermes-hermes-1 hermes profile create marianne
# Hides the unused Anthropic sign-in, which otherwise reports the plan's token as expired.
for p in default marianne guest; do docker exec hermes-hermes-1 hermes -p $p auth remove anthropic 1; done
```

Speech-to-text uses ElevenLabs in every profile. Each person picks their own voice in their profile's settings.

The container shares the `hermes` network with `cloudflared` alone, because agents run shell commands and apps on `ingress` accept requests from any neighbour. The ingress project owns the network and pins `cloudflared` to `10.42.251.2`, the one proxy Hermes trusts. Recreate `cloudflared` after changing that network, because Compose reattaches it without the pinned address.

## Images built here

`hermes`, `nextdns-pause`, `pon-monitor` and `torrent`'s `mam-updater` are built on pod042. Every containers reconcile runs `docker compose up --build` on each stack whose compose file has a `build:` section, because mise starts a build only when the Compose configuration changes. Docker's cache makes that a no-op until the source, a lockfile or a base image changes; `pull: true` checks for a newer base image each time. A new built stack needs `build:` with `pull: true` and nothing else.

## PON monitor shutdown

Docker's live restore keeps containers running after the daemon stops, including during host shutdown. `pon-monitor-shutdown.service` stops the monitor before Docker and `networking.service` stop, so tearing down the host's network does not produce a false WAN outage. The monitor uses Docker's init process to handle termination and `restart: always` so this explicit stop does not leave it disabled after the next boot. A manual container stop therefore lasts only until Docker restarts. Ordinary Docker daemon restarts still leave the monitor running through live restore.

WAN probes, event captures and queued alerts are unchanged; genuine failures still capture after two failed samples, even immediately after boot. The external Healthchecks heartbeat still reports a prolonged absence of the monitor.

## Subtitles

Bazarr runs in `arr-apps`, with a LAN-only interface at <https://bazarr.thurstons.house>. It reads the TV library from Sonarr at `http://sonarr:8989`, shares its `/media` paths, and refreshes Plex through `http://host.docker.internal:32400` after subtitle changes. Settings, credentials, language profiles and history live under `/mnt/black-box/docker/arr-apps/bazarr/config`; subtitles live beside the videos and appear in Plex's subtitle selector. It does not change anyone's Plex language preferences.

Sonarr's `Anime` automatic-tagging rule adds the `anime` tag to shows with series type Anime, regardless of requester; existing anime are tagged too. Bazarr's tag-based profile assignment maps `anime` to the Japanese language profile during Sonarr sync. The default profile for other TV remains None. These rules live in the applications' persistent state, alongside their other library settings; configure them through Sonarr Settings → Tags and Bazarr Settings → Languages.

[Jimaku](https://jimaku.cc) is connected for Japanese subtitles; Gestdown is also enabled without an account. Jimaku limits API requests to 25 per minute per IP, and Bazarr's provider waits and retries on HTTP 429. Missing-subtitle searches run every 24 hours, with adaptive searching reducing unsuccessful searches to weekly after three weeks. Existing Japanese tracks satisfy the profile, and subtitle upgrades are disabled. A large backlog takes time, and availability and timing depend on the source files. Provider credentials stay in Bazarr's private configuration, never in the repository.

The series match-score cutoff is 85%; Jimaku's series/season/episode/year matches can score 86% without release-specific metadata, below Bazarr's default 90% cutoff. Automatic timing synchronization is enabled for matches below 90%, but different cuts of an episode may still need manual correction.

Nichijou S01E01–E26 use Jimaku's [BD-timed Japanese subtitles](https://jimaku.cc/entry/704), aligned against the existing English tracks and uploaded through Bazarr. The Netflix-timed files do not match these releases' mid-episode breaks and extended episodes. Check timing when replacing the videos; matching episode numbers alone is insufficient.

## Manga

Suwayomi runs in `suwayomi` at <https://manga.thurstons.house>, on the LAN and through the Cloudflare tunnel. It fetches chapters with Mihon source extensions and stores them as CBZ files in `/mnt/ark/media/manga`; its library, extensions and read state live in `/mnt/black-box/docker/suwayomi`.

It uses Basic Auth because Suwatte, one of the iOS clients, supports no other login; Suwayomi marks the mode deprecated. Cloudflare Access is absent because the native clients cannot complete its sign-in. The account is in the `Suwayomi` 1Password item.

The compose file declares authentication, CBZ output and the extension store. Installed extensions, the 12-hour update interval and automatic downloads of new chapters are persistent server settings; change them in the web interface.

## Indexer scope

Nyaa carries fake live-action releases that ship a Windows executable in place of the episode, so Sonarr and Radarr send it only titles tagged `animated`. Each app's `Animated` automatic-tagging rule applies that tag to every title whose genres include Animation or Anime. Genre covers animated series that Sonarr types as Standard, which a series-type rule would miss. Knaben, which mirrors Nyaa and The Pirate Bay, stays unscoped: its Pirate Bay results are the main source of live-action back catalogs. These tags live in the applications' persistent state; configure them through Settings → Tags and each indexer's Tags field.

## Quality profiles

Recyclarr runs in `arr-apps` as a server that syncs TRaSH Guides quality profiles, custom formats and naming into Sonarr and Radarr every midnight. `stacks/arr-apps/recyclarr/recyclarr.yml` declares what it syncs. The container mounts that file read-only and applies a reconciled edit within a minute, without a restart; a rejected edit leaves the last working settings in use and appears in the server's diagnostics. Preview an edit with `docker exec arr-apps-recyclarr-1 recyclarr sync --preview`, or sync at once without the flag.

Its web UI is LAN-only at <https://recyclarr.thurstons.house>. The sign-in and API key are in the `Recyclarr` 1Password item. The server also answers other containers on the ingress network, so it keeps its own sign-in rather than relying on Caddy's LAN rule.

`/mnt/black-box/docker/arr-apps/recyclarr/state` records which Sonarr and Radarr resources Recyclarr owns, plus its job history, and needs backing up. Logs and guide downloads live in the disposable `recyclarr-data` volume.

## Queue cleanup

Cleanuparr runs in `arr-apps`, with a LAN-only interface at <https://cleanuparr.thurstons.house>. It reaches Sonarr and Radarr by service name, and qBittorrent through Gluetun's `qbittorrent` alias on the ingress network. LAN clients skip its login because it trusts Caddy's forwarded client address. The admin account and API key are in the `Cleanuparr` 1Password item (`CLEANUPARR_API_KEY`). Settings, strikes and history live under `/mnt/black-box/docker/arr-apps/cleanuparr/config`, not in the repository.

Cleanuparr leaves private-tracker torrents alone. Those trackers are trusted, and skipping files or dropping a torrent early counts as a hit-and-run there.

Every five minutes the malware blocker checks each queued public torrent's file names against the community `blacklist_permissive` list. That list blocks executables and archives but keeps subtitles and FLAC. When every file in a torrent is blocked, Cleanuparr deletes the torrent, blocklists the release and searches again.

Every 30 minutes the queue cleaner strikes public downloads that are stalled with no progress, stuck fetching metadata, or errored. Any progress resets a stall's strikes, so slow downloads that take days are kept. Six strikes remove and blocklist the download, then trigger a replacement search. Completed downloads that fail to import are struck only when the app reports an executable or potentially dangerous file; every other import failure waits for manual import. Downloads blocked only because the app matched them by ID, or could not tell whether a file is a sample, are force-imported. The download cleaner is off.

## DNS assertion

Docker writes each container's `/etc/resolv.conf` on the host at container **start** and bind-mounts it in; it never revisits the file afterwards. If the host had no nameserver at that moment, the container gets `nameserver 127.0.0.11` with `# NO EXTERNAL NAMESERVERS DEFINED`, the embedded resolver has nothing to forward to, and every external lookup returns SERVFAIL until someone restarts the container. Host-network containers get the same file with no nameserver line at all.

`check.py` asserts the outcome. For each running container it reads that host-side file, then queries its nameservers for `api.github.com` over UDP from inside the container's network namespace until one succeeds. It enters only the network namespace, so the host's Python does the asking and images without a shell or a resolver binary are still covered. Containers on `network_mode: none` are skipped; containers sharing a VPN namespace pass through that namespace's own resolver.

It runs on `mise pod042 containers --check`, at the end of a containers reconciliation, and on demand as `containers:check`.

The ordering that makes this hold at boot belongs to the network capability, not here: see `../network/README.md`.
