import {
  array,
  decodeJson,
  defineApp,
  defineProvider,
  header,
  jsonSchema,
  number,
  object,
  query,
  renameTools,
  router,
  secrets,
  string,
  type QueryContext,
} from "apps";
import { mcpRouter } from "apps/mcp";

const MCP_URL = "https://mapstools.googleapis.com/mcp";
const DIRECTIONS_URL = "https://routes.googleapis.com/directions/v2:computeRoutes";
const ELEVATION_URL = "https://maps.googleapis.com/maps/api/elevation/json";
const STREET_VIEW_URL = "https://maps.googleapis.com/maps/api/streetview";

const googleMaps = defineProvider({
  name: "Google Maps Platform",
  hosts: ["mapstools.googleapis.com", "routes.googleapis.com", "maps.googleapis.com"],
  auth: {
    apiKey: secrets({
      label: "Google Maps API key",
      fields: object({ key: string({ minLength: 1 }) }),
      // maps.googleapis.com reads the key only from the query string; the other hosts take the header.
      request: ({ key }) => [header("X-Goog-Api-Key", key), query("key", key)],
    }),
  },
});

const requirements = { user: { accounts: { googleMaps } } };
type Context = QueryContext<typeof requirements>;

const MCP_TOOLS = {
  search_places: "query",
  search_along_route: "query",
  resolve_names: "query",
  resolve_maps_urls: "query",
  lookup_weather: "query",
} as const;

const Point = object({ lat: number(), lng: number() });
const LatLng = object({ latLng: object({ latitude: number(), longitude: number() }) });

const Routes = object({
  routes: array(
    object({
      distanceMeters: number(),
      duration: string(),
      description: string().optional(),
      warnings: array(string()).optional(),
      polyline: object({ encodedPolyline: string() }),
      legs: array(
        object({
          steps: array(
            object({
              distanceMeters: number().optional(),
              startLocation: LatLng,
              navigationInstruction: object({ instructions: string().optional() }).optional(),
            }),
          ),
        }),
      ),
    }),
  ).optional(),
});

const DIRECTIONS_FIELDS = [
  "routes.distanceMeters",
  "routes.duration",
  "routes.description",
  "routes.warnings",
  "routes.polyline.encodedPolyline",
  "routes.legs.steps.distanceMeters",
  "routes.legs.steps.startLocation",
  "routes.legs.steps.navigationInstruction.instructions",
].join(",");

const waypoint = (place: string) => {
  const coordinates = /^(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)$/.exec(place);
  return coordinates
    ? { location: { latLng: { latitude: Number(coordinates[1]), longitude: Number(coordinates[2]) } } }
    : { address: place };
};

const directions = query(
  {
    description:
      "Google Maps step-by-step directions between two places by bicycle, car, foot, or transit: road and trail names, turns, distance, time, warnings, and the route's line as an encoded polyline. Use BICYCLE to check a bike route against the roads and trails Google knows. Places are addresses, place names, or 'lat,lng'. Times exclude live traffic. departure_time and arrival_time are RFC 3339 and apply to TRANSIT; set at most one.",
    input: object({
      origin: string({ minLength: 1 }),
      destination: string({ minLength: 1 }),
      via: jsonSchema({
        type: "array",
        items: { type: "string", minLength: 1 },
        maxItems: 10,
        description: "Places to pass through, in order.",
      }).optional(),
      travel_mode: jsonSchema({ type: "string", enum: ["BICYCLE", "DRIVE", "WALK", "TRANSIT"] }),
      departure_time: string().optional(),
      arrival_time: string().optional(),
    }),
  },
  async ({ user, fetch, signal }: Context, { origin, destination, via, travel_mode, departure_time, arrival_time }) => {
    const { routes = [] } = await decodeJson(
      await fetch(DIRECTIONS_URL, {
        method: "POST",
        headers: {
          ...user.accounts.googleMaps.headers(),
          "Content-Type": "application/json",
          "X-Goog-FieldMask": DIRECTIONS_FIELDS,
        },
        body: JSON.stringify({
          origin: waypoint(origin),
          destination: waypoint(destination),
          intermediates: (via as string[] | undefined)?.map((place) => ({ ...waypoint(place), via: true })),
          travelMode: travel_mode,
          departureTime: departure_time,
          arrivalTime: arrival_time,
          units: "IMPERIAL",
        }),
        signal,
      }),
      Routes,
    );
    const params = new URLSearchParams({
      api: "1",
      origin,
      destination,
      travelmode: { BICYCLE: "bicycling", DRIVE: "driving", WALK: "walking", TRANSIT: "transit" }[travel_mode as string]!,
    });
    if (via) params.set("waypoints", (via as string[]).join("|"));
    return {
      source: "Google Maps",
      map_url: `https://www.google.com/maps/dir/?${params}`,
      routes: routes.map(({ legs, polyline, ...route }) => ({
        ...route,
        steps: legs.flatMap(({ steps }) =>
          steps.map((step) => ({
            instruction: step.navigationInstruction?.instructions,
            distanceMeters: step.distanceMeters,
            start: [step.startLocation.latLng.latitude, step.startLocation.latLng.longitude],
          })),
        ),
        encodedPolyline: polyline.encodedPolyline,
      })),
    };
  },
);

const Panorama = object({
  status: string(),
  error_message: string().optional(),
  date: string().optional(),
  copyright: string().optional(),
  location: Point.optional(),
  pano_id: string().optional(),
});

