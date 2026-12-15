# Fresh datasets and retired legacy storage

`layout.toml` declares six workload filesystems: `ark/media`, `ark/timemachine`, `ark/archive`, `black-box/docker`, `black-box/agents`, and `black-box/incus`, plus the case-insensitive Ghost database child. `ark/archive` holds cold copies moved off other hosts, such as pod153's retired Tart VM image, one directory per source host. AnyPod's archive is the ordinary directory `/mnt/ark/media/anypod`; AnyPod's database and Plex remain at `/mnt/black-box/docker/anypod/db` and `/mnt/black-box/docker/plex/config` as ordinary directories within Docker. The native capability owns the `media` group and ACL package; its final hook converges ZFS properties through the GUID-guarded helper because mise has no dataset resource. `mise pod042 --check` also runs the helper's read-only check. Explicit mountpoints and local property values keep active children writable and mountable when their pool roots become unmounted, read-only legacy storage. `overlay=off` also prevents later mounts from silently covering files written into an unmounted destination. OpenZFS 2.3.9 reports system-attribute xattrs as `xattr=on`; declaring that canonical value rather than its `sa` alias avoids perpetual reconciliation drift.

Every active filesystem must have a **local** `org.ansiblonomicon:layout=fresh-v1` marker and matching immutable creation properties. Normal reconciliation additionally requires a **local** `org.ansiblonomicon:migration=verified` marker. It refuses to adopt existing TrueNAS filesystems, ignores no unknown children, and never deletes datasets or snapshots. Service directory ownership stays with the copied numeric identities until each stack declares its image-specific policy. Shared roots are `root:media` with mode `2775`.

## Initial migration record

The sequence below describes the completed six-dataset migration, not a procedure to replay against the consolidated layout. `migrate.py` retains its original source mappings for that historical operation. The current declaration deliberately omits its three superseded targets.

Do not run full reconciliation or activate Sanoid until migration verification finishes. Its runtime guard also refuses unverified snapshot targets. This operation assumes no application consumers are running.

1. Check pool GUIDs against `pod042_storage.POOLS`, record dataset names/GUIDs/properties, all snapshot GUIDs, and `usedby*` counters under root-only `/var/lib/pod042-storage-migration`. Take and hold a migration snapshot on each pool separately. Preserve all earlier snapshots, including pre-Debian and pre-feature-upgrade snapshots.
2. Apply only the native `datasets` accounts, packages and files steps, without its final hook. Create `black-box/legacy` with `mountpoint=none`, `canmount=off` and `readonly=on`. Rename the old `black-box/docker` into `black-box/legacy/docker`, then give that source the private temporary mountpoint `/mnt/.pod042-migration/docker`, `canmount=noauto` and `readonly=on`. Mount it explicitly. Make `ark/watch` and `black-box/apps/plex` read-only too.
3. From this directory run `sudo -n /usr/bin/python3 reconcile.py prepare`. Only this explicit mode creates filesystems; it marks them pending and does not quarantine the source tree. It refuses occupied destination mountpoints. Parent datasets are prepared before their children.
4. Run `sudo -n /usr/bin/python3 migrate.py copy GROUP`, serially for `docker`, `plex`, `anypod-db`, `media`, and `anypod`. Each operation checks mounts and readonly sources, scans unsupported xattrs and unique apparent size, and requires room for an ordinary-copy fallback plus 1 TiB on ark or 16 GiB on black-box. It uses native GNU cp with strict metadata preservation, one-filesystem traversal and `--reflink=auto`; no existing file may be overwritten. It reports cloned-block savings and physical pool-allocation changes before normalizing permissions and verifying the copy.
5. Mark each copied dataset verified only after its corresponding checks. Check the AnyPod SQLite database read-only; `black-box/docker/anypod` requires both contributing groups, `docker` and `anypod-db`, to pass. Verify `black-box/agents` is empty before marking it verified. Continue only once all five copy groups have passed.
6. Unmount every filesystem, including fresh children and pool roots, deepest mountpoints first and without force. Then rename all old child datasets under their pool's `legacy` parent; unmounting first avoids stale mounted dataset names. Use `zfs rename -u` for filesystems and plain `zfs rename` for volumes, which reject `-u`. Preserve root filesystem contents in place. Run `reconcile.py apply`; it makes roots and every legacy filesystem read-only, unmountable and `mountpoint=none`, makes legacy volumes read-only with `volmode=none`, and remounts only declared active filesystems. Existing volume device nodes may linger until reboot; check them rather than assuming immediate removal.
7. Compare snapshot GUID inventories across renames, test shared writes under distinct numeric UIDs with supplementary GID 3000 and umask 002, and run the full guarded reconciliation and read-only check. Sanoid then covers only the new black-box workload trees.

