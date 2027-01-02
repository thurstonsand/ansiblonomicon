# Google Maps

Google Maps for any agent: directions, Street View photos, elevation, place search, and weather. It holds no other service, so a scoped connection can give an agent maps alone. An agent that also navigates the car gets [Tesla](../tesla/) in the same connection.

| Tools         | Google service                                                                                       |
| ------------- | ---------------------------------------------------------------------------------------------------- |
| `directions`  | [Routes API](https://developers.google.com/maps/documentation/routes)                                |
| `street_view` | [Street View Static API](https://developers.google.com/maps/documentation/streetview)                |
| `elevation`   | [Elevation API](https://developers.google.com/maps/documentation/elevation)                          |
| `places.*`    | [Maps Experience agent tools](https://developers.google.com/maps/ai/maps-experience-agent-tools) MCP |

The MCP's `compute_routes` is left out because it returns no road names or turns; `directions` covers it. Native MCP schemas and responses, including attribution links, pass through unchanged. Every tool is a read and runs without approval.

`street_view` returns the photo as an image block, which Executor passes to the client as an image. It looks up the free metadata first, so a spot without a photo costs nothing.

## Account

`terraform/google/maps.tf` owns the billing-enabled `ansiblonomicon-maps` project, its enabled APIs, and an API key restricted to them. The Agent vault's **Google Maps Essentials API Key** item stores the key for connection and recovery; `GOOGLE_MAPS_API_KEY` in fnox resolves it, and each caller enters it in the app's **Accounts** tab. `maps.googleapis.com` accepts the key only in the query string, so the account places it both there and in the header.

Google permits unauthenticated tool discovery, so `mcpHealth` cannot validate the key, and the app has no health probe. Verify a connection with `places.resolve_names`, which is free and requires the key.

## Cost and terms

Each Google service has its own monthly free allowance, then bills per request: see [Google's pricing](https://developers.google.com/maps/billing-and-pricing/pricing). `places.search_along_route` always bills at the higher Pro rate. The app's instructions keep other searches in the lower tier. For `lookup_weather`, omit the advertised `capabilities`: explicitly requesting `["WEATHER"]` returns permission denied.

Use a model configured not to train on Google Maps data. Present the returned Google Maps links immediately after supported facts. The app caches tool metadata only, never Maps responses.

## First deploy

The deploy workflow updates existing apps; it does not create them. Register a new hosted app with slug `google-maps` before the first workflow run.
