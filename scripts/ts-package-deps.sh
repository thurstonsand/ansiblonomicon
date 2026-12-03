#!/usr/bin/env bash
set -euo pipefail

PI_ROOT_DIRS=(
  "bootstrap/capabilities/agent-harness/configuration/assets/pi/extensions"
  "bootstrap/capabilities/agent-harness/configuration/assets/pi/permissions"
)

find_pi_package_json() {
  local pi_bin=""
  pi_bin="$(command -v pi 2>/dev/null || true)"
  if [[ -z "$pi_bin" ]]; then
    echo "Could not find 'pi' on PATH." >&2
    return 1
  fi

  if command -v mise >/dev/null 2>&1; then
    local mise_pi_bin=""
    mise_pi_bin="$(mise which pi 2>/dev/null || true)"
    if [[ -n "$mise_pi_bin" ]]; then
      pi_bin="$mise_pi_bin"
    fi
  fi

  node - "$pi_bin" <<'NODE'
const fs = require("fs");
const path = require("path");
const realBin = fs.realpathSync(process.argv[2]);
for (let dir = path.dirname(realBin); ; dir = path.dirname(dir)) {
  const packageJson = path.join(dir, "package.json");
  if (fs.existsSync(packageJson) && require(packageJson).name === "@earendil-works/pi-coding-agent") {
    process.stdout.write(packageJson);
    process.exit(0);
  }
  if (path.dirname(dir) === dir) break;
}
console.error(`Could not find pi-coding-agent's package.json above ${realBin}.`);
process.exit(1);
NODE
}

collect_package_dirs() {
  find "${PI_ROOT_DIRS[@]}" -name package.json -not -path '*/node_modules/*' -exec dirname {} \; | sort
}

package_has_dependency() {
  local name="$1"
  node - "$name" <<'NODE'
const pkg = require("./package.json");
const name = process.argv[2];
if (pkg.dependencies?.[name] || pkg.devDependencies?.[name] || pkg.peerDependencies?.[name]) {
  process.exit(0);
}
process.exit(1);
NODE
}

PI_PACKAGE_JSON="$(find_pi_package_json)"
PI_VERSION="$(node -p "require(process.argv[1]).version" "$PI_PACKAGE_JSON")"

# Pi hands extensions its own bundled typebox as a virtual module at runtime, so a
# package that floats its own copy typechecks against a version it will never run
# on. Pi pins typebox exactly; match that pin exactly, or the mismatch is silent.
PI_TYPEBOX_VERSION="$(node -p "require(process.argv[1]).dependencies.typebox ?? ''" "$PI_PACKAGE_JSON")"
if [[ -z "$PI_TYPEBOX_VERSION" ]]; then
  echo "Pi ${PI_VERSION} no longer depends on typebox; the virtual-module pin below is stale." >&2
  exit 1
fi

# @types/node describes the runtime, so it belongs to the Node these packages are
# reconciled onto, not to whatever DefinitelyTyped published most recently. Tracking
# `latest` types APIs that do not exist yet on the installed Node and hides ones that
# were removed, and tsc believes it either way.
NODE_TYPES_VERSION="^$(node -p 'process.versions.node.split(".")[0]')"

mapfile -t PACKAGE_DIRS < <(collect_package_dirs)

if [[ ${#PACKAGE_DIRS[@]} -eq 0 ]]; then
  echo "No TypeScript package.json files found under ${PI_ROOT_DIRS[*]}"
  exit 0
fi

UPDATED=0

for dir in "${PACKAGE_DIRS[@]}"; do
  echo "==> Updating deps in $dir"
  (
    cd "$dir"
    npm install

    # A Pi range keeps its floor while the installed Pi fits it; `npm update` below
    # moves the lockfile. Only a Pi outside the range raises the floor.
    harness_deps="$(PI_VERSION="$PI_VERSION" node <<'NODE'
const pkg = require("./package.json");
const piNames = [
  "@earendil-works/pi-agent-core",
  "@earendil-works/pi-ai",
  "@earendil-works/pi-coding-agent",
  "@earendil-works/pi-tui",
];
const parse = (v) => v.split(".").map(Number);
const [major, minor, patch] = parse(process.env.PI_VERSION);
for (const name of piNames) {
  const range = pkg.devDependencies?.[name];
  if (!range) continue;
  const floor = /^\^(\d+\.\d+\.\d+)$/.exec(range);
  if (!floor) throw new Error(`${name}'s devDependency range ${range} is not ^X.Y.Z`);
  const [fMajor, fMinor, fPatch] = parse(floor[1]);
  const below = major !== fMajor ? major < fMajor : minor !== fMinor ? minor < fMinor : patch < fPatch;
  if (below) throw new Error(`pi ${process.env.PI_VERSION} is older than ${name}'s floor ${range}; update Pi first`);
  if (major !== fMajor) console.log(`${name}@${process.env.PI_VERSION}`);
}
NODE
)"
    mapfile -t HARNESS_DEPS < <(printf '%s' "$harness_deps")

    AUX_DEPS=()
    if package_has_dependency typescript; then
      AUX_DEPS+=("typescript@latest")
    fi
    if package_has_dependency @types/node; then
      AUX_DEPS+=("@types/node@${NODE_TYPES_VERSION}")
    fi

    if [[ ${#HARNESS_DEPS[@]} -gt 0 || ${#AUX_DEPS[@]} -gt 0 ]]; then
      npm install --save-dev "${HARNESS_DEPS[@]}" "${AUX_DEPS[@]}"
    fi

    # Biome's config schema names an exact release; keep the manifest in sync.
    if package_has_dependency @biomejs/biome; then
      npm install --save-dev --save-exact "@biomejs/biome@latest"
    fi

    # Separate from the batch above because this one must land without a caret;
    # a range would let `npm update` float it off pi's pin again.
    if package_has_dependency typebox; then
      npm install --save-dev --save-exact "typebox@${PI_TYPEBOX_VERSION}"
    fi

    npm update
  )
  UPDATED=$((UPDATED + 1))
done

# Bumping @biomejs/biome above leaves every biome.json declaring the schema of
# the version it was written against, which biome then complains about on each
# lint run. Migrate the configs to match the binary that just landed.
MIGRATED=0
while IFS= read -r config; do
  config_dir="$(dirname "$config")"
  echo "==> Migrating biome config in $config_dir"
  (cd "$config_dir" && npx --no-install biome migrate --write)
  MIGRATED=$((MIGRATED + 1))
done < <(find "${PI_ROOT_DIRS[@]}" -name biome.json -not -path '*/node_modules/*' | sort)

echo "Updated $UPDATED TypeScript package(s) and $MIGRATED biome config(s). Pi ranges checked against pi ${PI_VERSION}, typebox pinned to ${PI_TYPEBOX_VERSION}, @types/node to ${NODE_TYPES_VERSION}."
