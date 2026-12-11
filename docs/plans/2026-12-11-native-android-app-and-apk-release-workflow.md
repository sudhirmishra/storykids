---
title: Native Android App (Kotlin + Jetpack Compose) & Tag-Triggered APK Release Workflow
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
created: 2026-12-11
---

# Native Android App & Tag-Triggered APK Release Workflow

## Goal Capsule

- **Objective:** Readers on Android can install a standalone, offline-capable StoryKids APK built and published automatically as a GitHub Release artifact whose release version is a UTC date-time up to seconds (`vYYYY.MM.DD-HHMMSS`), triggered by pushing a release tag (or manual dispatch).
- **Means:** Add a native Kotlin + Jetpack Compose + AndroidX Media3 Android application under `android/` that bundles the CMS-compiled `dist/data/` and `dist/assets/` offline, paired with a SHA-256-compatible GitHub Actions workflow `.github/workflows/android-release.yml` and helper scripts in `scripts/`.
- **Authority Hierarchy:** User-settled decisions in this session > existing StoryKids CMS/web contracts (`cms/builder.py`, `web/js/*`) > engineering defaults in this plan.
- **Stop Conditions:** Stop if any settled decision is invalidated, if Python tests fail, if Android asset sync breaks existing CMS behavior, or if CI verification reveals an unresolvable build/signing blocker.
- **Execution Profile:** Autonomous end-to-end LFG run (`ce-plan` -> `ce-work` -> `ce-simplify-code` -> `ce-code-review` -> `ce-compound` -> `ce-test-browser` -> `ce-commit-push-pr` -> `ce-babysit-pr`).
- **Owner:** Implementing agent (`ce-work`) builds and verifies; user owns final PR merge and optional persistent keystore secret setup.

## Product Contract

### Requirements

- **R1 (Native Android Storybook Reader):** Provide a native Kotlin + Jetpack Compose Android app (`com.storykids.app`) with feature parity across the three StoryKids screens:
  - **Library screen:** Warm StoryKids header (`☀️ StoryKids`), localized tagline, global language switcher (`en`/`hi`/`es` + any story languages), story count badge, scrollable story cards with 4:3 WebP covers (or storyboard prompt card fallback), age pill, scene/language chips, and Read & Listen CTA.
  - **Reader screen:** Back navigation, story title, scene counter, compact language switcher, tappable progress dots, native swipeable `HorizontalPager` displaying 4:3 artwork (or scrollable storyboard prompt card fallback) + playing indicator + edge prev/next buttons, interactive `FlowRow` word tokens with 60fps karaoke highlighting and tap-a-word audio replay, and kid-friendly bottom controls (Prev, Replay, Play/Pause, `1.0x`/`0.8x` speed toggle, `Auto` advance toggle, Next).
  - **End-of-Story Celebration screen:** Celebration heading, story title, Story Moral box, interactive Word Explorer chips (`🔊 word`) playing isolated word audio, Try Another Language switcher, Read Again, and More Stories actions.
