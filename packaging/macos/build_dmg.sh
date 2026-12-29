#!/bin/sh
# Build UDM.app with PyInstaller and wrap it in a drag-to-install DMG.
#
# Usage: conda run -n mine packaging/macos/build_dmg.sh
# Output: dist/UDM-<version>-macos-<arch>.dmg
set -eu

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
PYTHON=${PYTHON:-python}
VERSION=$(tr -d '[:space:]' < "$ROOT/VERSION")
BUILD="$ROOT/build/macos"
DIST="$ROOT/dist"
STAGING="$BUILD/dmg"
DMG="$DIST/UDM-$VERSION-macos-$(uname -m).dmg"

rm -rf "$BUILD"
mkdir -p "$BUILD" "$DIST"

echo "Compiling the application icon"
# Assets.car carries the default, dark, clear, and tinted styles; UDM.icns is
# the fallback for systems before macOS 26. Needs Xcode 26 or later.
ICONS="$BUILD/icons"
mkdir -p "$ICONS"
xcrun actool "$ROOT/packaging/macos/UDM.icon" --compile "$ICONS" \
    --platform macosx --target-device mac --minimum-deployment-target 15.0 \
    --app-icon UDM --output-partial-info-plist "$BUILD/icon-info.plist" \
    --errors --warnings
for file in Assets.car UDM.icns; do
    [ -f "$ICONS/$file" ] || { echo "actool did not produce $file" >&2; exit 1; }
done

echo "Compiling the Safari extension"
# Users without developer tools get these prebuilt binaries; see
# udm/bridge/safari.py.
SAFARI_BIN="$BUILD/safari-bin"
PYTHONPATH="$ROOT" "$PYTHON" -c \
    "import sys; from udm.bridge.safari import compile_binaries; compile_binaries(sys.argv[1])" \
    "$SAFARI_BIN"

echo "Building UDM.app $VERSION"
UDM_ICON="$ICONS/UDM.icns" UDM_ICON_CATALOG="$ICONS/Assets.car" \
    UDM_SAFARI_BIN="$SAFARI_BIN" "$PYTHON" -m PyInstaller \
    --noconfirm --clean \
    --distpath "$BUILD/dist" \
    --workpath "$BUILD/work" \
    "$ROOT/packaging/udm.spec"

APP="$BUILD/dist/UDM.app"
# Building on a newer macOS can pull in libraries that older systems reject.
MINIMUM=$(plutil -extract LSMinimumSystemVersion raw "$APP/Contents/Info.plist")
echo "Checking that every binary supports macOS $MINIMUM"
find "$APP" -type f \( -perm -u+x -o -name '*.so' -o -name '*.dylib' \) \
    -exec xcrun vtool -arch "$(uname -m)" -show-build {} \; 2>/dev/null |
    awk -v limit="$MINIMUM" '
        / minos | version [0-9]/ { checked++ }
        / minos / && $2 + 0 > limit + 0 { print "Requires macOS " $2; bad = 1 }
        END { print checked + 0 " binaries checked"; exit bad || !checked }
    '
# PyInstaller signs ad hoc; re-sign the whole bundle so Apple silicon accepts
# the bundled FFmpeg and Qt plugins after any post-build changes.
codesign --force --deep --sign - "$APP"

echo "Packaging $DMG"
mkdir -p "$STAGING"
cp -R "$APP" "$STAGING/"
ln -s /Applications "$STAGING/Applications"
rm -f "$DMG"
# hdiutil fails intermittently with "Resource busy" while macOS scans the
# fresh bundle (common on CI runners), so retry a few times.
attempt=1
until hdiutil create -volname "UDM $VERSION" -srcfolder "$STAGING" -ov -format UDZO "$DMG" >/dev/null; do
    if [ "$attempt" -ge 5 ]; then
        echo "hdiutil failed after $attempt attempts" >&2
        exit 1
    fi
    attempt=$((attempt + 1))
    echo "hdiutil failed; retrying (attempt $attempt)"
    sleep 10
done

echo "Done: $DMG"
