resource "unifi_client" "eight_sleep_pod_5" {
  mac            = "70:b6:51:01:be:51"
  name           = "Eight Sleep Pod 5"
  allow_existing = true
}

resource "unifi_client" "nausea" {
  mac            = "4c:fc:aa:6d:41:2a"
  name           = "Nausea - Tesla Model 3"
  allow_existing = true
}

resource "unifi_client" "tesla_wall_connector" {
  mac            = "98:ed:5c:a2:8c:a9"
  name           = "Tesla Wall Connector"
  allow_existing = true
}

resource "unifi_client" "kitchen_homepod" {
  mac            = "ac:bc:b5:ca:34:ab"
  name           = "Apple HomePod - Kitchen"
  allow_existing = true
}

resource "unifi_client" "homepod_mini" {
  mac            = "40:ed:cf:b9:88:fb"
  name           = "Apple HomePod mini"
  allow_existing = true
}

resource "unifi_client" "kitchen_homeview" {
  mac            = "d8:74:75:a3:73:87"
  name           = "Apple HomeView - Kitchen"
  allow_existing = true
}

resource "unifi_client" "living_room_apple_tv" {
  mac            = "64:c0:45:08:a9:bc"
  name           = "Apple TV - Living Room"
  fixed_ip       = "10.10.40.116"
  allow_existing = true
}

resource "unifi_client" "living_room_google_tv_streamer" {
  mac            = "b4:23:a2:b0:56:41"
  name           = "Google TV Streamer - Living Room"
  allow_existing = true
}

resource "unifi_client" "google_nest_hub" {
  mac            = "1c:f2:9a:51:d5:b1"
  name           = "Google Nest Hub - Thurston Office"
  allow_existing = true
}

resource "unifi_client" "thurston_office_satellite1" {
  mac      = "7c:0c:5f:52:e7:60"
  name     = "Satellite1 - Thurston Office"
  fixed_ip = "10.10.40.166"
  # Left to choose, it hops to the farther access point and drops its connections each time.
  fixed_ap_mac   = "94:2a:6f:2c:cb:25"
  allow_existing = true
}

resource "unifi_client" "nest_thermostat_main_floor" {
  mac            = "64:9d:38:86:5b:e7"
  name           = "Nest Learning Thermostat 4th Gen - Main Floor"
  allow_existing = true
}

resource "unifi_client" "nest_thermostat_second_floor" {
  mac            = "64:9d:38:86:5c:5d"
  name           = "Nest Learning Thermostat 4th Gen - Second Floor Landing"
  allow_existing = true
}

resource "unifi_client" "nest_doorbell" {
  mac            = "b4:23:a2:7a:23:0a"
  name           = "Nest Doorbell"
  allow_existing = true
}

# pod153's private address on YoRHa, which it falls back to when Wi-Fi skips Bunker; delete once its USB Ethernet is wired.
resource "unifi_client" "thurston_mbp" {
  mac            = "0a:e0:d0:07:0a:37"
  name           = "Thurston's M4 Pro MBP"
  allow_existing = true
}

resource "unifi_client" "thurston_iphone" {
  mac            = "e2:fb:bc:d5:7f:79"
  name           = "Thurston's iPhone Duo"
  allow_existing = true
}

resource "unifi_client" "thurston_watch" {
  mac            = "7e:f4:eb:1b:0e:d2"
  name           = "Thurston's Apple Watch Series 10"
  allow_existing = true
}

resource "unifi_client" "thurston_ipad" {
  mac            = "6a:c1:bf:9f:fd:1b"
  name           = "Thurston's iPad Pro 5th Gen"
  allow_existing = true
}

resource "unifi_client" "thurston_galaxy_tab" {
  mac            = "ae:68:1f:da:59:56"
  name           = "Thurston's Galaxy Tab A11+"
  allow_existing = true
}

# The Framework dual-boot presents a different address per partition. Omarchy's
# is burned-in; Windows keeps a fixed random address per network, so its record
# holds only while Windows stays on YoRHa with "Random hardware addresses" On.
resource "unifi_client" "framework_omarchy" {
  mac            = "2c:ea:fc:6e:fc:9e"
  name           = "Framework Laptop - Omarchy"
  fixed_ip       = "10.10.20.188"
  allow_existing = true
}

