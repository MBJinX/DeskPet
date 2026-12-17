#!/bin/bash
# Run from any directory: bash build.sh /path/to/atlas [destination.app]
set -euo pipefail
SOURCE="$(cd "$(dirname "$0")" && pwd)"
ATLAS="$(cd "${1:-$SOURCE/../atlas}" && pwd)"
APP="${2:-$SOURCE/build/金克丝桌宠.app}"
if [[ ! -f "$ATLAS/index.json" || "$APP" != *.app ]]; then
    echo '请提供含 index.json 的图集目录和 .app 输出路径。' >&2
    exit 1
fi
if [[ -e "$APP" && "$(plutil -extract CFBundleIdentifier raw "$APP/Contents/Info.plist" 2>/dev/null || true)" != "local.pixeljinx.desktop" ]]; then
    echo "目标已存在且不是同一桌宠，保留原文件。$APP" >&2
    exit 1
fi
BUILD="${JINX_BUILD:-$SOURCE/build}"
mkdir -p "$BUILD" "$(dirname "$APP")"
STAGE="$(mktemp -d "$BUILD/stage.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT
PRODUCT="$STAGE/金克丝桌宠.app"
BINARY="$PRODUCT/Contents/MacOS/JinxPet"
ASSETS="$PRODUCT/Contents/Resources"
mkdir -p "$PRODUCT/Contents/MacOS" "$ASSETS" "$STAGE/JinxPet.iconset"
cp "$SOURCE/Info.plist" "$PRODUCT/Contents/"
ditto --norsrc --noextattr "$ATLAS" "$ASSETS/atlas"
mkdir -p "$ASSETS/visits"
cp "$SOURCE"/../visits/{visits.json,*.png} "$ASSETS/visits/"
mkdir -p "$ASSETS/glances"
cp "$SOURCE"/../glances/*.png "$ASSETS/glances/"
cp "$SOURCE"/../view/sfx/swirl*.wav "$ASSETS/"
# Local artwork iterations can reuse a verified build of the same sources.
# Both the bundled resources and all previews are always rebuilt and checked.
SWIFT_SOURCES=("$SOURCE"/{Activity,Atlas,Visits,ActionPanel,Pet,main}.swift)
CACHED=""
if [[ "${JINX_REUSE_COMPILER_OUTPUT:-0}" == 1 ]]; then
    KEY="$({ xcrun swiftc -version; xcrun --show-sdk-version; shasum -a 256 "$SOURCE/build.sh" "${SWIFT_SOURCES[@]}"; } | shasum -a 256 | cut -d' ' -f1)"
    CACHED="$BUILD/pet-$KEY"
fi
if [[ -n "$CACHED" && -x "$CACHED" && -f "$CACHED.sha256" ]] && \
   [[ "$(shasum -a 256 "$CACHED" | cut -d' ' -f1)" == "$(cat "$CACHED.sha256")" ]]; then
    cp "$CACHED" "$BINARY"
else
    for ARCH in arm64 x86_64; do
        xcrun swiftc -parse-as-library -O -whole-module-optimization -module-cache-path "$BUILD/ModuleCache" \
          -target "$ARCH-apple-macosx12.0" "${SWIFT_SOURCES[@]}" \
          -o "$STAGE/$ARCH"
    done
    xcrun lipo -create "$STAGE/arm64" "$STAGE/x86_64" -output "$BINARY"
    if [[ -n "$CACHED" ]]; then
        cp "$BINARY" "$CACHED"
        shasum -a 256 "$CACHED" | cut -d' ' -f1 > "$CACHED.sha256"
    fi
fi
xcrun lipo "$BINARY" -verify_arch arm64 x86_64
"$BINARY" --icon "$STAGE/JinxPet.iconset"
iconutil -c icns "$STAGE/JinxPet.iconset" -o "$ASSETS/JinxPet.icns"
codesign --force --sign - --timestamp=none "$PRODUCT"
codesign --verify --strict "$PRODUCT"
"$BINARY" --check
if [[ -e "$APP" ]]; then mv "$APP" "$STAGE/previous.app"; fi
if ! mv "$PRODUCT" "$APP"; then
    if [[ -d "$STAGE/previous.app" ]]; then mv "$STAGE/previous.app" "$APP"; fi
    exit 1
fi
echo "$APP"
