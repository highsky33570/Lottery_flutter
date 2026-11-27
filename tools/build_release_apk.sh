#!/usr/bin/env bash
# Build release APK and copy to dist/ for phone sideload testing.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/app"
DIST="$ROOT/dist"
export PATH="${HOME}/development/flutter/bin:${HOME}/development/jdk-17/bin:${PATH}"
export JAVA_HOME="${JAVA_HOME:-$HOME/development/jdk-17}"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"

mkdir -p "$DIST"
cd "$APP"

# Optional: pass API base for release, e.g.
#   ./tools/build_release_apk.sh http://192.168.1.20:8787
API_BASE="${1:-}"
DEFINE_ARGS=()
if [[ -n "$API_BASE" ]]; then
  DEFINE_ARGS+=(--dart-define="API_BASE=${API_BASE}")
fi

echo "==> flutter pub get"
flutter pub get

# arm64-only keeps APK small for phone sideload (and saves disk on this VM).
echo "==> flutter build apk --release --target-platform android-arm64 ${DEFINE_ARGS[*]:-}"
flutter build apk --release --target-platform android-arm64 "${DEFINE_ARGS[@]}"

SRC="$APP/build/app/outputs/flutter-apk/app-release.apk"
OUT="$DIST/cn_lottery-release.apk"
cp -f "$SRC" "$OUT"
ls -lh "$OUT"
echo "Ready to copy to phone: $OUT"
echo "Install: adb install -r \"$OUT\""