resource "unifi_client" "framework_windows" {
  mac            = "5a:25:d4:f7:df:cf"
  name           = "Framework Laptop - Windows"
  allow_existing = true
}

resource "unifi_client" "realtek_usb_ethernet" {
  mac            = "00:e0:4c:00:0a:9a"
  name           = "Realtek USB Ethernet Adapter"
  allow_existing = true
}

resource "unifi_client" "thurston_work_mbp" {
  mac            = "2e:01:55:27:9b:41"
  name           = "Thurston's Work MacBook"
  allow_existing = true
}

resource "unifi_client" "whisker_litter_robot" {
  mac            = "c8:c9:a3:c2:36:90"
  name           = "Whisker Litter-Robot"
  allow_existing = true
}

resource "unifi_client" "whisker_feeder_robot" {
  mac            = "3c:61:05:6a:d0:7c"
  name           = "Whisker Feeder-Robot"
  allow_existing = true
}

resource "unifi_client" "fi_base" {
  mac            = "a8:48:fa:24:b3:1c"
  name           = "Fi Base"
  allow_existing = true
}

resource "unifi_client" "canon_printer" {
  mac            = "14:d4:24:f2:6f:e6"
  name           = "Canon MF654Cdw"
  fixed_ip       = "10.10.40.187"
  allow_existing = true
}

resource "unifi_client" "prusa_core_one" {
  mac              = "1c:8f:57:f3:2c:31"
  name             = "Prusa CORE One"
  fixed_ip         = "10.10.40.102"
  local_dns_record = "prusa-core-one"
  allow_existing   = true
}

resource "unifi_client" "prusa_buddy3d_camera" {
  mac              = "6c:d5:52:d0:9f:bc"
  name             = "Prusa Buddy3D Camera"
  fixed_ip         = "10.10.40.216"
  fixed_ap_mac     = unifi_device.u7_pro_max.mac
  local_dns_record = "prusa-camera"
  allow_existing   = true
}

# pod042's observation identities, one per client VLAN. They live in a network
# namespace that holds no service and no route off its segment, so these answer
# ARP and ICMP and nothing else. Naming them keeps the controller honest: one host
# with four identities rather than a MAC that appears to hop between networks.
resource "unifi_client" "pod042_probe_yorha" {
  mac            = "02:00:0a:0a:14:fb"
  name           = "pod042 probe - YoRHa"
  fixed_ip       = "10.10.20.251"
  allow_existing = true
}

resource "unifi_client" "pod042_probe_lunar_tear" {
  mac            = "02:00:0a:0a:1e:fb"
  name           = "pod042 probe - Lunar Tear"
  fixed_ip       = "10.10.30.251"
  allow_existing = true
}

resource "unifi_client" "pod042_probe_scanners" {
  mac            = "02:00:0a:0a:28:fb"
  name           = "pod042 probe - Scanners"
  fixed_ip       = "10.10.40.251"
  allow_existing = true
}

resource "unifi_client" "pod042_probe_the_village" {
  mac            = "02:00:0a:0a:32:fb"
  name           = "pod042 probe - The Village"
  fixed_ip       = "10.10.50.251"
  allow_existing = true
}

resource "unifi_client" "pod042_mdns_beacon" {
  mac            = "02:00:0a:0a:28:fa"
  name           = "pod042 mDNS Beacon"
  fixed_ip       = "10.10.40.250"
  allow_existing = true
}

resource "unifi_client" "scrypted" {
  mac            = "02:00:0a:0a:28:2b"
  name           = "Scrypted"
  fixed_ip       = "10.10.40.43"
  allow_existing = true
}

resource "unifi_client" "hue_bridge" {
  mac            = "c4:29:96:bb:7a:cd"
  name           = "Hue Bridge Pro"
  allow_existing = true
}

resource "unifi_client" "hue_sync_box" {
  mac            = "c4:29:96:e5:5f:40"
  name           = "Hue Play HDMI Sync Box 8K"
  allow_existing = true
}

