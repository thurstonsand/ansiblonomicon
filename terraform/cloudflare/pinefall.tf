resource "cloudflare_calls_sfu_app" "pinefall_rehearsal" {
  account_id = local.account_id
  name       = "Pinefall dress rehearsal"

  lifecycle {
    # The provider reads the app by app_id but only saves uid on create, so app_id was copied from uid
    # into state by hand. Without this, the unset app_id forces a replacement and breaks live voice chat.
    ignore_changes = [app_id]
  }
}

resource "cloudflare_calls_turn_app" "pinefall_rehearsal" {
  account_id = local.account_id
  name       = "Pinefall dress rehearsal"
}
