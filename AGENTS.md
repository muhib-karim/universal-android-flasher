# Universal Android Flasher — Agent Rules

## Release Distribution Rule (mandatory)

Every multi-platform release MUST publish everywhere automatically on a `v*` tag push:

- The release workflow (`Release Android OTG APK`) builds and verifies the signed APK, then runs the `publish-stores` job (`scripts/publish_stores.py`) to fan the release out to every channel in `apps/web-flasher/public/stores.json` and `docs/DISTRIBUTION.md`.
- **Zero-gate channels** publish from the tag push itself: GitHub Releases (APK + `.apk.sha256`), GitHub Pages WebUSB PWA, Obtainium (`apps/web-flasher/public/obtainium.json`), and Komi Store discovery (named APK + SHA-256 assets and Android topics).
- **Secret-gated channels** submit automatically the moment their repo secret exists: F-Droid (`FDROID_GITLAB_TOKEN`, GitLab MR to `fdroid/fdroiddata`) and IzzyOnDroid (`CODEBERG_TOKEN`, Codeberg inclusion issue). Unconfigured channels MUST be reported by secret name in the run summary and `distribution-report.json` — never silently skipped.
- **Manual vendor consoles** (Google Play, Amazon Appstore, Samsung Galaxy Store, Huawei AppGallery, etc.) are listed as `manual` with console names; never mark them `live` until actually published.
- A release is not complete until `publish-stores` is green. Re-run any tag with Actions → **Publish Stores** (`workflow_dispatch`).
- **Morphe is not an APK store**: it is a bytecode patcher for YouTube/Reddit that distributes patch bundles (`.mpp`) via Morphe Manager sources (`https://morphe.software/add-source?github=<owner>/<repo>`). Do not claim standalone APKs can be published to Morphe.
- The README homepage and WebUSB site MUST keep the store-distribution banner, badges, `stores.json`, `obtainium.json`, and `docs/DISTRIBUTION.md` in sync whenever a channel is added.
- Identity boundary: never mix secondary-identity handles, tokens, links, or commit identities into this Pro repository.

## Build & Test Constraints

- Never run Gradle/Android builds, npm installs, Playwright, or emulators locally on the low-power phone/VM host; all heavy builds and E2E QA run in GitHub Actions (or Colab).
- Local checks allowed: `python3 scripts/publish_stores.py --tag v2.2.2 --dry-run`, `python3 -m unittest discover -s scripts -p 'test_*.py'`, JSON validation, `node --check`.
- Before tagging, update `CHANGELOG.md`, `android/app/build.gradle.kts` (`versionName`/`versionCode`), `package.json`, `apps/web-flasher/package.json`, `package-lock.json`, `apps/web-flasher/src/App.tsx` (`APP_VERSION`), and `README.md`; rebuild, test, verify `apksigner`, then push `v*` tag and confirm `publish-stores` green.
