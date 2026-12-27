export type StoreTier = "zero-gate" | "auto-secret" | "manual";

export interface StoreChannel {
  id: string;
  name: string;
  platforms: string;
  tier: StoreTier;
  mode: string;
  url: string;
  note: string;
  secret?: string;
}

/**
 * Mirror of apps/web-flasher/public/stores.json (machine-readable registry).
 * Keep both in sync when adding or changing a distribution channel.
 */
export const STORE_CHANNELS: readonly StoreChannel[] = [
  {
    id: "github-releases",
    name: "GitHub Releases",
    platforms: "Android",
    tier: "zero-gate",
    mode: "Published on tag push",
    url: "https://github.com/muhib-karim/universal-android-flasher/releases/latest",
    note: "Signed R8 release APK (APK Signature Scheme v2/v3 verified) plus .apk.sha256 — the source of truth every other channel pulls from.",
  },
  {
    id: "github-pages",
    name: "GitHub Pages · WebUSB PWA",
    platforms: "Browser (Chrome · Edge · Brave)",
    tier: "zero-gate",
    mode: "Deployed from main",
    url: "https://muhib-karim.github.io/universal-android-flasher/",
    note: "Zero-install browser WebUSB flasher with OPFS zero-RAM cache, live catalog, stores.json, and obtainium.json.",
  },
  {
    id: "obtainium",
    name: "Obtainium",
    platforms: "Android",
    tier: "zero-gate",
    mode: "GitHub Releases auto-update",
    url: "./obtainium.json",
    note: "Add obtainium.json once (or the repo URL) and Obtainium tracks universal-android-flasher-v*.apk on every release.",
  },
  {
    id: "komi",
    name: "Komi Store",
    platforms: "Android · Windows · macOS · Linux",
    tier: "zero-gate",
    mode: "Indexed from GitHub Releases",
    url: "https://komistore.app/",
    note: "Komi's daily discovery indexes GitHub releases with installable binaries. Named APK + SHA-256 assets and Android/Obtainium/F-Droid topics keep it discoverable; no upload API needed.",
  },
  {
    id: "fdroid",
    name: "F-Droid",
    platforms: "Android",
    tier: "auto-secret",
    mode: "Recipe in repo + auto MR to fdroiddata",
    url: "https://f-droid.org/",
    note: "packaging/fdroid/dev.muhibkarim.samsungotg.app.yml opens a GitLab MR automatically when FDROID_GITLAB_TOKEN is set.",
    secret: "FDROID_GITLAB_TOKEN",
  },
  {
    id: "izzyondroid",
    name: "IzzyOnDroid",
    platforms: "Android",
    tier: "auto-secret",
    mode: "Auto inclusion request · GitHub release tracking",
    url: "https://apt.izzysoft.de/fdroid/",
    note: "An inclusion issue opens automatically on Codeberg IzzyOnDroid/repodata when CODEBERG_TOKEN is set; updates then track GitHub Releases.",
    secret: "CODEBERG_TOKEN",
  },
  {
    id: "google-play",
    name: "Google Play",
    platforms: "Android",
    tier: "manual",
    mode: "Play Console (AAB + review)",
    url: "https://play.google.com/console",
    note: "Requires Play Console developer account and service credentials; reported as manual in every distribution report.",
  },
  {
    id: "amazon",
    name: "Amazon Appstore",
    platforms: "Android · Fire TV",
    tier: "manual",
    mode: "Amazon Developer Console",
    url: "https://developer.amazon.com/apps-and-games/console",
    note: "Requires Amazon Developer Console onboarding and review.",
  },
  {
    id: "samsung",
    name: "Samsung Galaxy Store",
    platforms: "Android (Galaxy)",
    tier: "manual",
    mode: "Galaxy Store Seller Portal",
    url: "https://seller.samsungapps.com/",
    note: "Requires Galaxy Store Seller Portal onboarding and review.",
  },
  {
    id: "huawei",
    name: "Huawei AppGallery",
    platforms: "Android",
    tier: "manual",
    mode: "AppGallery Connect",
    url: "https://developer.huawei.com/consumer/en/appgallery/",
    note: "Requires AppGallery Connect onboarding and review.",
  },
];
