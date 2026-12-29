# UniFi OpenTofu

This directory owns the stable Network application configuration and selected Protect sensor settings on the UDM Pro. It adopts a manually bootstrapped controller rather than pretending OpenTofu can create the credential or management path it needs.

## Ownership boundary

OpenTofu owns:

- Bunker, YoRHa, Lunar Tear, Scanners, and The Village networks, VLANs, DHCP, and IPv6 state
- Bunker, YoRHa, Lunar Tear, Scanners, and The Village firewall zones
- the named one-way zone policies
- the YoRHa WPA3 Personal SSID, including PMF, 2.4 and 5 GHz, MLO, and Proxy ARP disabled
- the temporary Bunker WPA2 Personal SSID that carries pod153 until it is wired
- the Lunar Tear and Scanners WPA2/WPA3 transition SSIDs on 2.4 and 5 GHz
- The Village WPA2 Personal SSID on 2.4 GHz
- name-only stable client records for every device of Thurston's on any network; other people's Lunar Tear devices are deliberately unnamed
- reusable Bunker, YoRHa, Scanners, and The Village access profiles plus the infrastructure trunk profile
- the `pod042` and `pod153` host port profiles, which tag client VLANs onto those two hosts' ports
- stable device port assignments after physical adoption
- the enabled Internet 1 failover and primary WAS-110 DHCP WAN, including priority, failover mode, and the sensitive cloned MAC
- the `192.168.11.0/24` WAS-110 LCT interface route
- the Plex TCP `32400` WAN port forward to pod042
- Gateway mDNS Proxy Custom mode for YoRHa, Lunar Tear, Scanners, and The Village, restricted to Apple AirPlay, HomeKit, and the `_ipp._tcp.local`, `_ipps._tcp.local`, `_uscan._tcp.local`, `_uscans._tcp.local`, `_hue._tcp.local`, `_huesync._tcp.local`, and `_hap._tcp.local` custom services
- Network-device automatic update policy and Device SSH authentication (username and authorized keys; password auth kept enabled because USP PDU Pro stops listening on TCP/22 when disabled)
- Protect sensor names and the Main Closet Motion Sensor's motion enablement and sensitivity

Manual state remains manual because the provider cannot represent or safely round-trip it:

- console first-run ownership, Local Access Only recovery administration, and SSH
- the first native-LAN transition from `192.168.1.1` to Bunker at `10.10.10.1`
- physical reset and adoption of switches, power devices, and APs
- Power Distribution Pro outlet control and outlet names; OpenTofu observes the device and its outlet state, but the provider excludes every `outlet_*` field from device updates. Rename outlets in the controller UI. A `postcondition` on the device fails the plan if outlets 5 and 7 stop reporting `relay_state = true`, and the `pdu_outlet_names` check warns when an expected name goes missing
- the initial WAS-110 profile and service identity
- Protect sensor adoption, and every smoke/CO setting and status; this module neither manages nor observes smoke/CO safety state

Destroying a `unifi_protect_sensor` removes it only from OpenTofu state. It never unadopts the device or resets its settings. Omitted sensor attributes are unmanaged; the smoke detectors' motion settings remain outside this module.

The live secret values and controller object IDs belong in 1Password and remote state, never HCL or this README.

## Bootstrap record

The controller was factory-reset and bootstrapped behind the BGW620 on UDM port 9. The unavoidable manual configuration is:

- console name `UDM Pro`
- owner: UI cloud account
- recovery administrator: Local Access Only, Super Admin, credentials in the `Ubiquiti Account` 1Password item
- console SSH: enabled, password in the same item
- Bunker: native untagged, `10.10.10.1/24`, DHCP `.100` through `.249`, automatic gateway/DNS, IPv6 disabled; the UI displays VLAN 1 while the API stores VLAN unset
- YoRHa: VLAN 20, `10.10.20.1/24`, DHCP `.100` through `.249`, automatic gateway/DNS, IPv6 disabled
- Lunar Tear: VLAN 30, `10.10.30.1/24`, DHCP `.100` through `.249`, automatic gateway/DNS, IPv6 disabled
- Scanners: VLAN 40, `10.10.40.1/24`, DHCP `.100` through `.249`, automatic gateway/DNS, IPv6 disabled
- The Village: VLAN 50, `10.10.50.1/24`, DHCP `.100` through `.249`, automatic gateway/DNS, IPv6 disabled
- zone firewall upgraded from the empty legacy ruleset before custom policy creation
- YoRHa may initiate toward Bunker, Lunar Tear, Scanners, and The Village, with automatic return traffic
- Lunar Tear may initiate toward Scanners, with automatic return traffic
- Bunker initiation toward YoRHa has an explicit logged block; the zone matrix denies other unapproved inter-zone initiation
- pod153 is the one Bunker host that also sits on YoRHa. Xcode discovers a paired iPhone by Bonjour and connects to its IPv6 link-local address, so nothing routed, reflected, or permitted by a zone policy can stand in for sharing the phone's segment. Switch port 18 carries YoRHa tagged beside native Bunker through the `pod153` port profile, and the Mac's VLAN interface holds a link-local address only, with IPv4 off. It has no routable address on YoRHa, so the zone block still governs everything pod153 sends by IPv4; what it gains is link-local reach to YoRHa clients
- Gateway mDNS Proxy uses Custom mode for YoRHa, Lunar Tear, Scanners, and The Village; Bunker remains excluded. Service scope contains the predefined Apple AirPlay and HomeKit groups plus the AirPrint, AirScan, Philips Hue, Philips Hue Sync, and explicit `_hap._tcp.local` HomeKit Accessory custom services. The gateway browses only service types a network lists when asked, and the Canon printer never answers, so `pod042 mDNS Beacon` on Scanners answers on its behalf. The printer also ignores multicast while asleep, so the beacon answers its records too while it still answers ping.

