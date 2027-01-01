resource "unifi_firewall_policy" "yorha_to_bunker" {
  name                 = "YoRHa to Bunker"
  action               = "ALLOW"
  protocol             = "all"
  ip_version           = "BOTH"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.yorha.id
    matching_target = "ANY"
  }

  destination = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "ANY"
  }
}

resource "unifi_firewall_policy" "bunker_to_yorha" {
  name                  = "Bunker to YoRHa"
  action                = "BLOCK"
  protocol              = "all"
  ip_version            = "BOTH"
  connection_state_type = "CUSTOM"
  connection_states     = ["NEW"]
  logging               = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "ANY"
  }

  destination = {
    zone_id         = unifi_firewall_zone.yorha.id
    matching_target = "ANY"
  }
}

resource "unifi_firewall_policy" "yorha_to_lunar_tear" {
  name                 = "YoRHa to Lunar Tear"
  action               = "ALLOW"
  protocol             = "all"
  ip_version           = "BOTH"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.yorha.id
    matching_target = "ANY"
  }

  destination = {
    zone_id         = unifi_firewall_zone.lunar_tear.id
    matching_target = "ANY"
  }
}

resource "unifi_firewall_policy" "yorha_to_scanners" {
  name                 = "YoRHa to Scanners"
  action               = "ALLOW"
  protocol             = "all"
  ip_version           = "BOTH"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.yorha.id
    matching_target = "ANY"
  }

  destination = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "ANY"
  }
}

resource "unifi_firewall_policy" "home_assistant_to_protect" {
  name                 = "Home Assistant to Protect"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = ["10.10.40.42"]
  }

  destination = {
    zone_id            = unifi_firewall_zone.yorha.id
    matching_target    = "IP"
    ips                = ["10.10.20.1"]
    port               = "443"
    port_matching_type = "SPECIFIC"
  }
}

# Bunker gets no mDNS reflection, so pod153's queue addresses the printer by name over IPP.
resource "unifi_firewall_policy" "pod153_to_printer" {
  name                 = "pod153 to printer"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod153.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.scanners.id
    matching_target    = "IP"
    ips                = [unifi_client.canon_printer.fixed_ip]
    port               = "631"
    port_matching_type = "SPECIFIC"
  }
}

# pod153's presigned transfer bridge forwards sliced G-code to PrusaLink over HTTP.
resource "unifi_firewall_policy" "pod153_to_prusa_core_one" {
  name                 = "pod153 to Prusa CORE One"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod153.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.scanners.id
    matching_target    = "IP"
    ips                = [unifi_client.prusa_core_one.fixed_ip]
    port               = "80"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "pod153_to_home_assistant" {
  name                 = "pod153 to Home Assistant"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod153.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.scanners.id
    matching_target    = "IP"
    ips                = [unifi_client.home_assistant.fixed_ip]
    port               = "80"
    port_matching_type = "SPECIFIC"
  }
}

# Phones on Tailscale reach 10.10.40.0/24 through the KVMs' subnet routes even at home, so Home Assistant sees the KVM's address.
resource "unifi_firewall_policy" "kvms_to_home_assistant" {
  name                 = "KVMs to Home Assistant"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod042_kvm.fixed_ip, unifi_client.pod153_kvm.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.scanners.id
    matching_target    = "IP"
    ips                = [unifi_client.home_assistant.fixed_ip]
    port               = "80"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "pod042_to_scrypted" {
  name                 = "pod042 to Scrypted"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = ["10.10.10.42"]
  }

  destination = {
    zone_id            = unifi_firewall_zone.scanners.id
    matching_target    = "IP"
    ips                = ["10.10.40.43"]
    port               = "11080"
    port_matching_type = "SPECIFIC"
  }
}

# pod042's ingress Caddy terminates HTTPS for no9-type-s's T3 Code server.
resource "unifi_firewall_policy" "pod042_to_no9_type_s" {
  name                 = "pod042 to no9-type-s T3 Code"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod042.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.yorha.id
    matching_target    = "IP"
    ips                = [unifi_client.framework_omarchy.fixed_ip]
    port               = "3773"
    port_matching_type = "SPECIFIC"
  }
}

