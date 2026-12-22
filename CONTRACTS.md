# Pinned upstream contracts

All line numbers below refer to the unmodified pinned commits in [upstreams.json](upstreams.json).

| Contract | Feather | KSign |
|---|---|---|
| UserDefaults serialized JSON key | `Feather/Backend/Observable/OptionsManager.swift:15,26–48,53–55` — `signing_options` | `Ksign/Backend/Observable/OptionsManager.swift:16,19–31` — same key |
| Bool / suffix fields | `OptionsManager.swift:87,89,151–152` — random, false | `OptionsManager.swift:58,60,130–131` — random, true |
| Random generator | `OptionsManager.swift:243–244` | `OptionsManager.swift:174–176` |
| Editable suffix | `Feather/Views/Settings/Signing Options/ConfigurationView.swift:62–79` | `Ksign/Views/Settings/Signing Options/ConfigurationView.swift:67–84` |
| PPQ toggle UI | `Feather/Views/Signing/Shared/SigningOptionsView.swift:21–24` | `Ksign/Views/Signing/Shared/SigningOptionsView.swift:20–23` |
| Actual bundle-ID change | `Feather/Views/Signing/SigningView.swift:123–130` — applies suffix if certificate PPQ flag and option are true | `Ksign/Views/Signing/SigningView.swift:130–137` — same logic |
| Server mode | `Feather/Backend/Server/ServerInstaller.swift:104–106`, `Feather/Views/Settings/Installation/Server & SSL/ServerView.swift:52–65`, `Feather/Views/Library/Install/InstallPreviewView.swift:19,62–69` | `Ksign/Backend/Server/ServerInstaller.swift:100–109`, `Ksign/Views/Settings/Installation/Server & SSL/ServerView.swift:14–29`, `Ksign/Views/Library/Install/InstallPreviewView.swift:22,52–68`, `BulkInstallProgressView.swift:18,40–56` |
| Loopback/IP switch | `Feather.ipFix` at `ServerInstaller.swift:108–110` and `ServerView.swift:51,67–68`. `ServerInstaller+TLS.swift:35–38,46–55` chooses LAN IP when false. | Same key at `ServerInstaller.swift:104–114`, `ServerView.swift:13,32–33`, `ServerInstaller+TLS.swift:35–38,46–56`. Static cached SNI. |
| Manifest endpoint | `Feather/Backend/Server/ServerInstaller+Compute.swift:23–30,41–58` | `Ksign/Backend/Server/ServerInstaller+Compute.swift:23–30,41–58` |
| Local port/path | `ServerInstaller.swift:19–20` random 4000–8000; URL path is UUID.ipa. | same |
| Sources | `Feather/Views/Sources/SourcesAddView.swift:38–53` recommended list; app startup `Feather/FeatherApp.swift:154–164` does not seed sources | `Ksign/FeatherApp.swift:85–105` seeds once via `hasInitializedBuiltInSources`; `Ksign/Backend/Storage/Storage+Sources.swift:95–105` adds four upstream sources |

Mode 0 = Fully Local; mode 1 = Semi Local. Both upstream readers used integer(forKey:), which returns 0 for missing keys even where SwiftUI declared 1. The patches use object(forKey:) with default 1, preserve persisted 0 and 1, and change Feather's two SwiftUI defaults to 1. Semi Local now binds and advertises 127.0.0.1. The incompatible LAN address switch is removed. KSign computes SNI each time instead of caching it. Fully Local stays selectable, using upstream SSL update/configuration. Shared upstream TLS key files are deliberately excluded from unsigned artifacts; Fully Local may require downloading certificates via upstream Settings before use.

Both upstream external contracts use `https://api.palera.in/genPlist` with exact query names `bundleid`, `name`, `version`, `fetchurl`; no icon parameter. Outer URL is `itms-services://?action=download-manifest&url=<percent-encoded manifest URL>`. Our endpoint is `https://ipa.148.116.94.239.nip.io/isign/semi-local/manifest.plist`. Swift URLComponents encode each field, explicitly escape plus, and encode the entire manifest URL once for the outer scheme. The HTTP IPA URL is generated on-device, never fetched by the endpoint.

Fresh signing_options now defaults to ppqProtection=true and ppqString=isign, saved in existing JSON. User editing stays available. Existing saved preferences remain authoritative. Dynamic protection and core signing are unchanged. PPQ Protection changes the bundle identifier; it does not guarantee avoiding Apple verification or a stall.

## Licensing

Top-level upstream LICENSE is GPL-3.0 in both. AltSourceKit/LICENSE and NimbleKit/LICENSE preserve their individual attribution; KSign additionally has LICENSE_ELLEKIT. CI packages the upstream license texts, exact pin manifest and patch into iSign-Notices. Before any distribution, make corresponding source available from pinned upstream + patches and preserve additional dependency notices. This project only prepares unsigned test artifacts.

## CI

Use [GitHub's macOS 15 runner documentation](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-arm64-Readme.md). Xcode 26.3 is listed. The workflow checks exact Xcode and installed iphoneos SDK, fetches pinned gitlinks recursively, requires clean patch application, verifies URL encoding on runner, builds each Release app with signing disabled, checks main arm64 Mach-O, and emits unsigned ZIP/IPA + SHA256SUMS. Actual iOS build remains pending.