`copy` is deliberately one-shot. On interruption, preserve the sources and inspect the pending destination. A repeat refuses existing files instead of assuming that a partial file is complete. Reset only a positively identified, still-pending destination after reviewing any child dataset contributions, then prepare and copy it again. Never reset a verified dataset. `migrate.py verify GROUP` is read-only but requires the original migration source names and mounts. Run it before quarantine. A later comparison must update its fixed source mappings to the archived names and explicitly restore temporary read-only mounts.

## Three-dataset consolidation

[Physical consolidation completed on 2026-09-06](../../../../docs/wayfinding/bunker-rebuild/artifacts/consolidation-2026-09-06/README.md), retaining all 68 dataset GUIDs and 3,846 snapshot GUIDs. The following records the guarded procedure, not a command to replay against the archived source names.

Stop Sanoid's timer and verify snapshot/prune jobs and all consumers are inactive. Record all current dataset and snapshot GUIDs and volume reservations, then take held recursive snapshots on both quiescent pools. Copy the three superseded filesystems into new staging directories on their destination filesystems with numeric ownership, modes, timestamps, hardlinks and xattrs preserved. Use GNU `cp --reflink=auto` and refuse existing destinations. Cross-dataset `--reflink=always` rejected the clone ioctl on this host; the automatic path demonstrated OpenZFS block cloning through the actual allocation and cloned-block counters. Verify copies before cutover; no consumer starts during this operation.

Unmount each source before renaming it, checking its GUID and the newly exposed mount stub. Docker child stubs must be empty before their paths can receive ordinary directories. Archive the sources with filesystem `zfs rename -u`, using these non-colliding names outside Sanoid's configured roots:

| Source                    | Archive                                         | Ordinary directory             |
| ------------------------- | ----------------------------------------------- | ------------------------------ |
| `ark/anypod`              | `ark/legacy/consolidated-20260906-anypod`       | `/mnt/ark/media/anypod`        |
| `black-box/docker/anypod` | `black-box/legacy/consolidated-20260906-anypod` | `/mnt/black-box/docker/anypod` |
| `black-box/docker/plex`   | `black-box/legacy/consolidated-20260906-plex`   | `/mnt/black-box/docker/plex`   |

The existing reconciliation helper already classifies these archives under `legacy`; it needs no new archive exception. Apply its local readonly, canmount=off and mountpoint=none policy after the GUID-preserving renames. Retain every snapshot and reservation, including snapshots taken after the original migration. Stage-to-final directory renames are individually atomic, not a transaction across all three copies. On interruption inspect the root-private ledger and actual GUIDs rather than replaying a one-shot copy or cutover.

## Accounting

| Source                                                          | Destination or disposition                                                         |
| --------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `ark/watch/media/{movies,podcasts,tv}` and `downloads`          | One `ark/media` filesystem; one cp invocation preserves download/library hardlinks |
| `ark/watch/anypod`, except `data/db`                            | Ordinary directory `ark/media/anypod`, preserving its internal tree                |
| `ark/watch/anypod/data/db`                                      | `black-box/docker/anypod/db`; the bulk copy has no second writable database        |
| Old `black-box/docker`                                          | Fresh `black-box/docker`, preserving dormant configs without activating services   |
| `black-box/apps/plex`                                           | `black-box/docker/plex`, retaining `config/` placement                             |
| ark root's Frigate recordings, Ollama data and installer ISO    | Deleted from the pool root after the active consumers passed                       |
| Watch Ghost/MySQL data, trash, recycle, copy, transcode and smb | Deleted with `ark/legacy` after service migration passed                           |
| Storj, old home/app/runtime datasets and guest zvols            | Deleted with the two legacy trees after their consumers were retired               |

On 2026-09-09 the operator accepted that none of the quarantined data was worth retaining after the active containers and Home Assistant passed. The held migration and consolidation snapshots were released, both legacy trees and the stale pool-root contents were permanently deleted, and root-only snapshots were removed. Active child datasets and their Sanoid snapshots were not part of the deletion. The historical migration tooling and record remain because they explain the provenance of the live layout; they are not a restore path.

## Verification scope

The verifier checks the complete mapped namespace, file types, numeric ownership, normalized or preserved modes, non-ACL xattrs, symlink targets, hardlink equivalence, and regular-file sizes and nanosecond mtimes. It hashes all small files and databases, including WAL/SHM sidecars. For other large files it samples approximately 1/256 of paths at beginning, middle and end. It does **not** hash every media byte; most large files receive metadata verification, backed by observed block cloning and ZFS checksums. A scrub checks block integrity, not namespace equivalence.

Physical commissioning proved cross-dataset cloning with an 180.9 MB podcast copied and fully hashed, and a 31.09 GB movie copied in 0.35 seconds with 31.06 GB of additional cloned-block savings and three byte comparisons. Both used independently created POSIX filesystems; the temporary destinations were removed under GUID guards. A separate physical fixture proved omitted database paths, cross-operand hardlinks, xattrs, symlinks and group permissions, and detected same-size/same-mtime corruption, unexpected files and broken hardlinks. These probes do not stand in for the full migration's own verification.
