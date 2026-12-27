# Universal Android Flasher release and distribution

This runbook applies to `muhib-karim/universal-android-flasher`. The Android package is `dev.muhibkarim.samsungotg.app`. The WebUSB PWA and Android OTG APK are separate surfaces.

Where [DISTRIBUTION.md](DISTRIBUTION.md) describes a channel as automatic or live, treat this runbook as the verified status.

## Release

[Release Android OTG APK](../.github/workflows/release.yml) builds, tests and signs the stable version, verifies the APK signature and attaches the APK and its `.sha256` file. Use a stable tag matching the Android version. Do not invoke the APK build to preview a past release; it can replace an attached asset. [Deploy WebUSB PWA to GitHub Pages](../.github/workflows/pages.yml) is the separate web publish path.

For an existing release, run **Preview exact distribution assets** in Actions with its complete stable tag (`vMAJOR.MINOR.PATCH`). The preview uses the built-in, read-scoped GitHub token. It verifies the release metadata and selected published bytes, rejects drafts/prereleases and digest mismatches, and performs no store writes. It does not create, replace, or move a release. Check each storefront separately: a check or a submission receipt does not establish a live listing.

This verifies both the APK digest in GitHub metadata and the published `.sha256` file. It does not install the app, exercise firmware flashing or claim vendor approval.

## Channels and credentials

| Channel | Status |
| --- | --- |
| GitHub Releases | Signed APK and checksum. Use this as the canonical Android distribution path. |
| GitHub Pages | WebUSB PWA, separate from the APK. |
| Obtainium | Direct APK update source tracking this GitHub repository; not a curated catalog listing. |
| F-Droid | An adapter and recipe exist; no approved listing or eligible reproducible build is established by the release preview. |
| IzzyOnDroid | An adapter exists; a receipt or listing must be checked independently. |
| Galaxy Store and Google Play | Not configured by this workflow. No paid or identity-verified enrollment is part of this runbook. |

The existing `Publish Stores` action can make external writes and is not a preview. Keep `FDROID_GITLAB_TOKEN` and `CODEBERG_TOKEN` unset unless their exact vendors, credentials, eligibility and publication policy are verified and approved. Keep the existing APK signing settings in the repo's GitHub Actions secrets (`ANDROID_KEYSTORE_B64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`). Do not rotate or reuse this release key just for store setup. Never put a secret value in code, an input, or logs.
