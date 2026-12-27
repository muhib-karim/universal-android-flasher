# Universal Android Flasher — Every Release, Everywhere, Automatically

> **Release distribution rule (mandatory).** Every `v*` tag push runs the `Release Android OTG APK` workflow, which builds and verifies the signed APK and then runs the `publish-stores` job (`scripts/publish_stores.py`). That job fans the release out to **every** channel in this document and `apps/web-flasher/public/stores.json`. Zero-gate channels publish from the tag push itself; token-gated channels submit themselves automatically the moment their repository secret exists. Unconfigured channels are reported by secret name in the run summary — never skipped silently. A release is not complete until `publish-stores` is green.
>
> Re-run the fan-out for any existing tag: Actions → **Publish Stores** → Run workflow, or `gh workflow run publish-stores.yml -f tag=v2.2.2`.

Machine-readable registry: [`apps/web-flasher/public/stores.json`](../apps/web-flasher/public/stores.json), served on the WebUSB site at `https://muhib-karim.github.io/universal-android-flasher/stores.json`. Obtainium config: [`apps/web-flasher/public/obtainium.json`](../apps/web-flasher/public/obtainium.json).

## Can releases be published to Obtainium, Komi, and Morphe?

| Service | Verdict | How Universal Android Flasher ships there |
| --- | --- | --- |
| **Obtainium** | **Yes — live** | Obtainium is an open-source Android installer/updater that tracks GitHub Releases and F-Droid/IzzyOnDroid sources directly. Add [`https://muhib-karim.github.io/universal-android-flasher/obtainium.json`](https://muhib-karim.github.io/universal-android-flasher/obtainium.json) once, or use `obtainium://add/https://github.com/muhib-karim/universal-android-flasher`; it matches `universal-android-flasher-v*.apk` on every release and auto-updates. No store submission exists or is needed. |
| **Komi Store** (formerly GitHub Store) | **Yes — discoverable** | [Komi Store](https://komistore.app/) indexes open-source GitHub releases that ship real platform installers (APK, EXE/MSI, DMG, AppImage/DEB). Its daily discovery pipeline finds eligible repos from GitHub search (installer assets + topics); there is no upload API. We publish a named APK + `.sha256` asset on every release and keep Android/Obtainium/F-Droid topics current. Users can also search or add the repo directly in Komi. |
| **Morphe** | **Not an APK store — not applicable** | [Morphe](https://morphe.software/) is an Android bytecode patcher for YouTube, YouTube Music, and Reddit; it distributes **patch bundles (`.mpp`) as Morphe Manager sources**, not standalone APKs. Universal Android Flasher is a standalone app, so it cannot be published to Morphe. Morphe distribution applies only to dedicated Morphe patch repositories via `https://morphe.software/add-source?github=<owner>/<repo>`. |

## Tier 1 — Zero-gate channels (publish from every tag push, no secrets)

| Channel | Platforms | What the release job does |
| --- | --- | --- |
| **GitHub Releases** | Android | Signed R8 release APK (`universal-android-flasher-v<tag>.apk`), APK Signature Scheme v2/v3 verified with `apksigner`, `.apk.sha256` checksum, and release notes from `CHANGELOG.md`. Source of truth every other channel points to. |
| **GitHub Pages / WebUSB PWA** | Browser (Chrome/Edge/Brave WebUSB) | Deploys `apps/web-flasher` to `https://muhib-karim.github.io/universal-android-flasher/` with strict CSP, `stores.json`, `obtainium.json`, and the store-distribution banner. |
| **Obtainium** | Android | `obtainium.json` tracks the GitHub release APK (`apkFilterRegEx: universal-android-flasher-v.*\.apk$`). Reload the config or add the repo URL once; every new tag updates automatically. |
| **Komi Store** | Android · Desktop | Indexed from GitHub Releases by Komi's daily discovery pipeline. Named `.apk` asset, SHA-256 sidecar, description, and `android` / `kotlin` / `obtainium` / `komi-store` topics keep the repo discoverable. |

## Tier 2 — Auto-submit channels (one secret → automatic on every release)

| Channel | Platforms | Secret | Automatic action |
| --- | --- | --- | --- |
| **F-Droid** | Android | `FDROID_GITLAB_TOKEN` | `publish_stores.py` opens an idempotent GitLab merge request to `fdroid/fdroiddata` adding `metadata/dev.muhibkarim.samsungotg.app.yml` from [`packaging/fdroid/dev.muhibkarim.samsungotg.app.yml`](../packaging/fdroid/dev.muhibkarim.samsungotg.app.yml), together with the `fastlane/` metadata in this repo. After F-Droid accepts and builds the recipe, every tag auto-updates from the recipe's `Tags` update check. |
| **IzzyOnDroid** | Android | `CODEBERG_TOKEN` | Opens an inclusion issue on Codeberg `IzzyOnDroid/repodata` when one is not already open. Once accepted, IzzyOnDroid tracks GitHub Releases and republishes each release automatically; no further submission is needed. |

Secrets must be repository secrets on `muhib-karim/universal-android-flasher`. Tokens only need the minimum scopes for their upstream (GitLab API token for `fdroid/fdroiddata`; Codeberg token with repository issue permission). When a secret is absent, the job reports `unconfigured` with the secret name in the run summary — it never fails or silently skips the channel.

## Tier 3 — Vendor consoles (account onboarding required, listed as `manual`)

| Channel | Platforms | Why manual | Console |
| --- | --- | --- | --- |
| **Google Play** | Android | Play Console developer account, AAB + review. A future Play AAB can be wired through Gradle/fastlane once the console account and service account exist. | <https://play.google.com/console> |
| **Amazon Appstore** | Android · Fire TV | Amazon Developer Console submission and review. | <https://developer.amazon.com/apps-and-games/console> |
| **Samsung Galaxy Store** | Android (Galaxy) | Galaxy Store Seller Portal submission and review. | <https://seller.samsungapps.com/> |
| **Huawei AppGallery** | Android | AppGallery Connect submission and review. | <https://developer.huawei.com/consumer/en/appgallery/> |

These are reported as `manual` in the distribution report and run summary, never as failures and never as `live` until actually published. APK mirrors such as APKMirror, APKPure, Uptodown, and Aptoide are not automated upstream — we keep publishing to GitHub Releases, Obtainium, Komi Store, F-Droid, and IzzyOnDroid, which those trackers can index.

## Per-release artifacts and reports

`publish-stores` checks or produces:

- `distribution-report.json` — per-channel status (`live`, `submitted`, `existing`, `auto-on-secret`/`unconfigured`, or `manual`), uploaded as a workflow artifact and appended to the GitHub Actions step summary.
- Release verification — both required assets exist (`universal-android-flasher-v<tag>.apk` and `.apk.sha256`); the APK's computed SHA-256 matches the `.sha256` sidecar; `obtainium.json` matches the app id and APK filter.
- Auto-submission logs for F-Droid and IzzyOnDroid when their tokens exist.

## Verification

```bash
python3 scripts/publish_stores.py --tag v2.2.2 --dry-run
python3 -m unittest discover -s scripts -p 'test_*.py'
# In CI, after the release job:
python3 scripts/publish_stores.py --tag "$GITHUB_REF_NAME" --verify-release --summary "$GITHUB_STEP_SUMMARY"
```

## Adding a store

1. Add the channel to `apps/web-flasher/public/stores.json` and `apps/web-flasher/src/stores.ts`.
2. Add an adapter (secret-gated) or documented manual entry in `scripts/publish_stores.py`.
3. Update [`docs/DISTRIBUTION.md`](DISTRIBUTION.md), the README distribution banner, and the WebUSB site store section.
4. Run `python3 scripts/publish_stores.py --tag <latest-tag> --dry-run` and the unit tests before pushing.