resource "unifi_client" "superlink_gateway" {
  mac            = "a4:f8:ff:de:d6:be"
  name           = "SuperLink Gateway"
  allow_existing = true
}

resource "unifi_client" "matic_vacuum_main_floor" {
  mac            = "bc:d2:2c:88:c0:16"
  name           = "Matic Robot Vacuum - Main Floor"
  fixed_ip       = "10.10.50.104"
  allow_existing = true
}

resource "unifi_client" "matic_vacuum_second_floor" {
  mac            = "bc:d2:2c:88:be:22"
  name           = "Matic Robot Vacuum - Second Floor"
  fixed_ip       = "10.10.50.168"
  allow_existing = true
}

resource "unifi_client" "ratgdo_garage_door" {
  mac              = "f4:2d:c9:91:93:04"
  name             = "ratgdo - Garage Door"
  fixed_ip         = "10.10.50.105"
  local_dns_record = "ratgdo-door"
  allow_existing   = true
}

resource "unifi_client" "ratgdo_car_occupancy" {
  mac              = "e0:8c:fe:d8:45:6c"
  name             = "ratgdo - Car Occupancy"
  fixed_ip         = "10.10.50.106"
  local_dns_record = "ratgdo-occupancy"
  allow_existing   = true
}

resource "unifi_client" "honeywell_t5_main_floor" {
  mac            = "5c:fc:e1:ed:98:e4"
  name           = "Honeywell T5 - Main Floor"
  fixed_ip       = "10.10.50.180"
  allow_existing = true
}

resource "unifi_client" "honeywell_t5_second_floor" {
  mac            = "5c:fc:e1:ed:9b:a8"
  name           = "Honeywell T5 - Second Floor"
  fixed_ip       = "10.10.50.117"
  allow_existing = true
}

resource "unifi_client" "breville_oracle_dual_boiler" {
  mac            = "98:a1:4a:3c:22:d8"
  name           = "Breville Oracle Dual Boiler"
  allow_existing = true
}

resource "unifi_client" "opensprinkler" {
  mac              = "20:6e:f1:14:79:b4"
  name             = "OpenSprinkler"
  fixed_ip         = "10.10.50.100"
  local_dns_record = "opensprinkler"
  allow_existing   = true
}

resource "unifi_client" "nintendo_switch_2" {
  mac            = "e0:ef:bf:51:76:c0"
  name           = "Nintendo Switch 2"
  allow_existing = true
}

resource "unifi_client" "trmnl_x" {
  mac            = "3c:0f:02:cd:39:e4"
  name           = "TRMNL X"
  allow_existing = true
}

resource "unifi_client" "pod042_kvm" {
  mac              = "94:83:c4:c0:d7:7b"
  name             = "pod042-kvm"
  fixed_ip         = "10.10.10.34"
  local_dns_record = "pod042-kvm"
  allow_existing   = true
}

resource "unifi_client" "pod153_kvm" {
  mac              = "94:83:c4:c4:9b:04"
  name             = "pod153-kvm"
  fixed_ip         = "10.10.10.35"
  local_dns_record = "pod153-kvm"
  allow_existing   = true
}

resource "unifi_client" "pod042" {
  mac              = "a0:36:bc:28:37:41"
  name             = "pod042"
  fixed_ip         = "10.10.10.42"
  local_dns_record = "pod042"
  allow_existing   = true
}

resource "unifi_client" "pod153" {
  mac              = "6c:6e:07:2a:90:e9"
  name             = "pod153"
  fixed_ip         = "10.10.10.53"
  local_dns_record = "pod153"
  allow_existing   = true
}

resource "unifi_client" "home_assistant" {
  mac              = "00:16:3e:48:41:42"
  name             = "home-assistant"
  fixed_ip         = "10.10.40.42"
  local_dns_record = "home-assistant"
  allow_existing   = true
}

# The Android phone HearingTestAI's dev build is tested on, reserved at its address so pod153 can reach it.
resource "unifi_client" "android_test_phone" {
  mac            = "fe:c6:24:05:cd:2c"
  name           = "Android test phone"
  fixed_ip       = "10.10.30.198"
  allow_existing = true
}
