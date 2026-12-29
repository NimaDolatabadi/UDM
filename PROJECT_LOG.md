# Project Log

This file records project changes in reverse chronological order. Every entry
corresponds to the canonical version in `VERSION` at the time of the change.

## 2026-12-29 - 0.13.0 - Minor

- The tray menu is the same on macOS, Linux and Windows and is drawn by the
  system; on macOS it is now a native menu. It shows the total speed, a progress
  ring for up to three transfers, Pause All or Resume All, Add URL, the downloads
  folder, and the last five finished files. Every item has an icon.
- Add URL suggests a copied link and accepts magnet links.
- Resume no longer lets a waiting download take the slot of a running one, and
  Pause All keeps queued downloads from starting in place of paused ones.
- CI skips changes that touch only documentation and the version files.
- Rewrote the README around what UDM does, with the logo, screenshots in
  `docs/images/`, and corrected install and browser extension steps.
- Table grid lines use the theme border color; they were black in Light.
- Finished downloads now notify through each system's own service, on by default
  for new installs, and no longer depend on the tray icon. Clicking one shows the
  file in its folder. macOS asks for permission once. Torrents follow the same
  option. New macOS dependency: `pyobjc-framework-UserNotifications`.
- New logo: a solid, single-color umbrella whose shaft is a download arrow, for
  the app, the installers, and the browser extension. `assets/logo.svg` is the
  source and `packaging/render_icons.py` renders the raster copies.
- The macOS app icon is now a layered `UDM.icon` that follows the default,
  dark, clear, and tinted icon styles. The bundled app no longer sets its Dock
  icon at run time, which overrode them. Building the DMG now needs Xcode 26.
- The window title is now "UDM - Umbrella Download Manager" in every language,
  and on macOS the logo is shown beside the window buttons.
- The tray icon follows the system: a template image in the macOS menu bar and
  symbolic icons on Linux. It shows idle, downloading, uploading, and paused,
  with optional animation.
- Added "Show the UDM icon" and "Animate the icon" to Options > General. The
  tray icon was previously tied to closing to the tray; that choice is carried
  over. The window is never hidden without a tray icon to restore it.
- Opening at login uses a real login item on macOS (`SMAppService`), replacing
  the LaunchAgent, and works on Linux for the first time through an XDG
  autostart entry. Neither re-adds an entry the user removed in the system
  settings. New macOS dependency: `pyobjc-framework-ServiceManagement`.

## 2026-11-01 - 0.12.2 - Patch

