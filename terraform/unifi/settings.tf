resource "unifi_setting" "site" {
  mgmt = {
    auto_upgrade      = true
    auto_upgrade_hour = 3
    ssh_enabled       = true
    # USP PDU Pro stops listening on TCP/22 when device password auth is disabled.
    ssh_auth_password_enabled = true
    ssh_username              = "thurstonsand"
    ssh_keys = [
      {
        name    = "operator"
        type    = "ssh-ed25519"
        key     = "AAAAC3NzaC1lZDI1NTE5AAAAILKQqQSrbXUwjOYu7RlpFoW8iJY5tPg1T9sEpOHp0Ctv"
        comment = "operator"
      },
      {
        name    = "pod042-pod153-automation"
        type    = "ssh-ed25519"
        key     = "AAAAC3NzaC1lZDI1NTE5AAAAIF6GpY+hdZp60Fbnk9B03sntiJRx7OgLwutV5vJpV6P+"
        comment = "pod042 and pod153 automation"
      },
    ]
  }

  mdns = {
    mode        = "custom"
    enabled_for = "some"
    enabled_for_network_ids = [
      unifi_network.yorha.id,
      unifi_network.lunar_tear.id,
      unifi_network.scanners.id,
      # Untrusted vendor hardware lives on The Village, but Home Assistant sits on
      # Scanners, and HomeKit accessories are resolved through mDNS on every
      # reconnect rather than only at pairing. Without reflection the thermostats
      # are reachable exactly until they renumber. Reflection is mutual and
      # discovery-only: The Village can now see the reflected service records from
      # the other segments, but no policy permits it to open a connection to them.
      unifi_network.the_village.id,
    ]
    predefined_services = [
      "apple_airPlay",
      "homeKit",
    ]
    custom_services = [
      {
        name    = "AirPrint"
        address = "_ipp._tcp.local"
      },
      {
        name    = "AirPrint Secure"
        address = "_ipps._tcp.local"
      },
      {
        name    = "AirScan"
        address = "_uscan._tcp.local"
      },
      {
        name    = "AirScan Secure"
        address = "_uscans._tcp.local"
      },
      {
        name    = "Philips Hue"
        address = "_hue._tcp.local"
      },
      {
        name    = "Philips Hue Sync"
        address = "_huesync._tcp.local"
      },
      {
        name    = "HomeKit Accessory"
        address = "_hap._tcp.local"
      },
    ]
  }
}