# The voice bridge on pod042 connects to the speaker, which fetches the spoken reply from it.
resource "unifi_firewall_policy" "pod042_to_satellite1" {
  name                 = "pod042 to Satellite1"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod042.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.scanners.id
    matching_target    = "IP"
    ips                = [unifi_client.thurston_office_satellite1.fixed_ip]
    port               = "6053"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "satellite1_to_voice_bridge" {
  name                 = "Satellite1 to voice bridge"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = [unifi_client.thurston_office_satellite1.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.bunker.id
    matching_target    = "IP"
    ips                = [unifi_client.pod042.fixed_ip]
    port               = "8765"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "home_assistant_to_matic" {
  name                 = "Home Assistant to Matic"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = ["10.10.40.42"]
  }

  destination = {
    zone_id            = unifi_firewall_zone.the_village.id
    matching_target    = "IP"
    ips                = ["10.10.50.104", "10.10.50.168"]
    port               = "16320"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "home_assistant_to_ratgdo" {
  name                 = "Home Assistant to ratgdo"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = ["10.10.40.42"]
  }

  destination = {
    zone_id            = unifi_firewall_zone.the_village.id
    matching_target    = "IP"
    ips                = ["10.10.50.105", "10.10.50.106"]
    port               = "6053"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "home_assistant_to_opensprinkler" {
  name                 = "Home Assistant to OpenSprinkler"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = [unifi_client.home_assistant.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.the_village.id
    matching_target    = "IP"
    ips                = [unifi_client.opensprinkler.fixed_ip]
    port               = "80"
    port_matching_type = "SPECIFIC"
  }
}

# Resideo does not publish the thermostats' HAP port, and they only advertise it
# during a timed pairing window, so there is no port to pin here. The blast radius
# is bounded the other way instead: one source address, two destination addresses.
resource "unifi_firewall_policy" "home_assistant_to_thermostats" {
  name                 = "Home Assistant to Honeywell thermostats"
  action               = "ALLOW"
  protocol             = "all"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = ["10.10.40.42"]
  }

  destination = {
    zone_id            = unifi_firewall_zone.the_village.id
    matching_target    = "IP"
    ips                = ["10.10.50.180", "10.10.50.117"]
    port_matching_type = "ANY"
  }
}

resource "unifi_firewall_policy" "yorha_to_the_village" {
  name                 = "YoRHa to The Village"
  action               = "ALLOW"
  protocol             = "all"
  ip_version           = "BOTH"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.yorha.id
    matching_target = "ANY"
  }

  destination = {
    zone_id         = unifi_firewall_zone.the_village.id
    matching_target = "ANY"
  }
}

resource "unifi_firewall_policy" "lunar_tear_to_scanners" {
  name                 = "Lunar Tear to Scanners"
  action               = "ALLOW"
  protocol             = "all"
  ip_version           = "BOTH"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.lunar_tear.id
    matching_target = "ANY"
  }

  destination = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "ANY"
  }
}

resource "unifi_firewall_policy" "apple_tv_to_plex" {
  name                 = "Living Room Apple TV to Plex"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.scanners.id
    matching_target = "IP"
    ips             = [unifi_client.living_room_apple_tv.fixed_ip]
  }

  destination = {
    zone_id            = unifi_firewall_zone.bunker.id
    matching_target    = "IP"
    ips                = [unifi_client.pod042.fixed_ip]
    port               = "32400"
    port_matching_type = "SPECIFIC"
  }
}

resource "unifi_firewall_policy" "lunar_tear_to_pod042_services" {
  name                 = "Lunar Tear to pod042 services"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.lunar_tear.id
    matching_target = "ANY"
  }

  destination = {
    zone_id            = unifi_firewall_zone.bunker.id
    matching_target    = "IP"
    ips                = ["10.10.10.42"]
    port               = "80,443,32400"
    port_matching_type = "SPECIFIC"
  }
}

# Wireless debugging picks new ports each time it is turned on, so pod153's adb may reach the test phone on any TCP port.
resource "unifi_firewall_policy" "pod153_to_android_test_phone" {
  name                 = "pod153 to Android test phone"
  action               = "ALLOW"
  protocol             = "tcp"
  ip_version           = "IPV4"
  create_allow_respond = true

  source = {
    zone_id         = unifi_firewall_zone.bunker.id
    matching_target = "IP"
    ips             = [unifi_client.pod153.fixed_ip]
  }

  destination = {
    zone_id         = unifi_firewall_zone.lunar_tear.id
    matching_target = "IP"
    ips             = [unifi_client.android_test_phone.fixed_ip]
  }
}