- **R2 (Offline CMS Data & Media Bundling):** Bundle CMS-compiled `dist/data/` (`catalog.json`, `stories/<slug>.json`) and `dist/assets/` (WebP artwork + MP3 narration) into `android/app/src/main/assets/` at build time without committing duplicate generated binaries to Git.
- **R3 (Interactive Audio & Tap-a-Word Engine):** Use AndroidX Media3 (`ExoPlayer`) to play bundled `asset:///` MP3 narration at `1.0x` or `0.8x`, highlight active words using millisecond word timings (`start_ms`/`end_ms`), auto-advance scenes when enabled, and replay tapped single words cleanly using `MediaItem.ClippingConfiguration` with `TextToSpeech` fallback if audio is absent.
- **R4 (Tag-Triggered GitHub Actions Release Workflow):** `.github/workflows/android-release.yml` builds the static CMS output, syncs assets into `android/`, runs unit tests, builds a signed release APK, and publishes the APK (plus `.sha256` checksum) to a GitHub Release when triggered by a `v*` tag push (or manual `workflow_dispatch`). Also runs build & unit tests on `pull_request` without creating a release.
- **R5 (Date-Time Release Number up to Seconds):** Use UTC timestamp format `vYYYY.MM.DD-HHMMSS` (e.g., `v2026.12.11-062000`) for release tags and `YYYY.MM.DD-HHMMSS` for Android `versionName`, plus a monotonically increasing per-second `versionCode`. Provide a helper script `scripts/tag-release.sh` to create and push a UTC timestamp tag in one command.
- **R6 (SHA-256 Git Compatibility & Sideloadable APK Signing):** Use SHA-256-compatible `git fetch` checkout matching `.github/workflows/deploy.yml`, and sign release APKs with optional GitHub Actions keystore secrets (`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`), falling back to a CI-generated PKCS12 keystore when secrets are not yet configured so every release APK is immediately installable on Android.
- **R7 (No Regression to Existing CMS/Web/Deploy):** Preserve all existing Python CMS functionality, `tests/test_storykids.py`, `web/`, and `.github/workflows/deploy.yml`.

### Acceptance Examples

- **AE1:** Pushing tag `v2026.12.11-143025` triggers `.github/workflows/android-release.yml`, builds `dist/` via `python -m cms build`, syncs `dist/data` and `dist/assets` into `android/app/src/main/assets/`, passes `gradle testDebugUnitTest`, builds a signed APK with `versionName = 2026.12.11-143025`, and publishes GitHub Release `v2026.12.11-143025` containing `storykids-v2026.12.11-143025.apk` and `storykids-v2026.12.11-143025.apk.sha256`.
- **AE2:** Triggering `workflow_dispatch` manually computes `v$(date -u +%Y.%m.%d-%H%M%S)` as the release tag, builds and signs the APK with that exact timestamp version, and publishes the GitHub Release under that tag.
- **AE3:** Opening a pull request modifying `android/` or `.github/workflows/android-release.yml` runs Python tests, Android unit tests, and signed APK compilation without creating a GitHub Release.
- **AE4:** Running `scripts/sync-android-assets.py` after `python -m cms build` populates `android/app/src/main/assets/data/` and `android/app/src/main/assets/assets/` cleanly, and `git status` remains clean because generated assets are gitignored.

## Planning Contract

### Key Technical Decisions (KTDs)

- **KTD-1 (`user-directed`):** Build a **true native Android app** in Kotlin + Jetpack Compose + Media3 rather than a WebView shell or Capacitor wrapper. Rejected: WebView shell, Capacitor. Reason: User selected native Android for native UX, gestures, audio focus, and zero Node.js dependency.
- **KTD-2 (`user-directed`):** Trigger APK releases via **Git tags (`v*`)** (plus optional manual `workflow_dispatch`) rather than releasing on every push to `main`. Rejected: release on every `main` push. Reason: User chose explicit tag-triggered releases.
- **KTD-3 (`user-approved`):** Use **`vYYYY.MM.DD-HHMMSS` (UTC)** for release tags and `YYYY.MM.DD-HHMMSS` for Android `versionName`, with `versionCode = (unix_epoch_seconds - 1700000000)` to guarantee strictly increasing positive 32-bit integers per second for 60+ years (`< 2,100,000,000`). Rejected: no `v` prefix / compact `YYYYMMDD`.
- **KTD-4:** Use Gradle `8.11.1` (installed via `gradle/actions/setup-gradle@v4` in CI and declared in `android/gradle/wrapper/gradle-wrapper.properties`), AGP `8.7.3`, Kotlin `2.0.21` (with Kotlin Compose Compiler plugin), `compileSdk/targetSdk = 35`, `minSdk = 24`, Compose BOM `2024.12.01`, Media3 `1.5.1`, Coil `2.7.0`, `kotlinx-serialization-json 1.7.3`. No binary `gradle-wrapper.jar` checked into Git.
- **KTD-5:** Keep generated `android/app/src/main/assets/data/` and `android/app/src/main/assets/assets/` gitignored and populated via `scripts/sync-android-assets.py` from `dist/`, matching `dist/`'s existing `.gitignore` convention.
- **KTD-6:** Use two `ExoPlayer` instances inside `StoryAudioController` (narration player + clipped word player) with `asset:///` URIs and `MediaItem.ClippingConfiguration`, mirroring `web/js/player.js` (`padBefore = 28ms`, `padAfter = 65ms`, `minDuration = 140ms`, sync tolerance `-35ms` / `+60ms`) and falling back to Android `TextToSpeech` when audio is missing.
- **KTD-7:** Use SHA-256-compatible `git init --object-format=sha256` + `git fetch --depth 1 origin "${{ github.ref }}"` checkout in `.github/workflows/android-release.yml` so branches, tags, PRs, and manual dispatches all check out reliably on this SHA-256 Git repository.

