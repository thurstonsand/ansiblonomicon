# Hermes is a public client: PKCE replaces the client secret, so none has to reach the host.
resource "cloudflare_zero_trust_access_application" "hermes" {
  account_id                = local.account_id
  name                      = "Hermes"
  type                      = "saas"
  auto_redirect_to_identity = true
  app_launcher_visible      = false
  allowed_idps              = [cloudflare_zero_trust_access_identity_provider.google.id]

  saas_app = {
    auth_type                        = "oidc"
    redirect_uris                    = ["https://hermes.${local.zone_name}/auth/callback"]
    grant_types                      = ["authorization_code_with_pkce", "refresh_tokens"]
    allow_pkce_without_client_secret = true
    scopes                           = ["openid", "email", "profile"]
    access_token_lifetime            = "24h"
    refresh_token_options            = { lifetime = "90d" }
  }

  policies = [
    { id = cloudflare_zero_trust_access_policy.hermes.id, precedence = 1 },
  ]
}

resource "cloudflare_zero_trust_access_policy" "hermes" {
  account_id       = local.account_id
  name             = "Hermes Household"
  decision         = "allow"
  session_duration = "24h"

  include = [
    { email = { email = "thurstonsand@gmail.com" } },
    { email = { email = "mariannebsand@gmail.com" } },
  ]

  lifecycle {
    create_before_destroy = true
  }
}

output "hermes_oidc_client_id" {
  value = cloudflare_zero_trust_access_application.hermes.saas_app.client_id
}
