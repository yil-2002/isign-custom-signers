#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p dist ci-work
for app in Feather KSign; do
    readarray_compat() { python3 -c 'import json,sys; a=json.load(open("upstreams.json"))[sys.argv[1]]; print("\n".join(a[k] for k in ("url","commit","project","scheme","patch")))' "$1"; }
    meta="$(readarray_compat "$app")"
    url="$(sed -n '1p' <<<"$meta")"
    revision="$(sed -n '2p' <<<"$meta")"
    project="$(sed -n '3p' <<<"$meta")"
    scheme="$(sed -n '4p' <<<"$meta")"
    patch="$(sed -n '5p' <<<"$meta")"
    src="$ROOT/ci-work/$app"
    git init -q "$src"
    git -C "$src" remote add origin "$url"
    git -C "$src" fetch --depth=1 origin "$revision"
    git -C "$src" checkout --detach FETCH_HEAD
    test "$(git -C "$src" rev-parse HEAD)" = "$revision"
    git -C "$src" submodule update --init --recursive
    git -C "$src" apply --check "$ROOT/$patch"
    git -C "$src" apply "$ROOT/$patch"
    ISIGN_SWIFT_SDK="$(xcrun --sdk macosx --show-sdk-path)" python3 "$ROOT/tests/check_swift_contract.py" "$app" "$src"
    derived="$ROOT/ci-work/derived-$app"
    args=(-project "$project" -scheme "$scheme" -configuration Release -sdk iphoneos
          -destination 'generic/platform=iOS' -derivedDataPath "$derived"
          -skipPackagePluginValidation CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO
          CODE_SIGN_IDENTITY= AD_HOC_CODE_SIGNING_ALLOWED=NO ALWAYS_EMBED_SWIFT_STANDARD_LIBRARIES=NO
          DEPLOYMENT_LOCATION=NO ARCHS=arm64 ONLY_ACTIVE_ARCH=NO)
    cd "$src"
    xcodebuild "${args[@]}" -resolvePackageDependencies -onlyUsePackageVersionsFromResolvedFile
    xcodebuild "${args[@]}" -disableAutomaticPackageResolution build
    xcodebuild "${args[@]}" -disableAutomaticPackageResolution -showBuildSettings -json > "$derived/settings.json"
    product="$(python3 - "$derived/settings.json" "$scheme" <<'PY'
import json,sys
from pathlib import Path
matches=[x["buildSettings"] for x in json.load(open(sys.argv[1])) if x.get("target")==sys.argv[2] and x["buildSettings"].get("WRAPPER_EXTENSION")=="app"]
assert len(matches)==1,"expected exactly one app target"
settings=matches[0]
product=Path(settings["TARGET_BUILD_DIR"])/settings["FULL_PRODUCT_NAME"]
assert product.is_dir()
print(product)
PY
)"
    stage="$ROOT/ci-work/stage-$app"
    mkdir -p "$stage/Payload"
    target="$stage/Payload/$(basename "$product")"
    ditto "$product" "$target"
    executable="$(/usr/libexec/PlistBuddy -c 'Print CFBundleExecutable' "$target/Info.plist")"
    test "$(lipo -archs "$target/$executable")" = arm64
    lipo -info "$target/$executable"
    if codesign -d "$target" >/dev/null 2>&1; then codesign --remove-signature "$target"; fi
    test ! -e "$target/embedded.mobileprovision"
    if codesign -d "$target" >/dev/null 2>&1; then echo 'app remains signed' >&2; exit 1; fi
    # License text from the pinned source; no downloaded shared TLS private key.
    mkdir -p "$target/iSign-Notices"
    cp LICENSE "$target/iSign-Notices/LICENSE"
    for notice in LICENSE_ELLEKIT AltSourceKit/LICENSE NimbleKit/LICENSE; do
        if [[ -f "$notice" ]]; then cp "$notice" "$target/iSign-Notices/${notice//\//-}"; fi
    done
    cp "$ROOT/$patch" "$target/iSign-Notices/iSign.patch"
    cp "$ROOT/upstreams.json" "$target/iSign-Notices/upstreams.json"
    cd "$stage"
    ditto -c -k --norsrc --keepParent Payload "$ROOT/dist/$app-iSign-unsigned.ipa"
    cd "$ROOT"
done
cd dist
shasum -a 256 Feather-iSign-unsigned.ipa KSign-iSign-unsigned.ipa > SHA256SUMS
shasum -a 256 -c SHA256SUMS
