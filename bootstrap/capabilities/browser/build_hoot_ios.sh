#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXT_DIR="${SCRIPT_DIR}/files/hoot"
APP_ICON="${SCRIPT_DIR}/hoot-app-icon-1024.png"
TEAM_ID="${APPLE_DEVELOPMENT_TEAM:-6JMB7W6NB4}"
BUNDLE_ID="${HOOT_BUNDLE_ID:-com.thurstonsand.Hoot}"
BUILD_ROOT="${HOOT_IOS_BUILD_DIR:-${HOME}/.cache/hoot-ios}"
DESTINATION="generic/platform=iOS"
INSTALL_DEVICE=""
SIMULATOR_UDID=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --install)
      INSTALL_DEVICE="$2"
      shift 2
      ;;
    --simulator)
      SIMULATOR_UDID="$2"
      DESTINATION="platform=iOS Simulator,id=${SIMULATOR_UDID}"
      shift 2
      ;;
    --build-dir)
      BUILD_ROOT="$2"
      shift 2
      ;;
    *)
      echo "usage: $0 [--install <device-udid> | --simulator <sim-udid>] [--build-dir <dir>]" >&2
      exit 2
      ;;
  esac
done

PROJ_DIR="${BUILD_ROOT}/project"
DERIVED_DIR="${BUILD_ROOT}/DerivedData"

rm -rf "${PROJ_DIR}"
mkdir -p "${PROJ_DIR}"

xcrun safari-web-extension-converter \
  --ios-only \
  --app-name Hoot \
  --bundle-identifier "${BUNDLE_ID}" \
  --swift \
  --no-open \
  --no-prompt \
  --force \
  --project-location "${PROJ_DIR}" \
  "${EXT_DIR}"

# Replace generated default icon with Hoot's 1024x1024 midnight-sky owl app icon.
APPICONSET="${PROJ_DIR}/Hoot/Hoot/Assets.xcassets/AppIcon.appiconset"
if [[ -d "${APPICONSET}" && -f "${APP_ICON}" ]]; then
  cp "${APP_ICON}" "${APPICONSET}/AppIcon.png"
  cat <<'JSON' > "${APPICONSET}/Contents.json"
{
  "images": [
    {
      "filename": "AppIcon.png",
      "idiom": "universal",
      "platform": "ios",
      "size": "1024x1024"
    }
  ],
  "info": {
    "author": "xcode",
    "version": 1
  }
}
JSON
fi

SIGN_ARGS=(
  "DEVELOPMENT_TEAM=${TEAM_ID}"
  "CODE_SIGN_STYLE=Automatic"
)
if [[ -n "${SIMULATOR_UDID}" ]]; then
  SIGN_ARGS=("CODE_SIGNING_ALLOWED=NO")
fi

xcodebuild \
  -project "${PROJ_DIR}/Hoot/Hoot.xcodeproj" \
  -scheme "Hoot" \
  -configuration Release \
  -destination "${DESTINATION}" \
  -derivedDataPath "${DERIVED_DIR}" \
  -allowProvisioningUpdates \
  "${SIGN_ARGS[@]}" \
  build

if [[ -n "${SIMULATOR_UDID}" ]]; then
  APP_PATH="${DERIVED_DIR}/Build/Products/Release-iphonesimulator/Hoot.app"
  xcrun simctl install "${SIMULATOR_UDID}" "${APP_PATH}"
  echo "Installed Simulator app: ${APP_PATH}"
else
  APP_PATH="${DERIVED_DIR}/Build/Products/Release-iphoneos/Hoot.app"
  echo "Built signed iOS app: ${APP_PATH}"
  if [[ -n "${INSTALL_DEVICE}" ]]; then
    xcrun devicectl device install app --device "${INSTALL_DEVICE}" "${APP_PATH}"
    echo "Installed on device ${INSTALL_DEVICE}"
  fi
fi
