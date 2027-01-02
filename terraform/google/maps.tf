resource "google_project" "maps" {
  name            = "Maps Essentials"
  project_id      = "ansiblonomicon-maps"
  billing_account = local.billing_account
}

locals {
  maps_services = toset([
    "elevation-backend.googleapis.com",
    "mapstools.googleapis.com",
    "routes.googleapis.com",
    "street-view-image-backend.googleapis.com",
  ])
}

resource "google_project_service" "maps" {
  for_each = setunion(["apikeys.googleapis.com"], local.maps_services)

  project = google_project.maps.project_id
  service = each.value
}

resource "google_apikeys_key" "maps" {
  project      = google_project.maps.project_id
  name         = "executor"
  display_name = "Executor Maps Essentials"

  restrictions {
    dynamic "api_targets" {
      for_each = local.maps_services

      content {
        service = api_targets.value
      }
    }
  }

  depends_on = [google_project_service.maps]
}

output "maps_api_key" {
  value     = google_apikeys_key.maps.key_string
  sensitive = true
}