### Assumptions & Scope Boundaries

- Local workstation does not have Java/Android SDK installed; Android compilation and JVM unit tests (`gradle testDebugUnitTest assembleRelease`) will be verified via GitHub Actions CI on the PR (and Python tests + asset sync script + YAML/shell syntax are verified locally).
- Persistent Play Store / sideload upgrade keystore secrets (`ANDROID_KEYSTORE_*`) are optional; CI fallback signing guarantees an installable release APK out of the box, documented in `README.md`.

## Implementation Units

### U1. Asset Sync & Release Tagging Scripts + `.gitignore`
- **Files:** `scripts/sync-android-assets.py`, `scripts/tag-release.sh`, `.gitignore`
- **Scope:**
  - `scripts/sync-android-assets.py`: Copies `dist/data/` and `dist/assets/` into `android/app/src/main/assets/`, verifies `catalog.json` and story JSONs exist, supports `--dist` and `--android-assets` flags.
  - `scripts/tag-release.sh`: Computes UTC tag `vYYYY.MM.DD-HHMMSS`, verifies clean working tree (unless `--allow-dirty`), creates annotated tag, and pushes to `origin` (with `--dry-run` support).
  - `.gitignore`: Ignore `android/app/src/main/assets/data/`, `android/app/src/main/assets/assets/`, `android/.gradle/`, `android/build/`, `android/app/build/`, `android/local.properties`, `android/*.jks`, `android/*.p12`, `android/*.keystore`.
- **Verification:** Run `.venv/bin/python scripts/sync-android-assets.py`, `bash -n scripts/tag-release.sh`, and unit test `sync-android-assets.py` in `tests/test_storykids.py`.

### U2. Android Gradle Project & Resources Skeleton
- **Files:**
  - `android/settings.gradle.kts`
  - `android/build.gradle.kts`
  - `android/gradle.properties`
  - `android/gradle/wrapper/gradle-wrapper.properties`
  - `android/app/build.gradle.kts`
  - `android/app/proguard-rules.pro`
  - `android/app/src/main/AndroidManifest.xml`
  - `android/app/src/main/res/values/strings.xml`
  - `android/app/src/main/res/values/themes.xml`
  - `android/app/src/main/res/drawable/ic_launcher_background.xml`
  - `android/app/src/main/res/drawable/ic_launcher_foreground.xml`
  - `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml`
  - `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml`
- **Scope:** Configure Kotlin 2.0.21 + Compose + Serialization + Media3 + Coil, release signing via Gradle properties (`storykidsKeystoreFile`, `storykidsKeystorePassword`, `storykidsKeyAlias`, `storykidsKeyPassword`), dynamic `versionName` / `versionCode` Gradle properties (`storykidsVersionName`, `storykidsVersionCode`), and warm sunlit StoryKids adaptive launcher icon + `#FFF9F0` theme.

### U3. Native Data Layer, Localization & Audio Engine
- **Files:**
  - `android/app/src/main/java/com/storykids/app/data/StoryModels.kt`
  - `android/app/src/main/java/com/storykids/app/data/StoryRepository.kt`
  - `android/app/src/main/java/com/storykids/app/data/UiStrings.kt`
  - `android/app/src/main/java/com/storykids/app/data/LanguagePreferences.kt`
  - `android/app/src/main/java/com/storykids/app/audio/WordSyncEngine.kt`
  - `android/app/src/main/java/com/storykids/app/audio/StoryAudioController.kt`