- Fixed an intermittent macOS CI crash ("TypeError: () missing 1 required
  positional argument: 'value'", then Abort trap) that failed `main` at 0.10.0
  and 0.12.1 in whichever test happened to be running. UI tests left real
  worker threads running: `ProgressTests` admitted a real `DownloadWorker`,
  and the one-second queue timer could start real workers after a
  `start_worker` patch ended, which also made a real network request. When
  such a thread finished, its signals reached a closed test window and PyQt
  aborted the run. `MainWindowTestCase` (`tests/qt_support.py`) now stops the
  queue timer in `setUp` and cancels and joins every real worker in
  `tearDown`. Test-only change; the app is unchanged.

## 2026-11-01 - 0.12.1 - Patch

- Fixed the Ubuntu CI failures from 0.12.0. Five older tests assumed macOS
  paths and commands; they passed before only because the installer wrote
  macOS paths on every platform. The installer tests and the install-dialog
  wording test now pin the platform they describe, and the Safari Browser page
  test is skipped through `paths.platform_key()`. The full suite also passes
  with the platform forced to Linux.

## 2026-11-01 - 0.12.0 - Minor

Ships the browser extension more like a product (issue #16, technical items
#10 to #15). Store publishing and signing still need the owner's accounts.

- Standalone extension release files (#10): `python -m
  udm.bridge.extension_package` writes `udm-capture-chromium-<version>.zip`
  and `udm-capture-firefox-<version>.xpi` with the same builder the app uses,
  as reproducible archives. `release.yml` attaches them to each release, and
  the new `extension.yml` uploads them on pull requests that change the
  extension.
- Automatic host registration (#11): `udm/bridge/host_registration.py`
  writes or repairs the native-messaging wrapper and manifests at every
  launch for each detected browser, leaves matching files alone, and only
  repairs existing manifests for browsers it no longer detects. Manifests
  allow the development IDs plus store IDs once they exist.
- "Get the extension" Browser page (#12): Options > Browser now shows the last
  extension contact (`udm/bridge/connection_status.py`, recorded by the
  native host and, for Safari, the app) with Check Again, and a Get UDM
  Capture... button that opens the store listing or, for now, the releases
  page. The build-and-load flow moved to Developers > Install from Source...
  Safari keeps its install, labeled Install for Safari...
- Protocol versioning (#13): `PROTOCOL_VERSION` and `MIN_PROTOCOL_VERSION`
  (both 1) in `udm/bridge/protocol.py` and `extension/src/common.js`. The
  extension sends its protocol, version, and engine with every message; ping
  replies, including the native host's and the Safari handler's when UDM is
  closed, carry UDM's. The popup shows "Update needed" with "Update UDM" or
  "Update the extension", and UDM refuses captures from too-old extensions
  with a message naming the side to update. The extension pings at browser
  start.
- Windows and Linux browser integration (#14): browsers list host locations
  per platform (`udm/bridge/browsers.py`); detection and open commands are
  platform aware (`udm/bridge/browser_detect.py`). Linux writes the XDG and
  `~/.mozilla` folders; Windows writes per-engine manifests, a `.bat`
  wrapper, and `HKCU` registry keys (`udm/bridge/windows_hosts.py`). The
  Windows bridge uses a named pipe, which the native host opens as a file
  with a timeout, and the host starts UDM detached from the browser's job.
  These paths are unit tested but not yet verified on real Windows or Linux
  machines. The install dialog names the platform's file manager.
- Pull-request macOS builds (#15): `MACDM.py --self-check` (`udm/self_check.py`)
  imports every module and checks bundled resources without opening a window.
  The new `macos-build.yml` builds the DMG on pull requests that touch
  packaging, requirements, the extension, or the bridge, runs the bundled
  self-check, and uploads the DMG.
- Added a `QLabel[tone="success"]` style for confirmed states. Tests for the
  Browser page moved to `tests/test_ui_browser_page.py`.

## 2026-10-30 - 0.11.0 - Minor

- Added a Downloads page to Options. Save to, Video quality, Simultaneous
  downloads, Connections per file, the save prompt, captured-download
  autostart, the clipboard monitor, and the completion notification moved
  there from General, Network, and Browser (`udm/ui/options_downloads_page.py`).
  Config keys are unchanged. "Start captured downloads immediately" is now
  disabled while "Ask where to save each new download" is on, because the
  prompt decides instead. The notification checkbox is relabeled to say it
  shows a notification, which is what it does.
- Installing the browser extension now asks first. A confirmation dialog
  (`udm/ui/extension_install_dialog.py`) lists what UDM writes and opens and
  where, and warns when the browser is not in Applications. Nothing changes
  until the user clicks Install.
- Rebuilt the Network page (`udm/ui/options_network_page.py`) with a proxy
  type selector (No proxy, HTTP, SOCKS5) and Server, Port, Username, and
  Password fields. Added SOCKS5 proxies. `udm/proxy.py` converts the fields to
  and from the stored `proxy` URL, so existing values keep working and the
  workers are unchanged. SOCKS5 uses `socks5h://` so host names resolve on the
  proxy. `requirements.txt` now installs `requests[socks]` (PySocks).
  Review fixes: an `https://` or `socks5://` scheme is kept, the stored value is
  saved unchanged until a proxy field is edited (so SOCKS4 or malformed values
  are not erased), a username is always followed by `:` so an empty password
  still authenticates, credentials keep spaces, and Server accepts
  `host:port` or a pasted URL.
- Fixed control styling: combo boxes show a chevron arrow, spin boxes have
  themed stepper buttons and an inset value, and fields keep their natural
  width instead of stretching. Settings forms use left-aligned labels in a
  shared column and section titles. Added typography tokens (`font_body`,
  `font_title`, `font_heading`, `weight_title`, `weight_heading`) used by the
  body, heading, and section rules. Added the `SegmentedControl` widget, the
  `space_xl` token (already documented), the `chevron-up` and `chevron-down`
  glyphs, and `themed_stylesheet()`, which now applies every theme.
- The Scheduler now points to Options > Downloads for the default queue's
  limit. Updated the README, architecture, browser integration, packaging,
  and design-system docs. Added tests for proxy URLs, the new pages, and the
  install confirmation. `docs/browser-integration.md` now lists the
  developer-style install and the macOS-only host registration as limits,
  and links the follow-up plan in GitHub issues #10 to #16.

## 2026-10-27 - 0.10.0 - Minor

- Added Safari to Options > Browser. Safari has no native-messaging hosts,
  so installing writes `UDM Capture.app` to the data directory: an app
  extension holding the web extension (new `manifest.safari.json`) and a
  Swift handler (`extension/safari/`) that relays messages to the bridge
  socket and opens UDM when it is closed. A containing app opens Safari's
  extension settings. `udm/bridge/safari.py` writes the Info.plists and
  sandbox entitlements, signs ad hoc, and registers the extension with
  `pluginkit`. A `temporary-exception.sbpl` entitlement allows only the
  bridge socket, because the App Sandbox blocks Unix sockets outside the
  container. Safari loads the extension only with Developer > Allow unsigned
  extensions, which it turns off when it quits.
- Safari lacks the downloads API, so the new `links.js` content script (Safari
  manifest only) sends clicked file links to UDM and replays the click when UDM
  refuses or is unreachable. The background script now checks for the
  `webRequest` and `notifications` APIs before using them. Manifest overlays can
  drop base permissions with `exclude_permissions`.
- `BridgeServer` takes `background` handlers that run on a worker thread. The
  app now answers `formats` this way for Safari, whose handler cannot run
  yt-dlp.
- `build_dmg.sh` compiles the Swift binaries, and the spec bundles them as
  `safari-bin`. Source runs compile them with `xcrun swiftc`.

## 2026-10-27 - 0.9.0 - Minor

- Added a New Download prompt (issue #8). Browser captures of links and
  videos, clipboard links, dropped links, and Add URL now open a dialog with
  the address, an editable file name (fixed to the page title for videos),
  the save folder with Browse, and Start Now, Download Later, and Cancel.
  Grabber and Bulk transfers still add rows directly. A folder chosen in the
  prompt keeps server-reported names in that folder. An edited name is kept
  exactly. Options > Browser > Ask where to save each new download (new
  `confirm_new_downloads` setting, on by default) turns the prompt off.
- The bridge replies `{"ok": true, "pending": true}` before the user answers,
  because the native host waits only 2 seconds. The extension popup, on-video
  button, and context-menu notification say "Sent to UDM - choose where to
  save" for that reply.
- Added progress bars to the download list. `ProgressDelegate` paints the
  percentage stored in the new `PROGRESS_ROLE` inside the Size cell, using
  theme tokens. Completed rows are green and paused rows amber. Updates
  without a total, such as stream post-processing, keep the last percentage.
- Split `udm/ui/window_downloads.py` and `udm/ui/window_shell.py`, which
  were near the 300-line limit. The new `window_add_downloads.py` holds
  adding and the prompt flow, and `window_clipboard.py` holds the clipboard
  monitor.

## 2026-10-26 - 0.8.3 - Patch

- Fixed showing the window from the tray. The toggle only checked
  `isVisible()`, which is also true for a window behind other applications or
  minimized to the Dock. A window behind other apps was hidden instead of
  raised, so it flashed and disappeared. A minimized window was hidden, and
  showing it again on macOS restored it as an empty black frame. The new
  `udm/ui/window_presence.py` treats the window as in front only when it is
  visible, not minimized, and active. It also clears the minimized flag before
  showing the window. The tray menu item now reads "Show UDM" or "Hide UDM",
  based on the window state when the menu opens.
- Synced `udm.__version__` with `VERSION`. The 0.8.2 change bumped only
  `VERSION`, so 0.8.2 builds reported 0.8.1 to the browser extension.

## 2026-10-26 - 0.8.2 - Patch

- Fixed a crash on macOS 27 when the menu bar (tray) icon was clicked
  (issue #6). Qt's Cocoa plugin reads `clickCount` from the current event
  when a natively attached status item menu starts tracking; on macOS 27 that
  event is not a mouse event, so AppKit raised an assertion and UDM aborted.
  The new `udm/ui/tray_menu.py` leaves the menu detached on macOS and pops it
  up at the cursor on a tray click. Linux and Windows still attach the menu
  natively.

## 2026-10-25 - 0.8.1 - Patch

- Fixed torrents losing their paused state when UDM quit soon after a pause.
  `TorrentEngine.save_state` stopped waiting after the first resume-data
  alert, so an older, unpaused save could be the last one written. The engine
  now counts outstanding saves per torrent and waits for all of them; saves
  for removed torrents are dropped, so quitting no longer stalls for the
  5-second timeout. Found by the new macOS CI run.
- `packaging/macos/build_dmg.sh` retries `hdiutil create`, which fails
  intermittently with "Resource busy" on CI runners. This failure stopped the
  0.8.0 release build, so 0.8.0 was never published.

## 2026-10-25 - 0.8.0 - Minor

- Added release packages for every platform, published as GitHub releases by
  `.github/workflows/release.yml` when a `v<version>` tag is pushed: macOS
  DMGs for Apple silicon and Intel, a Windows installer (Inno Setup) and
  portable zip, Linux `.deb`, `.rpm`, and Arch Linux packages built with fpm,
  a Linux tarball, and `SHA256SUMS.txt`. Release notes come from this log.
- Added `.github/workflows/ci.yml`, which runs the unit tests on Ubuntu and
  macOS for pushes to `main` and pull requests.
- Moved the PyInstaller spec to `packaging/udm.spec` and made it
  cross-platform; the icon is passed as `UDM_ICON`. Added
  `packaging/windows/` and `packaging/linux/` build scripts. macOS DMGs are
  now named `UDM-<version>-macos-<arch>.dmg`.
- The bridge client reports a connection error instead of crashing where
  Python has no Unix sockets (Windows), and the fallback socket name no longer
  needs `os.getuid`. Browser-extension installation remains macOS-only.
- Documented the release process and per-platform packages in
  `docs/packaging.md` and the README.

## 2026-10-25 - 0.7.1 - Patch

- Fixed browser download capture (issue #5): clicking a download link in
  Firefox showed the browser's save dialog instead of sending the file to UDM,
  because capture relied on `downloads.onCreated`, which fires after the
  prompt. Firefox now intercepts download responses with a blocking
  `webRequest.onHeadersReceived` listener (new `webRequestBlocking`
  permission) and cancels them once UDM accepts; Chromium captures in
  `downloads.onDeterminingFilename`, before the Save As dialog.
  `downloads.onCreated` remains the Firefox fallback, and refused links fall
  back to the browser without being offered twice.
- Moved download capture into `extension/src/downloads.js`. Engine manifest
  overlays now extend the shared `permissions` list instead of replacing it.
- Reinstall the extension from Options > Browser and reload it to apply.

## 2026-10-25 - 0.7.0 - Minor

- Added native BitTorrent downloads through libtorrent, replacing the Torrents
  tab placeholder that reported missing libtorrent support. Magnet links and
  `.torrent` files can be added from the tab, by drag and drop, from the
  clipboard monitor, and (in the app bundle) by opening magnet links or
  torrent files from other apps.
- Added the Qt-free `udm.torrent` package: `TorrentEngine` (session, add,
  pause, resume, remove, snapshots, resume files in the data directory) and
  `TorrentSnapshot` status labels. Finished torrents are paused instead of
  seeding.
- Added `udm.ui.window_torrents.TorrentController` for the Torrents table,
  completion notices, and saving state on exit, and `udm.ui.open_events` for
  macOS open events. Toolbar pause, resume, stop all, delete, and delete
  completed now act on torrents.
- Torrent content is saved to the `.torrent` category folder
  (`~/Downloads/Torrents/` by default); deleting a torrent keeps its files.
- Added `libtorrent` to the requirements and the app bundle, registered the
  `magnet` URL scheme and `.torrent` document type, and raised the bundle's
  minimum macOS version to 15 to match the libtorrent wheel.
- Documented torrents in `docs/torrents.md` and updated the architecture,
  packaging, and README documentation; added engine tests that run offline and
  offscreen controller tests.

## 2026-10-25 - 0.6.0 - Minor

- Added the UDM Capture browser extension (`extension/`) for Chromium browsers
  and Firefox from one Manifest V3 source: browser-download capture with
  cookies, referrer, and user agent; HLS, DASH, and media-file detection per
  tab; context menus; a popup; and an IDM-style on-video Download button with a
  media panel rendered in a closed Shadow DOM.
- Added the `udm.bridge` package: native-messaging framing, a Qt-free native
  host that relays requests over a local socket and launches UDM when closed,
  a Qt socket server that also enforces a single running instance, browser
  definitions, per-engine extension assembly with a fixed Chromium extension
  ID, and a per-browser installer.
- Added Options > Browser with a browser selector, Install Extension action,
  and stream quality setting (`stream_quality`, default Best).
- Added `StreamWorker`, which downloads pages and stream manifests through
  yt-dlp with captured headers, merges with the imageio-ffmpeg binary, supports
  pause and cancel, and removes partial and fragment files on cancel.
  `DownloadWorker` now accepts captured request headers.
- Added `udm.paths`: settings and logs moved to the per-user data directory
  (`~/Library/Application Support/UDM`), fixing writes to `/` from login items
  and app bundles; a legacy working-directory config is copied once. Login
  items register the bundle executable without a script argument when frozen.
- Changed the default download location from `~/Downloads/UDM/<category>` to
  `~/Downloads/<category>`, reusing existing category folders, and added a
  Download folder setting (`download_dir`, empty for Downloads) with a Browse
  button in Options > General.
- Fixed files from links without a file extension (for example
  `download?id=1` or redirects) being saved to `Others`: `DownloadWorker` now
  adopts the server-reported filename and re-routes to its category, such as
  `Programs/Mac` for a `.dmg`, updating the queue row. Added `udm.filenames`
  and a shared `udm.workers.formatting` module.
- Added quality selection: the on-video panel and popup list the qualities
  yt-dlp finds (heights, Audio only, approximate sizes), answered by the native
  host through the new Qt-free `udm.workers.format_probe`; requests carry the
  chosen `quality`, which overrides the default.
- Captured downloads now join the list paused instead of starting, with an
  opt-in Start captured downloads immediately setting (`capture_autostart`).
- Fixed YouTube downloads failing with "Requested format is not available" by
  bundling the Deno runtime and `yt-dlp-ejs` for yt-dlp's JavaScript
  challenges; stream downloads prefer H.264 and AAC so files play in QuickTime.
- HTTPS now uses the macOS trust store through `truststore` (`udm.tls`), and
  browser cookies reach yt-dlp as scoped cookie records (`cookieJar`, loaded by
  `udm.workers.ytdlp_cookies`) instead of a header, removing its warnings.
- Made `udm.workers` exports lazy so the native host imports no Qt.
- Added macOS packaging (`packaging/macos/`) that builds `UDM.app` and
  `dist/UDM-<version>.dmg`, bundling the extension, yt-dlp, and FFmpeg.
- Split queue actions out of `window_downloads.py` and shared test fixtures out
  of `tests/test_ui.py` to keep files under 300 lines; synchronized
  `udm.__version__` with `VERSION` and added a regression test for drift.
- Documented the integration and packaging in `docs/browser-integration.md` and
  `docs/packaging.md`, and refreshed the architecture, design-system, and
  README documentation, including correcting stale module references. The
  README now covers per-browser extension loading, extension usage (quality
  selection, paused captures, category routing), the real clone URL, and the
  added dependencies.
- Added tests for capture validation, paths, bridge framing and transport, the
  native host, the socket server, installer output, extension assembly, the
  stream worker, the Browser page, and capture handling (see the test suite for current coverage).

## 2026-10-25 - 0.5.1 - Patch

- Stopped tracking the per-user `udm_config.json`; the application creates it
  with defaults on first run, and it is now listed in `.gitignore`.
- Added shared `.vscode/settings.json` selecting the conda environment manager.
- Updated the README project structure to describe the untracked settings file.

## 2026-07-24 - 0.5.0 - Minor

- Implemented the design system in code as a new `udm/ui/theme/` package: design
  tokens and two concrete themes (Refined Dark and Light), a single token-driven
  stylesheet builder covering all components including explicitly styled slim
  scrollbars and unified button styling, and a hand-authored line-icon set
  rendered and re-tinted per theme.
- Replaced the mismatched native Qt toolbar icons with the themed line icons and
  added matching tab icons; removed the former single `udm/ui/styles.py`.
- Added a user-selectable Theme setting in Options > General with a System option
  (the default) that follows the operating system's light or dark preference and
  restyles live when the OS toggles, alongside explicit Refined Dark and Light
  choices. The selection persists via a new `theme` config key that auto-migrates
  existing configuration files, and switching restyles the window and open dialogs
  and re-tints icons without a restart.
- Redesigned checkboxes app-wide to show a themed checkmark (rendered to a cached
  image), and replaced the painted yellow and green queue-tree icons with themed
  line glyphs, removing the former `udm/ui/icons.py`.
- Rebuilt the Scheduler dialog as a table with Schedule, Enabled, and Actions
  columns: a row per schedule with a summary, a centered enable checkbox under the
  Enabled header, and edit and delete actions, with detailed field editing in a
  separate `ScheduleEditorDialog`, so it no longer scrolls horizontally or feels
  cramped. Modernized the Options dialog with a left sidebar navigation, stacked
  pages, section headings, and generous spacing.
- Gave the main tabs consistent page margins and made the Bulk Recursive form
  fields grow to full width instead of appearing cramped.
- Split the stylesheet into control and chrome fragments to keep each module
  small, and added an optional `UDM_DEV` style hot reload that live-reapplies
  styling when theme files change, documented in `README.md`.
- Documented the implementation and iconography in `docs/design-system.md` and
  added theme registry, stylesheet, glyph, checkmark-asset, hot-reload, options
  round-trip and navigation, and live-switch regression coverage.

## 2026-07-24 - 0.4.2 - Patch

- Added `docs/design-system.md` defining the application design system: a shared
  token structure (color surfaces, borders, text, accent, status, spacing,
  radius, control heights, typography) with dark, light, and native macOS themes,
  per-component specifications including explicit scrollbar styling, and binding
  contribution rules for future interface work.
- Wired `AGENTS.md` to the design system with a User Interface and Design System
  section and a completion-checklist item requiring interface changes to conform
  to the design system and reference tokens rather than raw values.

## 2026-07-24 - 0.4.1 - Patch

- Guarded the status-cell lookup in scheduled-transfer reconciliation so a
  missing column item cannot raise, matching the defensive access used
  elsewhere in the queue controller.

## 2026-07-24 - 0.4.0 - Minor

- Added a top-level `max_concurrent` setting, defaulting to four, and exposed it
  as Max Concurrent Downloads in Options → Network.
- Decoupled default-queue concurrency from the locked default schedule while
  preserving each explicit schedule's independent `max_dl` limit.
- Restored the Downloading status when an explicitly scheduled active transfer
  resumes after its schedule window reopens.
- Added idempotent launch-time startup reconciliation for macOS plists and
  Windows registry values, including missing, stale-command, matching, and
  disabled states.
- Added configuration migration, options, queue-policy, launch integration, and
  platform startup regression coverage.

## 2026-07-24 - 0.3.0 - Minor

- Enforced schedule date, recurrence, time-window, and maximum-concurrency
  policies at runtime for default and explicitly assigned queues.
- Added custom DNS-backed HTTP sessions while preserving HTTP host routing and
  HTTPS hostname verification.
- Validated segmented HTTP 206 and Content-Range responses, individual segment
  sizes, streaming sizes, and final assembled size before reporting completion.
- Kept paused status stable, retained cancelling and just-completed QThreads
  until termination, and prevented Resume from restarting terminal rows or
  changing torrent placeholders.
- Populated actual size, time-left, and transfer-rate columns and generated
  collision-free destination filenames.
- Limited startup registration changes to accepted option changes instead of
  rewriting platform state during every launch.
- Added regression coverage for worker integrity, queue admission, schedule
  windows, DNS configuration, lifecycle ownership, table data, and filename
  collisions.

## 2026-07-24 - 0.2.2 - Patch

- Added contract docstrings to all public application classes, functions, and
  methods.
- Added rationale comments for configuration isolation, segmented byte ranges,
  worker assembly, recursive crawling, Qt lifecycle behavior, schedule
  preservation, queue row lookup and deletion, paused download startup, clipboard
  signal handling, and platform startup updates.
- Kept comments focused on intent and constraints rather than narrating syntax.

## 2026-07-24 - 0.2.1 - Patch

- Added mandatory code-comment and docstring rules to `AGENTS.md`.
- Documented standards for module and public API docstrings, rationale-focused
  inline comments, maintenance markers, prohibited practices, and code review.

## 2026-07-24 - 0.2.0 - Minor

- Replaced the 1,413-line monolithic application with a reusable `udm` package
  composed of configuration, platform, worker, localization, dialog, tab, and
  main-window modules.
- Preserved `MACDM.py` as a small compatibility entry point.
- Documented the application's responsibilities, schedule record, target package
  structure, dependency direction, and verification strategy.
- Preserved scheduler start and end dates, start and end times, recurrence,
  concurrency limit, color, active state, and default-record protection.
- Fixed Options saving so settings changes no longer discard schedule records.
- Improved queued download behavior so a download initially added as paused can
  be started with Resume.
- Added deterministic spider extraction, safer worker cancellation, partial-file
  cleanup, and error propagation for segmented downloads.
- Added automated coverage for configuration, dialogs, main-window composition,
  translations, downloads, spiders, and application event-loop shutdown.
- Fixed an offscreen startup crash by using Qt's portable Fusion style during
  headless runs while retaining the native style for regular macOS launches.

## 2026-07-24 - 0.1.0 - Minor

- Established strict repository rules for modularity, file size, documentation,
  version updates, and change logging.
- Adopted Semantic Versioning and documented the major, minor, and patch policy.
- Added the canonical `VERSION` file and initialized the project at `0.1.0`.
- Created the `docs/` directory for related project documentation.
- Added the Python runtime dependencies required by the application.
- Added repository ignore rules for local environments, Python caches, logs, and
  operating-system metadata.