const streetView = query(
  {
    description:
      "Google Street View photo of a spot, taken from the road or trail, with the month it was taken. Use it to see whether a road or trail exists and what riding it looks like: surface, shoulder, lanes, traffic, fences. Set heading to the compass direction of travel (0 north, 90 east) to look along a route. Returns found: false when no photo was taken within radius_meters, which is common on trails and says nothing about whether the trail exists.",
    input: object({
      lat: number(),
      lng: number(),
      heading: jsonSchema({ type: "number", minimum: 0, maximum: 360 }),
      radius_meters: jsonSchema({ type: "integer", minimum: 1, maximum: 1000 }).default(50),
    }),
  },
  async ({ user, fetch, signal }: Context, { lat, lng, heading, radius_meters }) => {
    const account = user.accounts.googleMaps;
    const request = async (path: string, parameters: Record<string, string>) =>
      fetch(account.url(`${STREET_VIEW_URL}${path}?${new URLSearchParams(parameters)}`), { signal });

    const panorama = await decodeJson(
      await request("/metadata", { location: `${lat},${lng}`, radius: String(radius_meters), source: "outdoor" }),
      Panorama,
    );
    if (panorama.status === "ZERO_RESULTS") return { found: false };
    if (panorama.status !== "OK") throw new Error(`Street View: ${panorama.status} ${panorama.error_message ?? ""}`);

    const photo = await request("", {
      pano: panorama.pano_id!,
      heading: String(heading),
      size: "640x480",
      return_error_code: "true",
    });
    if (!photo.ok) throw new Error(`Street View photo: HTTP ${photo.status}`);
    const bytes = new Uint8Array(await photo.arrayBuffer());
    return {
      found: true,
      source: panorama.copyright ?? "Google Maps",
      taken: panorama.date ?? null,
      camera: panorama.location ? { lat: panorama.location.lat, lng: panorama.location.lng } : null,
      map_url: `https://www.google.com/maps/@?${new URLSearchParams({
        api: "1",
        map_action: "pano",
        pano: panorama.pano_id!,
        heading: String(heading),
      })}`,
      photo: {
        type: "image",
        mimeType: "image/jpeg",
        data: btoa(Array.from(bytes, (byte) => String.fromCharCode(byte)).join("")),
      },
    };
  },
);

const Elevations = object({
  status: string(),
  error_message: string().optional(),
  results: array(object({ elevation: number(), location: Point })),
});

const elevation = query(
  {
    description:
      "Google Maps elevation profile along a route, with total climb and descent in meters. path is either 'enc:' followed by an encoded polyline, such as one from directions, or 'lat,lng|lat,lng|...'. It takes at most 512 points, so thin a longer track or send it in pieces. samples is how many evenly spaced heights to read; totals miss hills shorter than the spacing.",
    input: object({
      path: string({ minLength: 1 }),
      samples: jsonSchema({ type: "integer", minimum: 2, maximum: 512 }),
    }),
  },
  async ({ user, fetch, signal }: Context, { path, samples }) => {
    const url = `${ELEVATION_URL}?${new URLSearchParams({ path, samples: String(samples) })}`;
    const { status, error_message, results } = await decodeJson(
      await fetch(user.accounts.googleMaps.url(url), { signal }),
      Elevations,
    );
    if (status !== "OK") throw new Error(`Elevation: ${status} ${error_message ?? ""}`);
    const heights = results.map((result) => result.elevation);
    const changes = heights.slice(1).map((height, index) => height - heights[index]!);
    const total = (values: number[]) => Math.round(values.reduce((sum, value) => sum + value, 0));
    return {
      source: "Google Maps",
      climb_meters: total(changes.filter((change) => change > 0)),
      descent_meters: -total(changes.filter((change) => change < 0)),
      lowest_meters: Math.round(Math.min(...heights)),
      highest_meters: Math.round(Math.max(...heights)),
      profile: results.map(({ elevation: meters, location }) => [
        Number(location.lat.toFixed(5)),
        Number(location.lng.toFixed(5)),
        Math.round(meters),
      ]),
    };
  },
);

export default defineApp(requirements, async ({ user, cache, signal }) => {
  if (!user) return { tools: router({}) };
  const account = user.accounts.googleMaps;
  return {
    tools: router(
      {
        directions,
        street_view: streetView,
        elevation,
        places: renameTools(
          await mcpRouter({ url: MCP_URL, account, headers: account.headers(), cache, signal }, MCP_TOOLS),
          (name) => (Object.hasOwn(MCP_TOOLS, name) ? name : undefined),
        ),
      },
      {
        title: "Google Maps",
        description:
          "Google Maps directions (including bicycle), Street View photos, elevation, place search, places along a route, and weather.",
        instructions:
          "Keep searches in the lower price tier unless the user needs more: pageSize at most 5, includeExtendedDetails off, routing preference traffic-unaware. For places.lookup_weather, omit capabilities, weatherOptions, and airQualityOptions; use location, unitsSystem, date, and hour. Put the Google Maps source links right after the facts they support; in voice, say the results use Google Maps and that the sources are in the transcript. Check routes against Google Maps and link to it, and build route files from other sources: Google's terms do not allow copying its routes into another map. Use only with models configured not to train on this data.",
      },
    ),
  };
});
