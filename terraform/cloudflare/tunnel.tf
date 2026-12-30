resource "random_password" "home_tunnel_secret" {
  length  = 64
  special = false
}

resource "cloudflare_zero_trust_tunnel_cloudflared" "home" {
  account_id    = local.account_id
  name          = "home"
  tunnel_secret = base64encode(random_password.home_tunnel_secret.result)

  lifecycle {
    prevent_destroy = true
  }
}

resource "cloudflare_zero_trust_tunnel_cloudflared_config" "home" {
  account_id = local.account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.home.id
  depends_on = [cloudflare_zero_trust_access_application.doppelclaude]

  config = {
    ingress = concat(
      [
        { hostname = local.zone_name, service = "http://caddy:80" },
        { hostname = "www.${local.zone_name}", service = "http://caddy:80" },
      ],
      [for app in local.tunnel_apps : {
        hostname = "${app.host}.${local.zone_name}"
        service  = app.service
        path     = try(app.path, null)
        origin_request = try(merge(local.tunnel_origin_request_defaults, {
          access = { required = true, team_name = local.team_name, aud_tag = [app.aud] }
        }), null)
      }],
      [for app in local.internal_tunnel_apps : {
        hostname       = "${app.host}.${local.zone_name}"
        service        = app.service
        origin_request = merge(local.tunnel_origin_request_defaults, { no_tls_verify = app.no_tls_verify })
      }],
      [for app in local.all_ssh_tunnel_apps : {
        hostname = "${app.host}.${local.zone_name}"
        service  = "ssh://${app.ip}:${app.port}"
      } if app.tunnel == "home"],
      [{
        hostname = "mail.${local.zone_name}"
        service  = "http://crypt-origin:8273"
        origin_request = merge(local.tunnel_origin_request_defaults, {
          access = {
            required  = true
            team_name = local.team_name
            aud_tag   = [cloudflare_zero_trust_access_application.mail.aud]
          }
        })
      }],
      [{
        hostname = "usage.${local.zone_name}"
        service  = "http://crypt-origin:8274"
        origin_request = merge(local.tunnel_origin_request_defaults, {
          access = {
            required  = true
            team_name = local.team_name
            aud_tag   = [cloudflare_zero_trust_access_application.usage.aud]
          }
        })
      }],
      [{ service = "http_status:404" }],
    )
  }
}

resource "cloudflare_dns_record" "mail" {
  zone_id    = local.zone_id
  name       = "mail.${local.zone_name}"
  type       = "CNAME"
  content    = local.tunnel_cname_target
  proxied    = true
  ttl        = 1
  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.home]
}

resource "cloudflare_dns_record" "usage" {
  zone_id    = local.zone_id
  name       = "usage.${local.zone_name}"
  type       = "CNAME"
  content    = local.tunnel_cname_target
  proxied    = true
  ttl        = 1
  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.home]
}

# DNS records for tunnel apps
resource "cloudflare_dns_record" "tunnel_app" {
  for_each = { for app in local.tunnel_apps : app.host => app }

  zone_id = local.zone_id
  name    = each.key
  type    = "CNAME"
  content = local.tunnel_cname_target
  proxied = true
  ttl     = 1
}

resource "cloudflare_dns_record" "internal_tunnel_app" {
  for_each = { for app in local.internal_tunnel_apps : app.host => app }

  zone_id = local.zone_id
  name    = each.key
  type    = "CNAME"
  content = local.tunnel_cname_target
  proxied = true
  ttl     = 1
}

# DNS records for SSH tunnel apps
resource "cloudflare_dns_record" "tunnel_ssh_app" {
  for_each = { for app in local.all_ssh_tunnel_apps : app.host => app }

  zone_id = local.zone_id
  name    = each.key
  type    = "CNAME"
  content = local.tunnel_cname_targets[each.value.tunnel]
  proxied = true
  ttl     = 1
}
