# TP-Link Deco for Home Assistant

[![GitHub Release](https://img.shields.io/github/v/release/rjullien/ha-tplink-deco?style=for-the-badge)](https://github.com/rjullien/ha-tplink-deco/releases)
[![GitHub Activity](https://img.shields.io/github/commit-activity/y/rjullien/ha-tplink-deco?style=for-the-badge)](https://github.com/rjullien/ha-tplink-deco/commits/main)
[![Wiki](https://img.shields.io/badge/docs-wiki-blue?style=for-the-badge)](https://github.com/dkwolf1/ha-deco/wiki)
[![Home Assistant 2025.12+](https://img.shields.io/badge/Home%20Assistant-2025.12%2B-blue)](https://www.home-assistant.io/)
[![License](https://img.shields.io/github/license/rjullien/ha-tplink-deco?style=for-the-badge)](LICENSE)

Monitor and control your TP-Link Deco mesh locally with Home Assistant.
Fork maintained by [@rjullien](https://github.com/rjullien), based on
[dkwolf1/ha-deco](https://github.com/dkwolf1/ha-deco).

[Installation](#installation) · [Configuration](#configuration-important-please-read) · [Wiki](https://github.com/dkwolf1/ha-deco/wiki) · [Roadmap](https://github.com/users/dkwolf1/projects/2)

## What you can do

- **Monitor the mesh:** see online status, client trackers, Ethernet and
  Wi-Fi links, throughput, and diagnostics.
- **Manage nodes and clients:** reboot Decos, choose a fallback for an
  unknown wired uplink, or enable optional client blocking and renaming.
- **Manage Wi-Fi on supported firmware:** scan and optimize channels or
  control Guest and IoT Wi-Fi. Read-only Wi-Fi status also works independently.
- **Troubleshoot:** run a mesh health check, download a system log, or
  [forward logs to a syslog server](https://github.com/dkwolf1/ha-deco/wiki/Syslog).

This integration provides local polling control and diagnostics for TP-Link Deco systems within Home Assistant.

For installation, configuration, troubleshooting, diagnostics, and firmware notes, see the [TP-Link Deco Wiki](https://github.com/dkwolf1/ha-deco/wiki).

See the [syslog setup and troubleshooting guide](https://github.com/dkwolf1/ha-deco/wiki/Syslog) for the optional forwarding feature introduced in v3.15.0. Existing installations do not need to enable forwarding or recreate the integration after upgrading.

---

## ✨ Features

### Diagnostics

- CPU usage (raw + smoothed)
- Memory usage (raw + smoothed)
- Backhaul and network diagnostics
- Monthly mobile data usage on supported 4G/5G Deco firmware
- Coordinator health (last successful update, response time, timeouts, query mode,
  and last error)

### Session recovery

- Keeps the current Deco session during temporary connection drops to avoid
  unnecessary logins and session exhaustion.
- Automatically establishes a new session when the Deco rejects a stale session
  with HTTP 401/403.
- Recovers encrypted legacy sessions when a rebooted Deco returns an empty or
  invalid encrypted response.

### CPU / Memory sensors

Two types of sensors are available:

- **Raw** → direct values from the Deco (real-time, can fluctuate)
- **Smoothed** → averaged values over time (stable, ideal for dashboards)

**Use raw for:**

- debugging
- real-time monitoring

**Use smoothed for:**

- dashboards
- automations
- trend analysis

> **Note:** CPU and memory come from the Deco `performance` endpoint, which some
> firmwares do not expose or fail to answer under load. This is treated as
> diagnostic-only data: if the call fails, presence detection and the rest of the
> mesh keep refreshing normally, and the last known CPU/memory values are kept
> instead of being reset to zero.

---

### Polling Control

#### Runtime control

- Pause / resume polling:

  - `tplink_deco.pause_polling`
  - `tplink_deco.resume_polling`

- Switch entity:
  - `switch.deco_polling`

Each config entry has its own polling switch. Since v3.15.0, the switch's
unique ID is scoped to that entry; the existing entity ID is preserved during
migration. Entity IDs can differ between installations. With multiple entries,
use each entry's switch rather than relying on the pause/resume actions to
select a particular mesh.

---

#### Polling interval control

Adjustable polling interval:

- 10 sec
- 30 sec (default)
- 60 sec
- 120 sec

Configurable:

- during setup
- via Home Assistant UI (select entity)

#### Deco status polling

`device_list` polling can be configured independently from client and
performance polling in the integration options. Enter an interval of at least
10 seconds, or use `0` to run `device_list` only during integration startup.

When automatic Deco status polling is disabled, client tracking and performance
updates continue normally. Deco online state, topology changes, and newly added
Deco nodes are refreshed only after reloading the integration or pressing the
`Refresh Deco status` button.

Some Deco firmware, including reported X20 firmware, may briefly interrupt
wireless-backhaul traffic while processing `device_list`. A longer interval or
startup-only mode can mitigate this firmware behavior.

---

#### Benefits

- Reduces API load
- Prevents session conflicts
- Improves stability
- Better control over performance

---

## 📝 Changelog

> **Fork status:** Aligned with upstream [dkwolf1/ha-deco](https://github.com/dkwolf1/ha-deco) **v4.8.0** (commit `f740646ed377c7eaadecf8471332d4cf08d02a35`, 2026-12-15). Fork-specific safeguards for session recovery, request serialization, presence, polling, diagnostics, and security are preserved on top.
>
> **Versioning:** `X.Y.Z.N` — `X.Y.Z` = upstream base, `N` = fork revision (e.g. `3.10.5.0` = upstream 3.10.5, fork rev 0).
>
> **HACS depuis v3.14.x :** `3.10.2.x` est numériquement inférieur à `3.14.1` — HACS ne proposera pas la mise à jour automatiquement. Utiliser **Redownload** / **Reinstall** sur le dépôt `rjullien/ha-tplink-deco`.

### v4.8.0.0

- Sync with dkwolf1/ha-deco v4.8.0: mesh health checks; optional HTTPS without certificate verification; per-mesh reboot and polling pause/resume; login cancellation that no longer hangs; experimental DHCP reservations; satellite CPU and memory sensors; restored mesh checks after restart; and the Home Assistant 2026.12 `via_device_id` deprecation fix.
- Fork safeguards preserved: session/authentication recovery, request serialization and anti-burst controls, presence retention, health and diagnostic sensors, redaction, and wireless/mobile/client controls.
- Merge notes: `api.py` keeps fork request serialization and the same `clear_auth()` call sites (A3–A7) on top of upstream TLS fingerprint pinning, sanitized HTTP errors and login-cancel handling; `coordinator.py` keeps presence retention on failed Deco queries, suspicious-list retry and rate conversion alongside upstream manual uplinks and duplicate-client handling; `device_tracker.py` keeps restored availability with upstream uplink-source and `reserved_ip` attributes; services are now registered once for all entries (upstream design, same per-mesh routing the fork had); fork health/diagnostic sensors coexist with upstream mesh, reservation, operating-mode and satellite sensors.
- Follow-up safeguard fixes: serialize operating-mode and DHCP reservation sequences under `_request_lock` without retrying writes; include ambiguous clients in the empty-node presence guard; and treat a listed reservation client with no `online` field as connected while still rejecting explicit `false`.

---

### v4.1.3.0

- Sync with dkwolf1/ha-deco v4.1.3, including Deco uplink resolution: Deco trackers' `deco_device` and `deco_mac` now identify the actual uplink instead of the master.
- Added the `enable_new_client_trackers` option and experimental client block/rename controls; all new client options are off by default.
- Added upstream backhaul/throughput sensor changes, services, text platform, translations, and brand icons.
- Merge notes: kept fork session/auth/retry behavior and `_request_lock` serialization; preserved presence retention, extended polling, health sensor keys, and D12 syslog header context. Client control writes are never retried.

---

### v3.15.2.2

- Keep the Deco session when `client_list` returns HTTP 5xx: a satellite 502 means the master failed to relay, not that the session expired. Avoids useless re-logins on the master (incident 2026-11-22). Other 5xx, 401/403, -5002 and empty responses still re-login. Fork safeguard A4 updated.

### v3.15.2.1

Fork fixes to the upstream v3.15.2 code:

- Preserve optional syslog and client-name settings during reauthentication.
- Re-test changed credentials after an options validation error is corrected.
- Retain Deco header metadata on syslog continuation lines after long log segments.

### v3.15.2.0

- Align with upstream v3.15.2: nickname fallback to the Deco MAC (#651); orderly coordinator shutdown and logout (#656); downloadable system logs, including compressed logs (#650, #673); optional syslog forwarding, disabled by default (#666); polling-switch unique-ID migration (#655); and config-flow fixes (#658, #669, #670).

#### Merge notes

- Keep fork request serialization for logout and system-log requests with `_request_lock`; retain the fork `_async_post` implementation and retry wrapper.
- Preserve multi-entry-safe fork services and remove them only after the last entry unloads; keep the upstream `download_system_log` service registered once.
- Migrate both the upstream global polling-switch ID and the fork's `<entry_id>_polling` ID to the entry-scoped ID without changing the entity ID.
- Preserve extended fork polling intervals (180/240/300 seconds) and the fork's API exception handling.

---

### v3.14.2.0

- Align with upstream v3.14.2, including wireless status sensors, optional SSID attributes, mobile data support, runtime Deco entities, and background initial client refresh.
- Load: +1 request per wireless update interval to the master (wlan read; 300 s retry deferral on failure); mobile data is polled only on 4G/5G masters.
- Preserve fork safeguards for session retention, request serialization and retries, presence restoration, health sensors, and secret-safe logging and diagnostics.

---

### v3.12.2.0

- Align with upstream v3.12.2, including independent Deco status polling (#616), restored disconnected clients (#619), authenticated session recovery (#620), HTTP 500 client-poll backoff (#624), and zero throughput for disconnected clients (#629).
- Preserve fork safeguards for transient-session retention, presence recovery, serialized requests, extended polling, diagnostics, and credential-safe logging.

---

### v3.11.0.4

- Retry diagnostic sensor creation when values arrive in later Deco updates, without creating duplicate entities.
- Exclude case-insensitive `stok`, `password`, `token`, and `cookie` fields from generic tracker attributes (#31).

---

### v3.11.0.3

- Expose Deco signal strength, Wi-Fi rates, EasyMesh/device metadata, summarized wired ports, and scalar API fields on Deco/client trackers; add diagnostic sensors for signal strength, internet status, and minimum wired-port speed (#29).

---

### v3.11.0.2

- DEBUG logging of the decrypted raw `device_list` / `client_list` / `performance` / reboot responses (identifiers kept, `stok`/`password`/`token`/`cookie` masked; login/auth responses never logged). Enable with `logger: custom_components.tplink_deco: debug`. No extra API call (#29)

---

### v3.11.0.1

- Retry a suspiciously small Deco client list once without clearing or replacing the current session; preserve the previous client state if the retry remains suspicious.
- Treat an empty per-node client list as a failed read when at least three previously online clients belong to that Deco.
- Expose the suspicious client-list counter in coordinator health, diagnostics, and a health sensor.
- After 30 consecutive minutes of suspicious client lists, accept the current list and create a repair issue; keep it open until the client count recovers to 20% of the original baseline. The first poll has no baseline and is accepted.
- Load: at most one extra client-list request per suspicious cycle before the 30-minute cap; normal cycles add zero requests.

---

### v3.11.0.0

- Sync upstream v3.11.0: optional client device linking to network devices (#605), backhaul BSSIDs (#595), client tracker devices named after the client (#600)
- Sync upstream: our own PR amosyuen#598 merged — session kept on `ServerDisconnectedError`/`ClientConnectorError` + stale outer-session recovery after Deco reboot
- Merge notes: kept fork anti-churn comments in `api.py` (same behaviour upstream), combined fork migration guard with upstream config-entry version 7 (`link_client_devices`), dependabot bumps (ruff 0.17.0, black 26.10.1, release-drafter 7.10.0)
- New fork safeguard A7: authenticated `-5002` (session expired mid-use) → `clear_auth` + `EmptyDataException`, one re-login via existing retry — closes the gap dkwolf1 flagged on #598; upstream PR to follow

---

### v3.10.5.1

- Fix: recover a stale legacy outer session (Deco S7) after a Deco reboot — an empty or undecodable encrypted response now clears auth so the existing retry logs in once and recovers, instead of failing every poll (follow-up to upstream amosyuen/ha-tplink-deco#598)
- Add `tests/test_api_transport_errors.py` covering the reboot recovery paths (empty body, undecodable body, HTTP 401)

---

### v3.10.5.0

- Sync upstream v3.10.3: legacy encrypted local-web (outer) session fallback for Deco S7 — used only after the LuCI keys endpoint returns HTTP 401 (#589)
- Sync upstream v3.10.4: retry transient API responses (`ClientPayloadError`, `ServerDisconnectedError`) via `TransientConnectionException` without dropping client state (#590)
- Sync upstream v3.10.5: fix client counts and restore-state compatibility (#597)
- 2 s backoff before retrying a dropped connection (`ClientPayloadError`/`ServerDisconnectedError`), so a struggling Deco is not hit again immediately; session is kept (no re-login).
- Merge upstream CI/deps: ruff 0.16.10, flake8 7.4.1, release-drafter 7.9.0
- Merge notes: fork keeps `kilobits_to_kilobytes` (now hardened with upstream `coerce_float`), keep-session policy on `ClientConnectorError` (no re-login churn), RSA-key clearing + `async_logout` (now also clears the outer session), `EmptyDataException`/`check_data_error_code` on every response (outer-session responses included), and the resilient `performance` endpoint
- Keep fork improvements: request serialization, session anti-churn and logout, extended polling (180/240/300s), security audit, health publish on consecutive failures, config-flow device+client validation

---

### v3.10.2.1

- Sync upstream v3.10.1: migrate deprecated `via_device` → `via_device_id` for HA 2026.9 warnings / 2027.8 removal (#579)
- Sync upstream v3.10.2: recover per-node client mapping after transient failures — a single-node timeout/5xx no longer forces permanent global fallback; periodic probe restores accurate client-to-Deco mapping (#582)
- Keep fork presence caching / `consider_home` for clients whose Deco answered; retain last-known status for clients on Decos that failed this cycle
- Keep fork improvements: request serialization, session anti-churn and logout, extended polling (180/240/300s), security audit, resilient `performance` endpoint, health publish on consecutive failures, config-flow device+client validation

---

### v3.10.0.0

- Sync upstream v3.10.0: redacted config-entry diagnostics and coordinator health sensors (#548, #575)
- Start client polling in the background and persist the global fallback after per-node timeouts or 5xx responses (#556, #560, #563)
- Initialize numerical client-count sensors after the first successful refresh and reliably discover client trackers (#554, #566, #567, #569)
- Merge upstream CI/deps through `1046923`: setup-python 7.0.0, release-drafter 7.7.0, ruff 0.16.5, pre-commit 4.6.2
- Fix: a failing CPU/memory (`performance`) endpoint no longer invalidates the whole Deco refresh — the mesh keeps updating and previous CPU/memory values are retained instead of being reset. Authentication errors still trigger the reauth flow
- Keep fork improvements: request serialization, session anti-churn and logout, extended polling, security audit, resilient entity discovery

---

### v3.9.2.0

- Sync upstream v3.9.2: sensor setup when master Deco is unavailable (#540)
- Merge upstream CI/deps: ruff 0.15.21, actions/dependabot bumps
- Keep fork improvements: request serialization, session churn fix, 5xx fallback, security audit, coordinator-listener sensor discovery

---

### v3.9.1.1

- Add pytest suite (55 tests, ~70 % coverage on api/config_flow/coordinator)
- Release skill: doc rules + emplacement standard `skills/`
- README: liens HACS pointent vers `rjullien/ha-tplink-deco`

---

### v3.9.1.0

- Sync upstream v3.9.1: fix `EmptyDataException` on HA 2026.7 when router 307-redirects http→https (#539, aiohttp 3.14 cookie drop)
- Sync upstream #531: config flow polling interval as dropdown selector (keeps fork intervals 180/240/300s)
- Sync upstream CI/deps: actions/checkout v7, setup-python v6.3.0, release-drafter v7.5.1, ruff 0.15.20
- Keep fork improvements: request serialization, session churn fix, 5xx fallback, security audit
- Adopt 4-part versioning (`upstream.fork`) — replaces fork-only numbering from v3.14.x

---

### v3.14.1

- CI: fix workflow permissions for labeler + release-drafter

---

### v3.14.0

- Sync upstream: fallback to global client_list on 5xx per-node errors (#527)
- Add `normalize_name()` to strip legacy `<Error Decoding ...>` patterns (#531)
- Fix HA 2026.5+ deprecated import (`device_tracker.config_entry` → `device_tracker`)
- Keep fork improvements: sequential requests + per-node error handling

---

### v3.13.1

- Sync with upstream (v3.8.1 → v3.13.1)
- Cherry-pick upstream #526: decode_name_with_fallback guard + validate
- Keep extended polling intervals [10, 30, 60, 120, 180, 240, 300]

---

### v3.13.0

- Deep security/performance/bug audit
- Shutdown coordinators before logout
- Clearer config flow error messages

---

### v3.12.0

- Fix session churn: prevent session re-creation on every poll
- Add request serialization (API lock)
- Clear auth on 5xx errors (502 Bad Gateway)

---

### v3.11.0

- Fix 8 preexisting upstream bugs found during code audit
- Resilient performance endpoint
- Logout under lock

---

### v3.10.0

- Fix presence flickering on node failure
- Sensor crash guard
- Add 180/240/300s polling interval options

---

### v3.9.0

- Config flow and HA compatibility fixes
- Fix config flow validation
- Fix Deco name decoding

---

### v3.8.0

- Fix client naming by adding `ui_device_name` attribute

---

### v3.7.4

- Added CPU usage sensors (raw and smoothed)
- Added memory usage sensors (raw and smoothed)
- Added configurable polling interval (10 / 30 / 60 / 120 seconds)
- Added select entity for runtime polling control

---

### v3.7.3

- Fix for Home Assistant 2026.4 compatibility
- Added diagnostic entities (backhaul speed, max speed)
- Added polling control services and switch
- Improved API stability

### Client blocking and unblocking

Starting with v4.0.0, Home Assistant administrators can manage the Deco block
list for individual clients on supported firmware. Open **Settings > Devices &
services > TP-Link Deco**, then the options for the intended Deco entry. Enable
**Show experimental client blocking controls** and save. Open the **main Deco**
device (not the client device) and look for **Client access** under **Controls**.
In v4.1.0 and later, choose a client in step 1, then press **Block** or **Unblock**.
Use **Refresh block list** after changes in the Deco app.

The controls are off by default and were tested on a Deco X50. Updating an
existing installation of this repository to v4.0.0 requires no migration. Block list
membership describes the Deco rule, not whether a local service on that client
is reachable. Start with a device you can safely disconnect. See the
[client access guide](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#client-access-experimental)
for supported behavior and the administrator-only action.

### Client renaming

Starting with v4.1.0, administrators can rename connected clients on supported
Deco firmware. Enable **Show experimental client renaming controls** for the
intended Deco entry. On the main Deco device, use the **Client rename** controls
in order: select a client, enter and confirm a new name, then press **Apply**.
The name field holds a draft; it does not send a change on its own.

Renaming is off by default on the device page and independent of blocking.
The Deco name changes, not the Home Assistant entity ID. The integration
verifies the new name and existing client type before reporting success. See
the [client renaming guide](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#client-renaming-experimental).

### Syslog forwarding

Forwarding sends new Deco system log lines to a syslog server as RFC 5424
messages. It's off by default. To turn it on, enable **Forward the Deco system
log to a syslog server** in the integration options and enter the server's
host. Each config entry forwards its own Deco's log.

The port defaults to 514. UDP sends one datagram per line, and TCP ends each
line with a newline (RFC 6587).

Each run downloads the whole log at the chosen level. A download can take
several seconds, and other polling waits until it finishes. The interval
defaults to 300 seconds, with a minimum of 60.

Which lines are sent:

- Lines already in the log when forwarding is enabled or the level changes
  are not sent.
- After a restart, forwarding resumes from the saved position if it can be
  matched in the Deco's retained log, subject to the per-poll limit.
- A reported send failure keeps the saved position for a later retry. UDP
  does not acknowledge delivery, so a successful send is not proof of receipt.
- The Deco sometimes returns an empty or stale log, so a run that gets an
  empty log or can't find the last lines seen sends nothing.
- If two non-empty downloads in succession cannot find the saved position,
  for example after the Deco reboots, the downloaded log is treated as new,
  subject to the same time budget and checkpointed batch handling.
- Since v3.15.3, new lines are sent oldest first in batches of up to 1000,
  without discarding the beginning of a burst. Each completed batch saves
  progress. A failed, interrupted or paused run can resume from that position
  on a later poll, provided the remaining lines are still in the Deco log.
- A line without a Deco timestamp, such as the rest of a command's output, is
  sent with the timestamp and priority of the last timestamped line before it.

The log can contain client names, MAC/IP addresses and authentication-related
protocol data. It is not automatically redacted. Syslog sends it unencrypted,
so use a server on a trusted local network and review logs before sharing.
TCP retries after a partial send can duplicate lines.

Versions v3.15.0 through v3.15.2 discarded older excess lines at the 1000-line
poll cap. Update to v3.15.3 or newer to preserve the start of fetched bursts.
Sending/checkpointing has a 30-second budget per run, with the existing
per-batch network timeouts and UDP pacing retained. Unsent lines are retried
from the saved position; there is no separate durable queue of their content.
Router log rotation, failed delivery and partial-send retries can still cause
loss or duplication. This is not a guaranteed lossless archive. Avoid
shortening the polling interval on a slow mesh merely to reduce burst size.

See [Syslog in the wiki](https://github.com/dkwolf1/ha-deco/wiki/Syslog)
for receiver configuration, UDP/TCP tests and cleanup instructions.

Forwarding isn't available on firmware that uses the legacy encrypted web
session, such as the Deco S7 firmware listed under
[Tested Devices](#tested-devices). On that firmware, the integration logs one
warning and stops forwarding until it's reloaded.

---

## 🔧 Services

- `tplink_deco.pause_polling`
- `tplink_deco.resume_polling`
- `tplink_deco.reboot_deco`
- `tplink_deco.download_system_log`
- `tplink_deco.set_client_blocked` (experimental; administrator only)
- `tplink_deco.rename_client` (experimental; administrator only)

---

## 🔌 Entities

### Polling

- `switch.deco_polling`
- `select.polling_interval`
- `button.refresh_deco_status`

### Diagnostics

- CPU usage (raw + smoothed)
- Memory usage (raw + smoothed)
- Mobile data usage (only created when exposed by the firmware)

### WiFi status

- Main WiFi (disabled by default)
- Guest WiFi
- IoT WiFi

Read-only binary sensors show whether the main, guest and IoT WiFi networks are
enabled. Only networks exposed by the Deco firmware are created. The main WiFi
sensor is disabled by default because most models do not allow that network to
be switched off.

Network names (SSIDs) are not exposed by default. Enable **Show WiFi network
names on the WiFi status sensors** in the integration options to add them as
attributes. A sensor shows a single `ssid` attribute when all bands use the same
name, or one attribute per band (for example `ssid_band2_4` and `ssid_band5_1`)
when the names differ. The attribute is omitted when no name is reported.
Passwords are never exposed or logged.

Wireless status uses the configured integration polling interval and does not
delay integration setup when the optional endpoint is slow or unavailable.
Changing WiFi settings is not supported because the local write API is not
reliable across Deco models and firmware versions.

## 📦 Installation

### HACS (this fork)

Add custom repository: **`rjullien/ha-tplink-deco`** (category: Integration).

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rjullien&repository=ha-tplink-deco&category=integration)

> Do **not** use `amosyuen/ha-tplink-deco` if you want this fork (session lock, HA 2026.7 fix, extended polling).
> Do not install `dkwolf1/ha-deco` over an existing fork installation; it is the upstream, not `rjullien/ha-tplink-deco`.

### Manual

1. Copy `custom_components/tplink_deco` to your Home Assistant config folder
2. Restart Home Assistant
3. Add the integration via UI

# TP-Link Deco

The integration uses the local Deco web API for node and client tracking,
throughput, diagnostics, runtime polling controls and optional firmware-specific
endpoints. Some features are unavailable on particular models or firmware.

### Device Trackers

Device trackers are added for both decos and clients. The device tracker state marks whether the device is connected to the deco. If a device is not present, the previous values for attributes are saved except for `down_kilobytes_per_s` and `up_kilobytes_per_s`.

Turn on **Enable trackers for new clients** in the integration options to enable newly registered client trackers by default. The option is off by default and does not change existing entities or override Home Assistant's **Disable new entities** setting.

By default, Home Assistant may link a client tracker to a device from another integration when both report the same MAC address. Disable **Link client trackers to devices by MAC address** in the integration options to prevent this. The tracker keeps its entity ID and exposes the MAC as a state attribute, but no longer participates in MAC-based device matching or DHCP discovery. Existing client devices can then be removed manually; Deco devices remain protected.

#### Common Attributes

| Attribute       | Example Values (comma separated) |
| --------------- | -------------------------------- |
| mac             | 1A-B2-C3-4D-56-EF                |
| ip_address      | 192.168.0.100                    |
| device_type     | client, deco                     |
| connection_type | wired, band5, band2_4            |

#### Client Attributes

| Attribute            | Example Values (comma separated) |
| -------------------- | -------------------------------- |
| interface            | main, guest                      |
| down_kilobytes_per_s | 10.25                            |
| up_kilobytes_per_s   | 11.75                            |
| deco_device          | living_room                      |
| deco_mac             | 1A-B2-C3-4D-56-EF                |

#### Deco Attributes

| Attribute              | Example Values (comma separated) |
| ---------------------- | -------------------------------- |
| hw_version             | 2.0                              |
| sw_version             | 1.5.1 Build 20210204 Rel. 50164  |
| device_model           | x60                              |
| internet_online        | false, true                      |
| master                 | false, true                      |
| bssid_band2_4          | A1:B2:C3:D4:E5:F6                |
| bssid_band5            | A1:B2:C3:D4:E5:F6                |
| backhaul_bssid_band2_4 | A1:B2:C3:D4:E5:F6                |
| backhaul_bssid_band5   | A1:B2:C3:D4:E5:F6                |
| signal_band2_4         | 3                                |
| signal_band5           | 4                                |
| deco_device            | living_room                      |
| deco_mac               | 1A-B2-C3-4D-56-EF                |

Note: `deco_device` and `deco_mac` will only be set for non-master decos.

### Devices

A device is created for each deco. Each device contains the device_tracker entities for itself and any clients connected to it. Non-master deco devices will indicate that they are connected via the master deco device.

## Action Examples

### Reboot Deco

Reboots the specified decos. Example yaml:

```yaml
action: tplink_deco.reboot_deco
data:
  device_id:
    - ef41562be18e5e3057e232ffb26de9bb
    - d7f96b1f312d83f195b35ecdfbb3b02b
```

### Download System Log

Saves the Deco system log to `<config>/tplink_deco_logs/<filename>` and returns
the file path and line count. The file is the one the web UI's Save Log button
produces under Advanced > System > System Log.

```yaml
action: tplink_deco.download_system_log
data:
  config_entry_id: 01JABCDEF0123456789ABCDEFG # required with more than one Deco entry
  filename: deco.log # optional, defaults to deco-<timestamp>.log
  log_level: WARNING # optional, defaults to ALL
response_variable: system_log
```

Use **Developer tools > Actions** to run the action interactively. Select the
Deco entry there when more than one is loaded. `response_variable` is for a
script or automation; omit it in the interactive action editor. The response
contains the saved `path` and `line_count`. An existing file with the same name
is overwritten; omit `filename` to use a timestamped name.

Downloaded router logs are not automatically redacted and can contain
authentication-related data as well as network/client identifiers. This is
different from the integration's redacted Home Assistant diagnostics file.

The action isn't available on firmware that uses the legacy encrypted web
session, such as the Deco S7 firmware listed under
[Tested Devices](#tested-devices).

Since v3.15.2, plain-text, gzip-compressed and tar-packaged log snapshots are
decoded automatically, including compressed responses without a correct
`Content-Encoding` header. This applies to both manual downloads and syslog
forwarding, including the reported BE65 and BE9300 firmware variants. Only
the selected regular log file is read from an archive; nothing is extracted
to disk. No configuration changes are required.

<!-- ha-marketplace:exclude-start -->

{% if not installed %}
Independently maintained by [Dennis (@dkwolf1)](https://github.com/dkwolf1).

This integration provides local polling control and diagnostics for TP-Link Deco systems within Home Assistant.

For installation, configuration, troubleshooting, diagnostics, and firmware notes, see the [TP-Link Deco Wiki](https://github.com/dkwolf1/ha-deco/wiki).

**Switching from `amosyuen/ha-tplink-deco`?** If Marketplace shows **TP-Link Deco is in use**, cancel the uninstall prompt. To keep your existing Deco configuration, devices, and entity IDs, stay on the original installation for now. See the [migration guide](https://github.com/dkwolf1/ha-deco/wiki/Installation#switching-from-the-original-repository) for details.

For a dashboard view of your mesh, see the optional [TP-Link Deco Lovelace card (ha-tplink-card)](https://github.com/dkwolf1/ha-tplink-card). It shows mesh topology, connected clients, throughput, Wi-Fi status, and API diagnostics. Install the card separately after configuring the integration.

See the [public ha-deco roadmap](https://github.com/users/dkwolf1/projects/2) for ideas, work in progress, and shipped features.

See the [syslog setup and troubleshooting guide](https://github.com/dkwolf1/ha-deco/wiki/Syslog) for the optional forwarding feature introduced in v3.15.0. Existing installations do not need to enable forwarding or recreate the integration after upgrading.

---

## ✨ Features

### Diagnostics

- CPU usage (raw + smoothed)
- Memory usage (raw + smoothed)
- Backhaul and network diagnostics
- Monthly mobile data usage on supported 5G Deco firmware
- Coordinator health (last successful update, response time, timeouts, query mode,
  and last error)

### Session recovery

- Keeps the current Deco session during temporary connection drops to avoid
  unnecessary logins and session exhaustion.
- Automatically establishes a new session when the Deco rejects a stale session
  with HTTP 401/403.
- Recovers encrypted legacy sessions when a rebooted Deco returns an empty or
  invalid encrypted response.

### CPU / Memory sensors

Two types of sensors are available:

- **Raw** → direct values from the Deco (real-time, can fluctuate)
- **Smoothed** → averaged values over time (stable, ideal for dashboards)

**Use raw for:**

- debugging
- real-time monitoring

**Use smoothed for:**

- dashboards
- automations
- trend analysis

---

### Polling Control

#### Runtime control

- Pause / resume polling:

  - `tplink_deco.pause_polling`
  - `tplink_deco.resume_polling`

- Switch entity:
  - `switch.deco_polling`

Each config entry has its own polling switch. Since v3.15.0, the switch's
unique ID is scoped to that entry; the existing entity ID is preserved during
migration. Entity IDs can differ between installations. With multiple entries,
use each entry's switch rather than relying on the pause/resume actions to
select a particular mesh.

---

#### Polling interval control

Adjustable polling interval:

- 10 sec
- 30 sec (default)
- 60 sec
- 120 sec

Configurable:

- during setup
- via Home Assistant UI (select entity)

#### Deco status polling

`device_list` polling can be configured independently from client and
performance polling in the integration options. Enter an interval of at least
10 seconds, or use `0` to run `device_list` only during integration startup.

When automatic Deco status polling is disabled, client tracking and performance
updates continue normally. Deco online state, topology changes, and newly added
Deco nodes are refreshed only after reloading the integration or pressing the
`Refresh Deco status` button.

Some Deco firmware, including reported X20 firmware, may briefly interrupt
wireless-backhaul traffic while processing `device_list`. A longer interval or
startup-only mode can mitigate this firmware behavior.

---

#### Benefits

- Reduces API load
- Prevents session conflicts
- Improves stability
- Better control over performance

---

### WiFi network status

Read-only binary sensors show whether the main, guest and IoT WiFi networks are
enabled. Only networks exposed by the Deco firmware are created. The main WiFi
sensor is disabled by default because most models do not allow that network to
be switched off.

Network names (SSIDs) are not exposed by default. Enable **Show WiFi network
names on the WiFi status sensors** in the integration options to add them as
attributes. A sensor shows a single `ssid` attribute when all bands use the same
name, or one attribute per band (for example `ssid_band2_4` and `ssid_band5_1`)
when the names differ. The attribute is omitted when no name is reported.
Passwords are never read.

Wireless status uses the configured integration polling interval and does not
delay integration setup when the optional endpoint is slow or unavailable.
Changing WiFi settings is not supported because the local write API is not
reliable across Deco models and firmware versions.

### Client blocking and unblocking

Starting with v4.0.0, Home Assistant administrators can manage the Deco block
list for individual clients on supported firmware. Open **Settings > Devices &
services > TP-Link Deco**, then the options for the intended Deco entry. Enable
**Show experimental client blocking controls** and save. Open the **main Deco**
device (not the client device) and look for **Client access** under **Controls**.
In v4.1.0 and later, choose a client in step 1, then press **Block** or **Unblock**.
Use **Refresh block list** after changes in the Deco app.

The controls are off by default and were tested on a Deco X50. Updating an
existing installation of this repository to v4.0.0 requires no migration. Block list
membership describes the Deco rule, not whether a local service on that client
is reachable. Start with a device you can safely disconnect. See the
[client access guide](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#client-access-experimental)
for supported behavior and the administrator-only action.

### Client renaming

Starting with v4.1.0, administrators can rename connected clients on supported
Deco firmware. Enable **Show experimental client renaming controls** for the
intended Deco entry. On the main Deco device, use the **Client rename** controls
in order: select a client, enter and confirm a new name, then press **Apply**.
The name field holds a draft; it does not send a change on its own.

Renaming is off by default on the device page and independent of blocking.
The Deco name changes, not the Home Assistant entity ID. The integration
verifies the new name and existing client type before reporting success. See
the [client renaming guide](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#client-renaming-experimental).

### Syslog forwarding

Forwarding sends new Deco system log lines to a syslog server as RFC 5424
messages. It's off by default. To turn it on, enable **Forward the Deco system
log to a syslog server** in the integration options and enter the server's
host. Each config entry forwards its own Deco's log.

The port defaults to 514. UDP sends one datagram per line, and TCP ends each
line with a newline (RFC 6587).

Each run downloads the whole log at the chosen level. A download can take
several seconds, and other polling waits until it finishes. The interval
defaults to 300 seconds, with a minimum of 60.

Which lines are sent:

- Lines already in the log when forwarding is enabled or the level changes
  are not sent.
- After a restart, forwarding resumes from the saved position if it can be
  matched in the Deco's retained log, subject to the per-poll limit.
- A reported send failure keeps the saved position for a later retry. UDP
  does not acknowledge delivery, so a successful send is not proof of receipt.
- The Deco sometimes returns an empty or stale log, so a run that gets an
  empty log or can't find the last lines seen sends nothing.
- If two non-empty downloads in succession cannot find the saved position,
  for example after the Deco reboots, the downloaded log is treated as new,
  subject to the same time budget and checkpointed batch handling.
- Since v3.15.3, new lines are sent oldest first in batches of up to 1000,
  without discarding the beginning of a burst. Each completed batch saves
  progress. A failed, interrupted or paused run can resume from that position
  on a later poll, provided the remaining lines are still in the Deco log.
- A line without a Deco timestamp, such as the rest of a command's output, is
  sent with the timestamp and priority of the last timestamped line before it.

The log can contain client names, MAC/IP addresses and authentication-related
protocol data. It is not automatically redacted. Syslog sends it unencrypted,
so use a server on a trusted local network and review logs before sharing.
TCP retries after a partial send can duplicate lines.

Versions v3.15.0 through v3.15.2 discarded older excess lines at the 1000-line
poll cap. Update to v3.15.3 or newer to preserve the start of fetched bursts.
Sending/checkpointing has a 30-second budget per run, with the existing
per-batch network timeouts and UDP pacing retained. Unsent lines are retried
from the saved position; there is no separate durable queue of their content.
Router log rotation, failed delivery and partial-send retries can still cause
loss or duplication. This is not a guaranteed lossless archive. Avoid
shortening the polling interval on a slow mesh merely to reduce burst size.

See [Syslog in the wiki](https://github.com/dkwolf1/ha-deco/wiki/Syslog)
for receiver configuration, UDP/TCP tests and cleanup instructions.

Forwarding isn't available on firmware that uses the legacy encrypted web
session, such as the Deco S7 firmware listed under
[Tested Devices](#tested-devices). On that firmware, the integration logs one
warning and stops forwarding until it's reloaded.

---

## 🔧 Services

- `tplink_deco.pause_polling`
- `tplink_deco.resume_polling`
- `tplink_deco.reboot_deco`
- `tplink_deco.download_system_log`
- `tplink_deco.set_client_blocked` (experimental; administrator only)
- `tplink_deco.rename_client` (experimental; administrator only)

---

## 🔌 Entities

### Polling

- `switch.deco_polling`
- `select.polling_interval`
- `button.refresh_deco_status`

### Diagnostics

- CPU usage (raw + smoothed)
- Memory usage (raw + smoothed)
- Mobile data usage (only created when exposed by the firmware)

### WiFi status

- Main WiFi (disabled by default)
- Guest WiFi
- IoT WiFi

## Device Tracking and Topology

The integration uses the local Deco web API for node and client tracking,
throughput, diagnostics, runtime polling controls and optional firmware-specific
endpoints. Some features are unavailable on particular models or firmware.

### Device Trackers

Device trackers are added for both decos and clients. The device tracker state marks whether the device is connected to the deco. If a device is not present, the previous values for attributes are saved except for `down_kilobytes_per_s` and `up_kilobytes_per_s`.

Turn on **Enable trackers for new clients** in the integration options to enable newly registered client trackers by default. The option is off by default and does not change existing entities or override Home Assistant's **Disable new entities** setting.

By default, Home Assistant may link a client tracker to a device from another integration when both report the same MAC address. Disable **Link client trackers to devices by MAC address** in the integration options to prevent this. The tracker keeps its entity ID and exposes the MAC as a state attribute, but no longer participates in MAC-based device matching or DHCP discovery. Existing client devices can then be removed manually; Deco devices remain protected.

#### Common Attributes

| Attribute       | Example Values (comma separated) |
| --------------- | -------------------------------- |
| mac             | 1A-B2-C3-4D-56-EF                |
| ip_address      | 192.168.0.100                    |
| device_type     | client, deco                     |
| connection_type | wired, band5, band2_4            |

#### Client Attributes

| Attribute            | Example Values (comma separated) |
| -------------------- | -------------------------------- |
| interface            | main, guest                      |
| down_kilobytes_per_s | 10.25                            |
| up_kilobytes_per_s   | 11.75                            |
| deco_device          | living_room                      |
| deco_mac             | 1A-B2-C3-4D-56-EF                |

#### Deco Attributes

| Attribute              | Example Values (comma separated) |
| ---------------------- | -------------------------------- |
| hw_version             | 2.0                              |
| sw_version             | 1.5.1 Build 20210204 Rel. 50164  |
| device_model           | x60                              |
| internet_online        | false, true                      |
| master                 | false, true                      |
| bssid_band2_4          | A1:B2:C3:D4:E5:F6                |
| bssid_band5            | A1:B2:C3:D4:E5:F6                |
| backhaul_bssid_band2_4 | A1:B2:C3:D4:E5:F6                |
| backhaul_bssid_band5   | A1:B2:C3:D4:E5:F6                |
| signal_band2_4         | 3                                |
| signal_band5           | 4                                |
| deco_device            | living_room                      |
| deco_mac               | 1A-B2-C3-4D-56-EF                |

Note: `deco_device` and `deco_mac` will only be set for non-master decos.

### Devices

A device is created for each deco. Each device contains the device_tracker entities for itself and any clients connected to it. Non-master deco devices will indicate that they are connected via the master deco device.

## Action Examples

### Reboot Deco

Reboots the specified decos. Example yaml:

```yaml
action: tplink_deco.reboot_deco
data:
  device_id:
    - ef41562be18e5e3057e232ffb26de9bb
    - d7f96b1f312d83f195b35ecdfbb3b02b
```

### Download System Log

Saves the Deco system log to `<config>/tplink_deco_logs/<filename>` and returns
the file path and line count. The file is the one the web UI's Save Log button
produces under Advanced > System > System Log.

```yaml
action: tplink_deco.download_system_log
data:
  config_entry_id: 01JABCDEF0123456789ABCDEFG # required with more than one Deco entry
  filename: deco.log # optional, defaults to deco-<timestamp>.log
  log_level: WARNING # optional, defaults to ALL
response_variable: system_log
```

Use **Developer tools > Actions** to run the action interactively. Select the
Deco entry there when more than one is loaded. `response_variable` is for a
script or automation; omit it in the interactive action editor. The response
contains the saved `path` and `line_count`. An existing file with the same name
is overwritten; omit `filename` to use a timestamped name.

Downloaded router logs are not automatically redacted and can contain
authentication-related data as well as network/client identifiers. This is
different from the integration's redacted Home Assistant diagnostics file.

The action isn't available on firmware that uses the legacy encrypted web
session, such as the Deco S7 firmware listed under
[Tested Devices](#tested-devices).

Since v3.15.2, plain-text, gzip-compressed and tar-packaged log snapshots are
decoded automatically, including compressed responses without a correct
`Content-Encoding` header. This applies to both manual downloads and syslog
forwarding, including the reported BE65 and BE9300 firmware variants. Only
the selected regular log file is read from an archive; nothing is extracted
to disk. No configuration changes are required.

<!-- ha-marketplace:exclude-start -->

{% if not installed %}
Availability varies by model and firmware. See the [compatibility guide](https://github.com/dkwolf1/ha-deco/wiki/Supported-Devices-and-Firmware).

## Installation

### HACS (this fork)

Home Assistant **2025.12.0 or newer** and local access to the main Deco are
required. Sign in with `admin` and the Deco **owner** password.

<!-- ha-marketplace:exclude-start -->

Add custom repository: **`rjullien/ha-tplink-deco`** (category: Integration).

Install the fork, restart Home Assistant, then add **TP-Link Deco** under
**Settings > Devices & services**. See the [upstream installation guide](https://github.com/dkwolf1/ha-deco/wiki/Installation)
for manual installation or migration details.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rjullien&repository=ha-tplink-deco&category=integration)

> Do **not** use `amosyuen/ha-tplink-deco` if you want this fork (session lock, HA 2026.7 fix, extended polling).
> Do not install `dkwolf1/ha-deco` over an existing fork installation; it is the upstream, not `rjullien/ha-tplink-deco`.

### Manual

1. Using the tool of choice open the directory (folder) for your [HA configuration](https://www.home-assistant.io/docs/configuration/) (where you find `configuration.yaml`).
2. If you do not have a `custom_components` directory (folder) there, you need to create it.
3. In the `custom_components` directory (folder) create a new folder called `tplink_deco`.
4. Download _all_ the files from the `custom_components/tplink_deco/` directory (folder) in this repository.
5. Place the files you downloaded in the new directory (folder) you created.
6. Restart Home Assistant

When updating manually, back up the existing integration directory, use all
files from the same published release (including new modules and translation
files), and restart Home Assistant fully. Do not delete the configured
integration or its entity registry to update the files. Do not mix files from
different releases or copy an extra nested `tplink_deco` directory.

{% endif %}

<!-- ha-marketplace:exclude-end -->

### Switch from the original repository

Both repositories use the same domain, `tplink_deco`, and cannot be installed
side by side. If Marketplace says **TP-Link Deco is in use**, cancel the
uninstall prompt rather than deleting the integration and its entities. Read
the [migration guide](https://github.com/dkwolf1/ha-deco/wiki/Installation#switching-from-the-original-repository)
first.

## Configuration (Important! Please Read)

Open **Settings > Devices & services > TP-Link Deco** to configure your mesh.
See the [configuration guide](https://github.com/dkwolf1/ha-deco/wiki/Configuration)
for connection settings, polling, trackers, optional controls, and logs.

### Login credentials

Use the username `admin` with the TP-Link **owner** password. The integration
uses the local Deco web login, not the email address used by the mobile app.

#### Manager account

Use a separate manager account for day-to-day use of the Deco app. Manager
credentials do not work in the integration. Owner logins in the app or browser
can interrupt the integration's session. See the [login guide](https://github.com/dkwolf1/ha-deco/wiki/Installation#recommended-account-arrangement).

### HTTPS and certificate fingerprints

Prefer standard HTTPS verification or an independently verified certificate
fingerprint. A failed pin check does not fall back to HTTP. Legacy HTTP is
unencrypted, and HTTPS without verification cannot confirm the Deco's identity.
See [HTTPS setup and fingerprint replacement](https://github.com/dkwolf1/ha-deco/wiki/Configuration#https-certificate-fingerprint).

### Mesh topology

For a wired satellite with no reported uplink, you can choose its upstream Deco
under **Mesh topology**. Reported links take priority. Leave the choice blank if
the upstream Deco is unknown. See the [mesh topology guide](https://github.com/dkwolf1/ha-deco/wiki/Configuration#mesh-topology).

### DHCP address reservations

In **v4.7.0**, supported Deco meshes can expose a DHCP reservations table,
`reserved_ip` on client trackers, and the main Deco's **Operating mode**.
Reading does not require the experimental write option.

Adding a client's current IPv4 address and, since **v4.8.0**, removing a
reservation are **experimental and off by default**. Both require a
supported Deco in router mode that provides DHCP. Removing a reservation
requires explicit confirmation. **Adding or removing a reservation may
briefly interrupt Wi-Fi.** See the
[DHCP reservations guide](https://github.com/dkwolf1/ha-deco/wiki/Configuration#dhcp-reservations).

### Satellite CPU and memory

Since **v4.8.0**, supported satellites can expose their own CPU and memory
sensors. Enable them per node in **Satellite performance (experimental)**.
Home Assistant can retrieve the HTTPS fingerprints without signing in;
verify them before confirming. Tested on X50 and M4R satellites. See the
[satellite performance guide](https://github.com/dkwolf1/ha-deco/wiki/Configuration#satellite-performance).

## Entities

<a name="-entities"></a>

Find trackers, sensors, diagnostics, and controls on each Deco's device page.
Some entities are disabled by default. See the
[entity reference](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions)
or use the separate [Deco Lovelace card](https://github.com/dkwolf1/ha-tplink-card)
to display the mesh in a dashboard.

<a name="notify-on-new-entities"></a>

See the [new tracker notification example](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#notify-when-a-client-tracker-is-created)
for an automation that runs when Home Assistant registers a tracker.

## Actions

Use **Developer tools > Actions**, a script, or an automation. The
[action reference](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#actions)
lists data parameters and runnable examples.

<a name="-services"></a>
<a name="-actions-services"></a>

### Schedule Wi-Fi scans and optimization

See the [Wi-Fi automation blueprint and YAML example](https://github.com/dkwolf1/ha-deco/wiki/Configuration#import-the-wi-fi-optimization-blueprint)
for scheduled scans, optional optimization, and channel-change notifications.
Optimization can briefly disconnect Wi-Fi.

### Check mesh health

**Check mesh health** reports ping replies and response times from Home
Assistant to each Deco. It does not measure internet speed or Wi-Fi
interference. The last result is restored after a restart or integration
reload; no new check runs automatically.
See the [mesh check guide](https://github.com/dkwolf1/ha-deco/wiki/Entities-and-Actions#mesh-health-check).

## Troubleshooting

- [Installation and migration](https://github.com/dkwolf1/ha-deco/wiki/Installation)
- [Wrong or missing clients and other common errors](https://github.com/dkwolf1/ha-deco/wiki/Troubleshooting)
- [Syslog setup, limits and troubleshooting](https://github.com/dkwolf1/ha-deco/wiki/Syslog)
- [Collect diagnostics before opening a bug](https://github.com/dkwolf1/ha-deco/wiki/Diagnostics-and-Bug-Reports)

### Timeout error

Check the main Deco address, local network reachability and whether another
owner session is open. See [timeouts and slow polling](https://github.com/dkwolf1/ha-deco/wiki/Troubleshooting#timeouts-and-slow-polling).

## Credits and support

Thanks to [Amos Yuen](https://github.com/amosyuen) for the
[original integration](https://github.com/amosyuen/ha-tplink-deco), and to
[@oncleben31](https://github.com/oncleben31) and [@Ludeeus](https://github.com/ludeeus)
for the [Cookiecutter](https://github.com/oncleben31/cookiecutter-homeassistant-custom-component)
and [integration blueprint](https://github.com/custom-components/integration_blueprint)
templates. Thanks to [Roy (@HiDiHo01)](https://github.com/HiDiHo01) for proposing
HTTPS fingerprint verification, and to all [contributors](https://github.com/dkwolf1/ha-deco/graphs/contributors).

## Tested Devices

- Deco M4
- Deco M5
- Deco M9 Plus
- Deco P7
- Deco P9
- Deco PX50
- Deco S4
- Deco S7 (1.3.0 Build 20220609 Rel. 64814)
- Deco X20
- Deco X50
- Deco X60
- Deco X68
- Deco X73-DSL(1.0)
- Deco XE75
- Deco X90
- Mercusys Halo H70X
- Mercusys Halo H80X

The Deco S7 firmware listed above uses a legacy encrypted local-web session over
HTTP. The integration detects and handles this authentication and request format,
including numeric values returned as strings by the legacy API.

## Upstream contributions

Upstream fixes now target [dkwolf1/ha-deco](https://github.com/dkwolf1/ha-deco); amosyuen/ha-tplink-deco has been unmaintained since v3.15.3. New proposal branches live in [rjullien/ha-deco](https://github.com/rjullien/ha-deco), branched from dkwolf1/ha-deco `main`. The existing rules remain: one problem per PR, at most one new PR per week and only after earlier ones got an answer. The PR text stays in `upstream-prs/`. The Devin token cannot open PRs upstream: the owner opens them from the compare link. The weekly Devin check updates the Status column.

| PR                                                                                                                    | Branch                                                                                                                                                                            | Text                                                                                        | Status                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Keep session on transient transport errors (no `clear_auth()` on `ServerDisconnectedError` / `ClientConnectorError`)  | [upstream/keep-session-on-transport-errors](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:upstream/keep-session-on-transport-errors?expand=1) | [keep-session-on-transport-errors.md](upstream-prs/keep-session-on-transport-errors.md)     | **Merged** upstream in v3.11.0 (squash `94efbb9`), after maintainer-requested outer-session fix + 3 tests + live master/satellite reboot tests. In fork service since v3.10.5.0/v3.10.5.1. Validé — aucun problème en prod depuis 2026-10-12 (revérifié 2026-11-14)                                                                                                                                                                                                                                                                                                                                                         |
| Recover on `-5002` session expiry mid-use (authenticated `-5002` → `clear_auth` + `EmptyDataException`, one re-login) | [upstream/stale-session-5002](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:upstream/stale-session-5002?expand=1)                             | [stale-session-5002.md](upstream-prs/stale-session-5002.md)                                 | In service in the fork since v3.11.0.0 (safeguard A7). Validé — aucun problème en prod depuis 2026-10-14 (revérifié 2026-11-14). **Merged** upstream as [amosyuen#620](https://github.com/amosyuen/ha-tplink-deco/pull/620) in v3.12.1 (commit `e7eac69`, co-authored by rjullien). Follow-up 2026-10-31 on [#606](https://github.com/amosyuen/ha-tplink-deco/pull/606): dkwolf1 asked for a live `-5002` excerpt; none observed in prod, so nothing further to test for now. Debug logging enabled on prod (`logger.set_level`, until next restart) to capture one if it occurs                                            |
| Reboot service fails when a device does not have exactly one identifier                                               | [upstream/reboot-device-identifiers](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:upstream/reboot-device-identifiers?expand=1)               | [reboot-device-identifiers.md](upstream-prs/reboot-device-identifiers.md)                   | **Merged** upstream as [amosyuen#632](https://github.com/amosyuen/ha-tplink-deco/pull/632) on 2026-10-31, released in [v3.12.4](https://github.com/amosyuen/ha-tplink-deco/releases/tag/v3.12.4); in the fork since v3.14.2.0 (copied to prod 2026-11-07, running since the HA restart of 2026-11-13)                                                                                                                                                                                                                                                                                                                       |
| `snake_case_to_title_space(None)` when a Deco has no nickname                                                         | [fix/deco-without-nickname](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:fix/deco-without-nickname?expand=1)                                 | [deco-without-nickname.md](upstream-prs/deco-without-nickname.md)                           | **Merged** upstream as [amosyuen#651](https://github.com/amosyuen/ha-tplink-deco/pull/651) on 2026-11-08 (commit `af59759`, MAC address as final fallback), released in [v3.15.0](https://github.com/amosyuen/ha-tplink-deco/releases/tag/v3.15.0); in the fork since v3.15.2.0                                                                                                                                                                                                                                                                                                                                             |
| `sysauth=[a-f0-9]+` cookie regex too strict                                                                           | —                                                                                                                                                                                 | —                                                                                           | Skipped — no field evidence: the only rationale was a hypothetical "firmware could return other chars" from the #521 audit; no upstream issue; the fork runs the upstream regex without problem on XE75 Pro.                                                                                                                                                                                                                                                                                                                                                                                                                |
| Log out on unload to free the Deco session                                                                            | [fix/logout-on-unload](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:fix/logout-on-unload?expand=1)                                           | [logout-on-unload.md](upstream-prs/logout-on-unload.md)                                     | Opened as [amosyuen#652](https://github.com/amosyuen/ha-tplink-deco/pull/652); dkwolf1 fixed the unload order and continued it in [amosyuen#656](https://github.com/amosyuen/ha-tplink-deco/pull/656) (**merged** 2026-11-08, commit `6306002`, co-authored by rjullien), released in [v3.15.0](https://github.com/amosyuen/ha-tplink-deco/releases/tag/v3.15.0). Open request from dkwolf1: test reload/unload on a v3.15 build and confirm normal reconnection without shutdown/logout errors; fork v3.15.2.1 running in prod since the HA restart of 2026-11-20; test pending (needs one integration reload, owner's go) |
| Reauthentication resets name prefixes/postfixes and syslog host                                                       | [fix/reauth-keeps-optional-settings](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:fix/reauth-keeps-optional-settings?expand=1)               | [reauth-keeps-optional-settings.md](upstream-prs/reauth-keeps-optional-settings.md)         | **Merged** as [amosyuen#677](https://github.com/amosyuen/ha-tplink-deco/pull/677) on 2026-11-15 (commit `c8b597e`), released in [v3.15.3](https://github.com/amosyuen/ha-tplink-deco/releases/tag/v3.15.3). Validated: no problem after 1 day in prod (since 2026-11-20, fork v3.15.2.1, safeguard D10)                                                                                                                                                                                                                                                                                                                     |
| Options flow saves changed credentials untested after a corrected validation error                                    | [fix/options-retest-changed-credentials](https://github.com/amosyuen/ha-tplink-deco/compare/main...rjullien:ha-tplink-deco:fix/options-retest-changed-credentials?expand=1)       | [options-retest-changed-credentials.md](upstream-prs/options-retest-changed-credentials.md) | Not opened — not needed: amosyuen is unmaintained and dkwolf1/ha-deco already compares against the stored entry data. Kept in the fork (safeguard D11).                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Syslog continuation lines lose their header after more than `TAIL_LINES` (20) lines                                   | [fix/syslog-continuation-header](https://github.com/dkwolf1/ha-deco/compare/main...rjullien:ha-deco:fix/syslog-continuation-header?expand=1)                                      | [syslog-continuation-header.md](upstream-prs/syslog-continuation-header.md)                 | Ready, not opened yet (waiting for the owner, target dkwolf1/ha-deco). Bug re-checked on dkwolf1/ha-deco main 2026-12-19 (`previous=fetched[max(0, start - TAIL_LINES) : start]`). In the fork since v3.15.2.1 (safeguard D12). Validé — aucun problème syslog après 25 jours en prod (depuis 2026-11-24, fork 3.15.2.2). Incident prod sans lien avec D12 le 2026-12-14 : liste des clients lente (médiane 62 s, pic 311 s, 15 timeouts), 15 reloads CRM de 07:39 à 14:45 UTC, rétablie à 14:47 UTC sans reboot Deco                                                                                                       |

Next in queue (one per week, after an answer): D11 was dropped (already fixed in dkwolf1/ha-deco: the options flow compares against the original config). D12 is ready above. The queue is then empty.

Closed as superseded: #520 (session serialization, landed as #563 / #556) and #521 (items 1, 4, 5 fixed upstream; the rest are queued above).

## Known Issues

### Syslog sends nothing or reports the 1000-line cap

The receiver must listen on the exact host, port and UDP/TCP protocol configured
in the integration. Inbound firewall rules must match that protocol, and a VPN
or network isolation can prevent delivery. The first successful download after
enabling forwarding only records a starting point; allow a later poll to send
new lines. The default interval is five minutes.

A successful UDP send does not confirm receipt. On v3.15.0 through v3.15.2,
cap warnings mean older excess lines were skipped; update to v3.15.3 or newer
for chronological, checkpointed batches. See the
[syslog guide](https://github.com/dkwolf1/ha-deco/wiki/Syslog) for details.

### Deprecated connection-class warning

The `CONN_CLASS_CLOUD_POLL` warning from this integration is resolved in
v3.15.0. Update all integration files and fully restart Home Assistant. An old
log entry can remain visible after the fix; check its timestamp. Warnings
from other integrations require fixes in those integrations.

### Timeout Error

Some routers give a lot of timeout errors like `Timeout fetching tplink_deco`, which cause the devices to be unavailable. This is a problem with the router. Potential mitigations:

- Rebooting the router
- Increasing [timeout seconds](#timeout-seconds) in integration config
- Increasing [timeout error retry count](#timeout-error-retry-count) in integration config

### Extra Devices

You may see extra devices show up under the Tp-Link deco integration as per https://github.com/amosyuen/ha-tplink-deco/issues/73. This is expected because the entities use macs for their unique ID. If there is another integration that exposes the same device using their mac, Home Assistant will combine the info from devices that have the same unique ID. This is working as intended since they represent the same device.

## Contributions are welcome!

If you want to contribute to this please read the [Contribution guidelines](https://github.com/dkwolf1/ha-deco/blob/main/CONTRIBUTING.md)

## Credits

Thanks to [Amos Yuen](https://github.com/amosyuen) for creating the [original integration](https://github.com/amosyuen/ha-tplink-deco).

Thank you to all contributors. The v3.15.0 system-log and compatibility work
includes contributions from [@alunduil](https://github.com/alunduil),
[@gappleby](https://github.com/gappleby), [@rjullien](https://github.com/rjullien),
[@SJRepos](https://github.com/SJRepos), [@misa1515](https://github.com/misa1515)
and [@dkwolf1](https://github.com/dkwolf1). See the release notes and commit
history for individual contributions.

[![Community Forum][forum-shield]][forum]

This project was generated from [@oncleben31](https://github.com/oncleben31)'s [Home Assistant Custom Component Cookiecutter](https://github.com/oncleben31/cookiecutter-homeassistant-custom-component) template.

Code template was mainly taken from [@Ludeeus](https://github.com/ludeeus)'s [integration_blueprint][integration_blueprint] template

---

[integration_blueprint]: https://github.com/custom-components/integration_blueprint
[black]: https://github.com/psf/black
[black-shield]: https://img.shields.io/badge/code%20style-black-000000.svg?style=for-the-badge
[commits-shield]: https://img.shields.io/github/commit-activity/y/dkwolf1/ha-deco.svg?style=for-the-badge
[commits]: https://github.com/dkwolf1/ha-deco/commits/main
[hacs]: https://hacs.xyz
[hacsbadge]: https://img.shields.io/badge/HACS-Default-orange.svg?style=for-the-badge
[exampleimg]: example.png
[forum-shield]: https://img.shields.io/badge/community-forum-brightgreen.svg?style=for-the-badge
[forum]: https://community.home-assistant.io/
[license-shield]: https://img.shields.io/github/license/dkwolf1/ha-deco.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-%40dkwolf1-blue.svg?style=for-the-badge
[pre-commit]: https://github.com/pre-commit/pre-commit
[pre-commit-shield]: https://img.shields.io/badge/pre--commit-enabled-brightgreen?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/dkwolf1/ha-deco.svg?style=for-the-badge
[releases]: https://github.com/dkwolf1/ha-deco/releases
[user_profile]: https://github.com/dkwolf1

## Support

If you find ha-deco useful, you can [support its maintenance on Ko-fi](https://ko-fi.com/dkw1988).
[Contributing guidelines](CONTRIBUTING.md) · [Report an issue](https://github.com/dkwolf1/ha-deco/issues) · [Support on Ko-fi](https://ko-fi.com/dkw1988)