The full physical cutover and rollback gates live in [`docs/wayfinding/new-house-internet-cutover/tickets/03-cutover-safety-gates.md`](../../docs/wayfinding/new-house-internet-cutover/tickets/03-cutover-safety-gates.md).

## Provider constraints

The provider is pinned exactly to `github.com/thurstonsand/unifi` 0.57.0-ansiblonomicon.2, built from the `release` branch of the permanent [`terraform-provider-unifi`](https://github.com/thurstonsand/terraform-provider-unifi) fork. `provider.toml` records the checksums for macOS ARM64, Linux AMD64, and Linux ARM64. `mise run unifi:provider:install` verifies the matching GitHub Release archive and installs only its binary into OpenTofu's implied filesystem mirror; extra archive files change OpenTofu's directory hash. The fork is not published to a provider registry.

Shared R2 state moved from `registry.opentofu.org/ubiquiti-community/unifi` to the fork source once with `tofu state replace-provider`. Do not repeat that migration. The backend uses OpenTofu's native S3 lockfile; R2 rejects a competing conditional lock write. The encrypted pre-migration snapshot lives outside Git under `~/Documents/Network Backups/`.

Known sharp edges:

- Network 11 uses UUID object IDs. If an upgrade makes existing zones, policies or DNS records appear deleted, reconcile state against the live UUIDs instead of applying recreations. Duplicate zones can take over network membership.
- DNS TTLs use canonical Go duration strings such as `5m0s`. A shorter spelling such as `5m` has the same value but plans an unnecessary update when importing a record.
- YoRHa deliberately keeps Proxy ARP disabled (`proxy_arp = false`). It was enabled on U7 Pro Max 8.7.11 as a workaround for dropped over-the-air broadcast ARP, but QCA's 802.11v Proxy ARP clears or lacks the client's IP entry after roams and `Excessive Retries` kickouts that skip DHCP, dropping broadcast ARP for hours until the next lease renewal. U7 Pro Max 8.8.16 delivers over-the-air broadcast ARP directly without it.
- The provider exposes both `unifi_network.firewall_zone_id` and `unifi_firewall_zone.network_ids`, which fight when both own membership. This module deliberately leaves `firewall_zone_id` unset; zones alone own membership here.
- macOS cannot give a VLAN interface its own MAC, so pod153's adapter address appears on both Bunker and YoRHa, and the controller files the client under whichever it saw last, often YoRHa with no address. This is presentation only: the Bunker DHCP server still offers that MAC `10.10.10.53`, and the DNS record and the policies that match pod153 by address are unaffected.
- mDNS membership is owned solely by `unifi_setting.site`'s `enabled_for_network_ids`. The controller writes it through a v2 endpoint and recomputes `unifi_network.multicast_dns` from it, so that attribute is computed-only as of 0.56.0-ansiblonomicon.7 and setting it is a plan error. Add a network to the list here, never to the network resource.
- policy ordering is read-only. Confirm named allows precede named/default blocks in the UI after import or creation.
- native Bunker may normalize VLAN 1 differently across controller versions. Conform HCL to a harmless imported representation; never apply a VLAN change merely to silence a plan.
- `unifi_wan` owns both WAN records and the sensitive cloned MAC. The UDM's `ethernet_override` blocks own only the `eth8`/WAN and `eth9`/WAN2 assignments; they do not force port 10 speed or duplex.
- `unifi_static_route` uses legacy routing endpoints. The imported WAS-110 route has converged without changes; keep requiring a zero-change refreshed plan before touching it.
- OpenTofu authenticates with the Local Access Only recovery administrator's `ansiblonomicon OpenTofu` API key, stored in the existing `Ubiquiti Account` item's `api_key` field and declared as `UNIFI_API_KEY` in `fnox.toml`. It does not perform a session login. Operational helper scripts still use that account's username and password.
- Network may normalize the all-AP WLAN group into an explicit ID after creation. If the provider reports an inconsistent result, verify the live WLAN and state before importing or recreating it, clear the taint only after they match, and require a zero-change plan.
- The provider echoes controller PSKs into state after refresh. This module deliberately uses normal sensitive `passphrase` fields so plans converge; the user accepts R2-state exposure in exchange for OpenTofu ownership. State files remain excluded from Git.

## Commands

```sh
mise secrets:check
mise run unifi:provider:install
mise run unifi:init
mise run unifi:plan
mise run unifi:apply
mise run unifi:smoke
```

The R2 backend requires working Internet. Do not run OpenTofu during the fiber move, PON activation, DHCP diagnosis, or reboot-recovery test.

## First adoption

Never commit import IDs. Obtain them from the wired local controller session and pass them directly to `tofu import`.

Import the managed networks, zones, and named policies first. Then run a targeted refreshed plan against only those resources and make HCL conform to harmless controller normalization until it is empty. Apply nothing during this step.

Import the UDM Pro by its live MAC directly into remote state. Review the full plan and require that it contain only intended port-profile, port-assignment, and WLAN additions before apply.

After a provider or Network application update, require a clean `mise run unifi:plan` before changing the UI. Test representative packet flow only when the change touches zones, policies, or their ordering; the established YoRHa-to-Bunker allow and Bunker-to-YoRHa initiation block are the baseline witnesses, not a demand to exhaustively retest every rule. Confirm affected WLAN fields when Wi-Fi changes. The imported WAN records and UDM physical network-group assignments round-trip cleanly. Port 10 speed and duplex remain auto-negotiated and behavior-tested rather than configured.