- **Scope:** Exact 1:1 deserialization of `cms/builder.py` JSON outputs (`ignoreUnknownKeys = true`), `en`/`hi`/`es` UI strings, `SharedPreferences` language persistence, pure-Kotlin word sync & clip calculation engine, and Media3 ExoPlayer dual-player + `TextToSpeech` fallback controller.

### U4. Jetpack Compose UI, ViewModel & MainActivity
- **Files:**
  - `android/app/src/main/java/com/storykids/app/ui/theme/Theme.kt`
  - `android/app/src/main/java/com/storykids/app/ui/StoryKidsViewModel.kt`
  - `android/app/src/main/java/com/storykids/app/ui/components/LanguagePills.kt`
  - `android/app/src/main/java/com/storykids/app/ui/screens/LibraryScreen.kt`
  - `android/app/src/main/java/com/storykids/app/ui/screens/ReaderScreen.kt`
  - `android/app/src/main/java/com/storykids/app/ui/screens/FinishScreen.kt`
  - `android/app/src/main/java/com/storykids/app/MainActivity.kt`
- **Scope:** Full StoryKids reading experience with warm storybook styling, `HorizontalPager` swipeable scenes synced with ViewModel state, 4:3 WebP artwork + storyboard prompt card fallback, interactive `FlowRow` karaoke & tap-a-word captions, speed/auto/replay/play-pause controls, celebration screen with moral & Word Explorer, Android hardware back button handling, and lifecycle audio pause.

### U5. Android JVM Unit Tests & Python Asset Sync Tests
- **Files:**
  - `android/app/src/test/java/com/storykids/app/StoryModelsParsingTest.kt`
  - `android/app/src/test/java/com/storykids/app/WordSyncEngineTest.kt`
  - `android/app/src/test/java/com/storykids/app/UiStringsTest.kt`
  - `tests/test_storykids.py` (add test verifying `scripts/sync-android-assets.py`)
- **Scope:** Verify JSON parsing (including real `dist/` shape, Devanagari/Spanish UTF-8, null image/audio fallbacks), word sync tolerances, word clip padding/clamping, localization fallbacks, and Python asset sync behavior.

### U6. GitHub Actions Workflow & Documentation
- **Files:**
  - `.github/workflows/android-release.yml`
  - `README.md` (add Android Build & Release section documenting tag workflow, manual dispatch, and optional signing secrets)
- **Scope:** SHA-256 checkout, CMS build, Python tests, asset sync, Java 17 + Gradle 8.11.1 setup, Android unit tests, signed release APK build with UTC `vYYYY.MM.DD-HHMMSS` release number and monotonic `versionCode`, artifact upload, and GitHub Release publication on `v*` tags and `workflow_dispatch`.

## Verification Contract

- **Local verification:**
  - `.venv/bin/python -m cms build`
  - `.venv/bin/python scripts/sync-android-assets.py`
  - `.venv/bin/python -m unittest discover -s tests -v`
  - `bash -n scripts/tag-release.sh`
  - Validate `.github/workflows/android-release.yml` syntax via Python YAML/structure check.
- **CI verification (GitHub Actions on PR / tag):**
  - `python -m unittest discover -s tests -v`
  - `gradle -p android testDebugUnitTest`
  - `gradle -p android assembleRelease` with dynamic `versionName` and `versionCode` + valid APK signature verification (`apksigner verify`).

## Definition of Done

- All units U1–U6 implemented cleanly on a feature branch.
- Local verification checks pass with zero regressions and `git status` excludes generated `dist/` and `android/app/src/main/assets/{data,assets}/`.
- Code simplified and reviewed; eligible review findings resolved and committed.
- Branch pushed and PR opened (or remote push completed with clear status if `gh` auth requires user re-login), with CI verification results reported.
