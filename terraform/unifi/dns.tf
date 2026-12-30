locals {
  pod042_service_dns_names = toset([
    "anypod.thurstons.house",
    "bazarr.thurstons.house",
    "blog.thurstons.house",
    "cleanuparr.thurstons.house",
    "cli-proxy-api.thurstons.house",
    "dash.thurstons.house",
    "logs.thurstons.house",
    "manga.thurstons.house",
    "netdata.thurstons.house",
    "neutarr.thurstons.house",
    "no9-type-s.thurstons.house",
    "nurb.thurstons.house",
    "omni.thurstons.house",
    "plex.thurstons.house",
    "pod042.thurstons.house",
    "prowlarr.thurstons.house",
    "radarr.thurstons.house",
    "recyclarr.thurstons.house",
    "scrypted.thurstons.house",
    "seerr.thurstons.house",
    "sonarr.thurstons.house",
    "thurstons.house",
    "torrent.thurstons.house",
    "unblock.thurstons.house",
    "usage.thurstons.house",
    "www.thurstons.house",
  ])
}

resource "unifi_dns_record" "pod042_service" {
  for_each = local.pod042_service_dns_names

  name        = each.value
  record_type = "A"
  value       = unifi_client.pod042.fixed_ip
  enabled     = true
  ttl         = "5m0s"
}

resource "unifi_dns_record" "printer" {
  name        = "printer.thurstons.house"
  record_type = "A"
  value       = unifi_client.canon_printer.fixed_ip
  enabled     = true
  ttl         = "5m0s"
}

resource "unifi_dns_record" "kvm" {
  name        = "kvm.thurstons.house"
  record_type = "A"
  value       = unifi_client.pod042_kvm.fixed_ip
  enabled     = true
  ttl         = "5m0s"
}
