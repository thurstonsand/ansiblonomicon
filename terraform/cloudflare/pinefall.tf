resource "cloudflare_calls_sfu_app" "pinefall_rehearsal" {
  account_id = local.account_id
  name       = "Pinefall dress rehearsal"
}

resource "cloudflare_calls_turn_app" "pinefall_rehearsal" {
  account_id = local.account_id
  name       = "Pinefall dress rehearsal"
}
