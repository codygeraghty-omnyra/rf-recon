"""
Connection detection + background auto-update of every data source.

Sources and their per-source settings live in the `setting` table:
  update.auto            master switch (all enabled sources)
  update.wifi_only       skip updates on cellular / metered links
  update.sources         {source_id: {"enabled": bool, "interval_h": n}}
FCC sources update nationwide (or for the configured states); crowd sources
update for the active mission's area (and any mission marked auto_refresh).
Enabled sources that are due run in parallel.
"""
import json
import os
import platform
import re
import socket
import sqlite3
import subprocess
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import build
import uls_import

SOURCES = {
    # id: (label, kind, default interval hours, description)
    "uls:LMpriv": ("FCC ULS: Private land mobile", "fcc", 168, "Public safety, business/industrial"),
    "uls:LMcomm": ("FCC ULS: Commercial land mobile", "fcc", 168, "Commercial IB, SMR"),
    "uls:LMbcast": ("FCC ULS: Broadcast auxiliary", "fcc", 168, "Remote pickup, STL"),
    "uls:paging": ("FCC ULS: Paging", "fcc", 168, "Paging and radiotelephone"),
    "uls:coast": ("FCC ULS: Marine & aviation ground", "fcc", 168, "Coast and ground stations"),
    "uls:micro": ("FCC ULS: Microwave", "fcc", 168, "Point-to-point links (large file)"),
    "uls:cell": ("FCC ULS: Cellular 800 MHz sites", "fcc", 168, "Each carrier's licensed 800 MHz sites: where, which tower, frequencies each way, power (about 24 MB)"),
    "uls_daily": ("FCC ULS: daily changes (land mobile, paging, coast, cellular, microwave, towers)", "fcc", 24, "The FCC's change files, one for each day of the week: a new or changed antenna structure (tower) registration, where the tower file is loaded, and a new or changed land mobile (private, commercial, broadcast auxiliary), paging or coast and aviation ground licence (and 800 MHz cellular site, and microwave licence with its links), for each of those loaded here, shows the next day instead of at the monthly full resync, and applications filed but not yet granted show apart, marked pending. A few hundred KB a day (microwave up to a few MB)"),
    "fcc_rules": ("FCC rules watch (ECFS filings)", "fcc", 24, "New filings in the FCC dockets that change DAS and ERCES work: signal boosters, the 4.9 GHz band, the T-band, the Covered List, equipment authorization, NG911 and 911 location. Needs a free api.data.gov key"),
    "mw_pending": ("FCC microwave applications (pending)", "fcc", 168, "Links filed but not yet granted (about 445 MB download)"),
    "spectrum": ("FCC carrier spectrum (market licences)", "fcc", 168, "Who holds which block in each market: cellular, PCS, AWS, 600, 700, 3.45 GHz, C-band, CBRS (about 115 MB)"),
    "asr": ("FCC Antenna Structures (towers)", "fcc", 168, "Registered towers and heights"),
    "bcast": ("FCC broadcast stations (AM / FM / TV)", "fcc", 168, "AM, FM, TV, low-power and translators"),
    "nwr": ("NOAA Weather Radio transmitters", "reference", 168, "~1,000 transmitters and the counties each one warns"),
    "faa": ("FAA aviation frequencies (NASR)", "reference", 168, "Towers, ATIS, approach, CTAF, navaids, ILS; new cycle every 28 days"),
    "wigle": ("WiGLE (Wi-Fi/BT/cell)", "crowd", 168, "Needs your WiGLE API name + token"),
    "opencellid": ("OpenCelliD (cell towers)", "crowd", 336, "Needs your OpenCelliD key"),
    "opencellid_us": ("OpenCelliD: every US cell", "crowd", 720, "Every cell OpenCelliD has in the US (its country files, MCC 310 to 316), so cell sites show anywhere. Needs your OpenCelliD key; a large download, monthly"),
    "osm_towers": ("OpenStreetMap towers and masts (Overpass)", "crowd", 2160, "Towers, masts, water tanks and rooftop phone masts mapped in OpenStreetMap (ODbL), for the tower report: the mission areas here, and within 8 km of an address when a tower report tops up. Tiles of 0.2 degrees kept 90 days, one request at a time, at most 100 a day. Off until you switch it on, and Update all and All on leave it as it is: the public Overpass server asks commercial use to run its own or a paid server (the setting osm_towers.server, https to a public host). Cody's own build only until counsel rules on mixing OSM with the crowd's cells"),
    "repeaterbook": ("RepeaterBook (repeaters)", "crowd", 336, "Needs a RepeaterBook token, which Your API keys doesn't take (RepeaterBook's policy discourages tools that mix sources)"),
    "sigwiki": ("Signal ID Wiki catalog", "reference", 720, "What a signal could be: ~600 signals, modes, bandwidths"),
    "fss": ("FCC satellite earth stations (C-band)", "fcc", 168, "About 470 protected receive sites, 3.6 to 4.2 GHz, with where each dish points"),
    "fcc_boosters": ("FCC signal booster registrations (Class B)", "fcc", 168, "Every Class B signal booster registered with the FCC (47 CFR 90.219(d)(5)), about 18,400: where it is, its call signs and frequencies, the company and the date, for DAS jobs, Prospects and the map. Checked weekly and downloaded only when the FCC's list changed (about 10 requests). The registrants' named contacts are kept apart, on this PC and the server only, for the admin"),
    "psap": ("FCC 911 PSAP registry (911 call centres)", "reference", 720, "About 8,900 call centres at town level, from the FCC's registry of 30 Oct 2026 (a person downloads it from fcc.gov: tools/psap_registry.py)"),
    "grantee": ("FCC equipment grantee codes", "reference", 2160, "Every company code that starts an FCC ID, with its name and address: the FCC's own current list from the DAStastic site (FCC open data of March 2021 if the site can't be reached)"),
    "artemis": ("Artemis signal database (waterfalls and audio)", "reference", 720, "A waterfall picture and an audio clip for each Signal ID Wiki signal, shown beside its matches (Ares Valley; about 300 MB; checked monthly, downloaded only when there's a new release)"),
    "bdc": ("FCC carrier coverage (Broadband Map)", "fcc", 720, "Each carrier's modelled 3G / 4G / 5G coverage and signal, for the carrier-coverage states; new release twice a year"),
    "bdc_extra": ("FCC broadband extras (coverage checks, fixed wireless, link budgets)", "fcc", 720, "The FCC's resolved coverage challenges, verifications and audits, who offers fixed wireless where, and each carrier's filed link budgets and propagation tools (about 2.5 GB of download a release, about 1 GB kept)"),
    "ttn": ("The Things Network LoRaWAN gateways", "crowd", 168, "Gateways near the area (no key)"),
    "satnogs": ("SatNOGS satellite ground stations", "crowd", 720, "Ground stations and their antennas (no key)"),
    "wspr": ("WSPR stations (wspr.live)", "crowd", 24, "Stations heard or transmitting in the last 24 h (no key)"),
    "pskreporter": ("PSKReporter monitors", "crowd", 24, "Digital-mode monitors and stations heard in the last hour (no key)"),
    "meshtastic": ("Meshtastic mesh radios (meshmap.net)", "crowd", 24, "Mesh radios that share their position (no key; a 4 MB list)"),
    "tiles": ("Map tiles + terrain for mission areas", "reference", 720, "The three USGS base maps (satellite, topo and terrain relief, to zoom 16) and terrain for each mission area, kept for use with no signal (about 0.8 GB an area; tiles already kept aren't fetched again)"),
    "das_prospects": ("DAS prospect lists (schools, colleges, hospitals, malls, arenas, hotels, high-rises and more)", "reference", 720, "Buildings that often need emergency responder radio coverage, with phones, websites and emails where published: NCES schools, IPEDS colleges, CMS hospitals (US government, public domain); malls, stadiums and arenas, hotels, venues, casinos, airports, transit, government buildings, warehouses and parking garages from Overture Maps places (CDLA-Permissive-2.0 / Apache-2.0 / CC0); high-rises around each mission area from Overture buildings (ODbL)"),
    "part_prices": ("DAS part prices (price list links, Mouser, Digi-Key)", "reference", 168, "Each supplier's price list re-read from its link, and the online prices of the parts on open requests for quote (Mouser and Digi-Key, with your keys)"),
    "part_crawl": ("Supplier prices from their websites (Talley, Tessco)", "reference", 1, "Talley's and Tessco's public product pages, read slowly at night in each one's own quiet hours (01:30 to 05:00 its time, at most 500 pages, robots.txt honoured, stopped by the first refusal); prices kept with their dates under \"<supplier> (website)\"; the parts on your jobs first. Omnyra's own copy only (partcrawl.py)"),
    "helium": ("Helium IoT hotspots", "crowd", 168, "Active LoRaWAN hotspots (no key; reads the whole network, about 190 MB a pass)"),
    "usfa_fd": ("USFA fire department registry (DAS AHJ guess)", "reference", 720, "27,117 fire departments and 8,092 stations with addresses, phones and websites, for a DAS job's AHJ guess (US government; about 12 MB; frozen since June 2026)"),
    "permits": ("Building permits and certificates of occupancy", "reference", 168, "New buildings, additions, major alterations and certificates of occupancy from city and county open data, for the Trigger in DAS › Prospects. Only rows since the last pull; each dataset has its own switch, on by default only where its terms are clearly open; limited to the states above"),
}
# sources that run only once switched on by themselves, for their terms: Update all leaves them out while they're off, All on
# doesn't switch them on, and Run now or the desk's Done won't run them off (review 11/10: Update all asked the public
# Overpass server for every mission tile with osm_towers never switched on)
SWITCH_ONLY = {"osm_towers"}
def switch_all(cfg, on, held=()):
    """All on / All off in a saved update.sources: All on never switches on a SWITCH_ONLY source (All off does switch it off).
    held: sources whose switch stays as saved (11/29: the personal-only ones, pressed by a login whose build leaves them out,
    since the copy's own jobs still go by that switch)."""
    for sid in SOURCES:
        if sid in held:
            continue
        if sid not in SWITCH_ONLY or not on:
            cfg.setdefault(sid, {})["enabled"] = bool(on)
    return cfg


DEFAULT_ENABLED = {"permits", "usfa_fd", "part_prices", "das_prospects", "spectrum", "uls:cell", "uls:LMpriv", "uls:LMcomm", "uls:LMbcast", "uls:paging", "uls:coast", "asr", "bcast", "nwr", "faa", "sigwiki",
                   "ttn", "satnogs", "wspr", "pskreporter", "psap", "grantee", "fss", "meshtastic", "uls_daily", "fcc_rules", "fcc_boosters"}
# psap: placed at town centres from the place list the licence import builds; uls_daily: the day's changes go over the
# weekly licences and towers, so after either rebuild in the same batch
AFTER_ULS = {"psap", "uls_daily"}
WEEKLY_UNDER_DAILY = "asr"  # the towers' weekly rebuild (towers.py): the daily tower changes go over it
LINKS = ("wifi", "ethernet", "cellular")
LINK_NAMES = {"wifi": "Wi-Fi", "ethernet": "Ethernet", "cellular": "cellular / phone tether"}
# what each source needs, costs and allows, and the open / crowd sources DAStastic doesn't use (checked 2026-10-28)
CATALOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference", "data_sources.json")


def catalog():
    try:
        with open(CATALOG_FILE, encoding="utf-8") as fh:
            return json.load(fh)["sources"]
    except (OSError, ValueError, KeyError):
        return []


# ---------------------------------------------------------------- connectivity

NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # powershell/netsh probes run without flashing a console


def _run(cmd, timeout=4):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=NO_WINDOW).stdout
    except Exception:
        return ""


def interface_info():
    """Best-effort: which interface carries the default route and what kind it is."""
    sysname = platform.system()
    iface, kind = None, "unknown"
    try:
        if sysname == "Linux":
            with open("/proc/net/route") as fh:
                for line in fh.readlines()[1:]:
                    p = line.split()
                    if p[1] == "00000000":
                        iface = p[0]
                        break
            if iface:
                if os.path.exists(f"/sys/class/net/{iface}/wireless") or iface.startswith(("wl", "wlan")):
                    kind = "wifi"
                elif iface.startswith(("wwan", "rmnet", "ppp", "usb", "enx")) or "wwan" in iface:
                    kind = "cellular"
                elif iface.startswith(("eth", "en", "eno", "ens", "enp")):
                    kind = "ethernet"
                elif iface.startswith(("tun", "tap", "wg", "vpn")):
                    kind = "vpn"
        elif sysname == "Darwin":
            out = _run(["route", "-n", "get", "default"])
            m = re.search(r"interface:\s*(\S+)", out)
            iface = m.group(1) if m else None
            ports = _run(["networksetup", "-listallhardwareports"])
            for block in ports.split("\n\n"):
                if iface and f"Device: {iface}" in block:
                    if "Wi-Fi" in block or "AirPort" in block:
                        kind = "wifi"
                    elif "iPhone" in block or "Bluetooth PAN" in block or "USB" in block and "LAN" not in block:
                        kind = "cellular"
                    else:
                        kind = "ethernet"
        elif sysname == "Windows":
            # Adapter on the default route. A phone tethered over USB reports as wired (Remote NDIS),
            # so the description decides, not the media type.
            route = _run(["powershell", "-NoProfile", "-Command",
                          "$r = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | "
                          "Sort-Object RouteMetric, InterfaceMetric | Select-Object -First 1; "
                          "if ($r) { $a = Get-NetAdapter -InterfaceIndex $r.InterfaceIndex; "
                          "$a.Name + '|' + $a.InterfaceDescription + '|' + $a.NdisPhysicalMedium }"], timeout=10)
            name, desc, medium = (route.strip().split("|") + ["", "", ""])[:3]
            desc = desc.lower()
            out = _run(["netsh", "wlan", "show", "interfaces"])
            if name and (medium == "8" or re.search(r"remote ndis|rndis|mobile|iphone|android|tether|wwan|broadband|cellular", desc)):
                iface, kind = name, "cellular"
            elif name and medium != "9" and not re.search(r"wi-?fi|wireless|802\.11|wlan", desc):
                iface, kind = name, "ethernet"
            elif re.search(r"State\s*:\s*connected", out, re.I):
                kind = "wifi"
                m = re.search(r"SSID\s*:\s*(.+)", out)
                iface = (m.group(1).strip() if m else "Wi-Fi")
            else:
                mb = _run(["netsh", "mbn", "show", "interfaces"])
                kind = "cellular" if re.search(r"State\s*:\s*connected", mb, re.I) else "ethernet"
    except Exception:
        pass
    return {"interface": iface, "kind": kind, "os": sysname}


def check_online(timeout=5):
    t0 = time.time()
    try:
        req = urllib.request.Request("https://data.fcc.gov/", method="HEAD", headers={"User-Agent": "RF-Recon"})
        urllib.request.urlopen(req, timeout=timeout)
        return True, round((time.time() - t0) * 1000)
    except urllib.error.HTTPError:
        return True, round((time.time() - t0) * 1000)  # reachable, just not happy with HEAD
    except Exception:
        try:
            socket.create_connection(("1.1.1.1", 443), timeout=timeout).close()
            return True, round((time.time() - t0) * 1000)
        except Exception:
            return False, None


def remote_modified(url):
    return uls_import.last_modified(url)  # a one-byte GET by DAStastic's own downloader; a refusal is None, never curl


# ---------------------------------------------------------------- updater

import dlstop  # noqa: E402  Stop all downloads (one switch for the app)


class Updater:
    def __init__(self, db_path, crowd_path, get_setting, set_setting, active_area):
        self.db, self.crowd = db_path, crowd_path
        self.get, self.set = get_setting, set_setting
        self.active_area = active_area  # () -> list of (lat, lon, radius_mi, state)
        self.status = {sid: {"state": "idle", "message": "", "last_checked": None, "last_updated": None,
                             "rows": None, "remote": None} for sid in SOURCES}
        self.net = {"online": None, "latency_ms": None, "checked": None, **interface_info()}
        self.client_hint = {}  # what the browser reports (e.g. Network Information API)
        self.lock = threading.Lock()
        self.running = set()
        self._net_checking = False
        self._load()
        if self.get("update.stopped", ""):  # stopped before a restart stays stopped
            dlstop.stop()

    # persisted status
    def _load(self):
        saved = self.get("update.status", {}) or {}
        for sid, st in saved.items():
            if sid in self.status:
                self.status[sid].update({k: v for k, v in st.items() if k not in ("state", "was_running")})
                msg = self.status[sid].get("message") or ""
                # a restart killed this job, and its last progress line would sit beside an idle source for good, reading as
                # work under way (11/4: six licence rows said "Building search table..." over data from 11/2). The ending
                # catches lines saved before was_running existed.
                if st.get("was_running") or msg.endswith(("...", "…")):
                    last = msg.rstrip(".… ")
                    self.status[sid]["message"] = ("Stopped by a restart before it finished" + (f" (last step: {last})" if last else "")
                                                   + ". Run it again.")

    def _save(self):
        """Keep the status across restarts. Best effort: while a rebuild holds the database's write lock this can fail,
        and on 11/2 that failure escaped a job's error handler and stopped the server's whole update queue."""
        try:
            self.set("update.status", {sid: {**{k: v for k, v in st.items() if k != "state"}, "was_running": st.get("state") == "running"}
                                       for sid, st in self.status.items()})
        except sqlite3.Error:
            pass  # the in-memory status is current; the next save writes it

    def config(self):
        cfg = self.get("update.sources", {}) or {}
        out = {}
        for sid, (label, kind, hours, desc) in SOURCES.items():
            c = cfg.get(sid, {})
            out[sid] = {"label": label, "kind": kind, "description": desc,
                        "enabled": build.allowed(sid) and c.get("enabled", sid in DEFAULT_ENABLED),
                        "interval_h": c.get("interval_h", hours)}
            if "datasets" in c:  # the permit datasets' own switches (permits.py)
                out[sid]["datasets"] = c["datasets"]
            if not build.allowed(sid):
                out[sid]["personal_only"] = build.PERSONAL_ONLY[sid]
        return out

    def update_all_ids(self):
        """Update all: every source, selected or not, except one that runs only once switched on (SWITCH_ONLY) while it's off."""
        return [sid for sid, c in self.config().items() if sid not in SWITCH_ONLY or c["enabled"]]

    def _states(self):
        return [s for s in re.split(r"[,\s]+", (self.get("update.states", "") or "").upper()) if s]

    def links(self):
        """The connections updates may use: any of wifi, ethernet, cellular (a phone tether counts as cellular).
        Before 10/28 this was one switch, "only on Wi-Fi / Ethernet"."""
        got = self.get("update.links")
        if isinstance(got, list):
            return [k for k in LINKS if k in got] or ["wifi", "ethernet"]
        return ["wifi", "ethernet"] if self.get("update.wifi_only", True) else list(LINKS)

    def link_allowed(self):
        kind = self.link_kind()
        return (kind if kind in LINKS else "ethernet") in self.links()  # a VPN or an unknown adapter counts as wired

    def refresh_net(self):
        online, ms = check_online()
        self.net.update(online=online, latency_ms=ms, checked=time.strftime("%Y-%m-%d %H:%M:%S"), **interface_info())
        return self.net

    def refresh_net_if_stale(self):
        """Re-check in the background once the last check is old: 15 s while offline, 2 min while online.
        Without this a brief dropout left the card on Offline until the next 10-minute tick (or for good
        with --no-auto)."""
        last = self.net.get("checked")
        age = time.time() - time.mktime(time.strptime(last, "%Y-%m-%d %H:%M:%S")) if last else 1e9
        if self._net_checking or age < (120 if self.net.get("online") else 15):
            return
        self._net_checking = True

        def run():
            try:
                self.refresh_net()
            finally:
                self._net_checking = False
        threading.Thread(target=run, daemon=True).start()

    def link_kind(self):
        hint = (self.client_hint.get("type") or "").lower()
        if hint in ("cellular", "wifi", "ethernet"):
            return hint
        return self.net.get("kind", "unknown")

    def data_dates(self):
        """When each source's data was built, from the databases themselves, so data loaded outside the updater
        (the first import, a hand run) doesn't show as 'never'."""
        out = {}
        try:
            con = sqlite3.connect(self.db, timeout=5)
            meta = dict(con.execute("SELECT k, v FROM meta").fetchall())
            con.close()
            loaded = meta.get("sources") or ""
            out = {sid: meta.get("built_at") for sid in SOURCES if sid.startswith("uls:") and f"l_{sid[4:]}.zip" in loaded}
            out.update(asr=meta.get("towers_built_at"), bcast=meta.get("bcast_built_at"), nwr=meta.get("nwr_built_at"),
                       faa=meta.get("faa_built_at"), psap=meta.get("psap_built_at"),
                       fss=meta.get("fss_built_at"), mw_pending=meta.get("mw_pending_built_at"), fcc_boosters=meta.get("boosters_built_at"),
                       uls_daily=(meta.get("uls_daily_at") or "")[:16] or None)
            con = sqlite3.connect(self.crowd, timeout=5)
            out["sigwiki"] = con.execute("SELECT MAX(fetched_at) FROM sigwiki").fetchone()[0]
            con.close()
        except sqlite3.Error:
            pass
        try:  # Artemis: the release unpacked on this PC, by hand or by the updater
            import artemis
            st = artemis.status()
            if st.get("installed"):
                out["artemis"] = f"release v{st['version']} ({st['date']})"
        except (sqlite3.Error, OSError):
            pass
        return {k: v for k, v in out.items() if v}

    def snapshot(self):
        built = self.data_dates()
        cat = catalog()
        by = {sid: c for c in cat for sid in c.get("updater", [])}
        creds = self.get("creds", {}) or {}
        auto, link = bool(self.get("update.auto", False)), self.link_kind()
        src = {}
        for sid, c in self.config().items():
            s = dict(c, **self.status[sid], running=sid in self.running)
            if not s.get("last_updated") and built.get(sid):
                s.update(last_updated=built[sid], message=s.get("message") or "loaded outside the updater")
            a = by.get(sid, {})
            need = a.get("keys") or []
            s["access"] = {k: a.get(k) for k in ("name", "key", "cost", "terms", "signup", "where_key", "url")}
            s["access"].update(needs_key=bool(need), key_saved=bool(need) and all(creds.get(k) for k in need))
            s["why"] = self._why(s, a, need, creds, auto, link)
            if sid == "permits":  # each dataset with its switch, terms and last pull (permits.py)
                import permits
                s["datasets"] = permits.datasets_view(c.get("datasets"), self._states(), uls_import.DATA_DIR)
            src[sid] = s
        return {"auto": auto, "links": self.links(), "wifi_only": "cellular" not in self.links(),
                "net": self.net, "client_hint": self.client_hint, "link": link, "sources": src,
                "catalog": [c for c in cat if not c.get("updater")], "archive": bool(self.get("update.archive", False)),
                "stopped": self.get("update.stopped", "") or None}

    def archive(self, path):
        """Each week's FCC files kept in fcc-archive/ when update.archive is on (the server, Cody 11/2)."""
        if self.get("update.archive", False):
            uls_import.archive(path, log=lambda m: self._mark([], message=m))

    def _why(self, s, a, need, creds, auto, link):
        """Why a source isn't downloading right now, in a sentence; empty when nothing is in its way."""
        if s["running"]:
            return "Downloading now."
        if s.get("personal_only"):
            return "Not in this build: " + s["personal_only"]
        if not s["enabled"]:
            return "Off: switch it on to download it."
        if need and not all(creds.get(k) for k in need):
            return f"Not downloading: no {a.get('name', 'API')} key saved. Get one (link above), then paste it under Your API keys."
        if s.get("state") == "error":
            return f"Last try failed: {s.get('message', '')}"
        if s["kind"] == "crowd" and not self.active_area():
            return "Waiting for an area: crowd data downloads for the active mission's area (or use Fetch for the pin)."
        if self.net.get("online") is False:
            return "Offline: it downloads when the connection is back."
        if not self.link_allowed():
            return (f"Waiting for {' or '.join(LINK_NAMES[k] for k in self.links())}: updates are set to skip "
                    f"{LINK_NAMES.get(link, 'this connection')}, which this PC is on now (Automatic updates, Update over).")
        if not auto:
            return "Automatic updates are off: press Run now, or switch them on."
        return ""

    RETRY_H = 2  # a source whose last run failed tries again after this, however long its interval
    HEAVY = ("bdc", "bdc_extra", "mw_pending", "tiles")  # the night-window rebuilds besides the licences

    def is_heavy(self, sid):
        return sid.startswith("uls:") or sid == WEEKLY_UNDER_DAILY or sid in self.HEAVY

    def heavy(self):
        """Heavy mode: a rebuild is running that holds uls.db's write lock or most of the disk for hours (the licences, the
        towers' weekly load, carrier coverage, pending microwave, map tiles), or the licensee name index the licence job
        builds after it (finder.build_index). Anything else that writes uls.db meanwhile waits 60 s and fails."""
        import finder
        with self.lock:
            if any(self.is_heavy(i) for i in self.running):
                return True
        return finder.INDEX.get("state") == "building"

    def _weekly_built(self):
        """What uls_daily's changes go over: the licences' and the towers' weekly loads (ulsdaily.weekly_marker)."""
        import ulsdaily
        try:
            con = sqlite3.connect(self.db, timeout=5)
            try:
                got = dict(con.execute("SELECT k, v FROM meta WHERE k IN ('built_at', 'towers_built_at')").fetchall())
            finally:
                con.close()
        except sqlite3.Error:
            return None
        return ulsdaily.weekly_marker(got.get("built_at"), got.get("towers_built_at")) if got else None

    def _loaded_asof(self, services):
        """{service: the FCC's own date (UTC) of the full l_<service>.zip loaded here}, as the daily changes read it
        (ulsdaily.weekly_asof); a service not loaded here is left out."""
        import ulsdaily
        try:
            con = sqlite3.connect(self.db, timeout=5)
            try:
                m = dict(con.execute("SELECT k, v FROM meta").fetchall())
                have = set(filter(None, (m.get("sources") or "").split(",")))
                got = {svc: ulsdaily.weekly_asof(con, svc, uls_import.DATA_DIR, m) for svc in services if f"l_{svc}.zip" in have}
            finally:
                con.close()
        except sqlite3.Error:
            return {}
        return {k: v for k, v in got.items() if v}

    def _due(self, sid, c):
        last = self.status[sid].get("last_checked")
        if not last:
            return True
        if sid == "uls_daily" and self.status[sid].get("weekly") and self._weekly_built() not in (None, self.status[sid]["weekly"]):
            return True  # the weekly licences were rebuilt since: the daily changes newer than them go back on now
        try:
            t = time.mktime(time.strptime(last, "%Y-%m-%d %H:%M"))
        except ValueError:
            return True
        hours = min(float(c["interval_h"]), self.RETRY_H) if self.status[sid].get("failed") else float(c["interval_h"])
        return time.time() - t >= hours * 3600

    # Stop all downloads / Resume downloads (Data & updates): the downloads running stop at their next megabyte,
    # the batch starts nothing new, and nothing starts again (automatic updates included) until resumed
    def stop_all(self):
        dlstop.stop()
        self.set("update.stopped", time.strftime("%Y-%m-%d %H:%M"))
        with self.lock:
            running = sorted(self.running)
        for sid in running:
            self.status[sid]["message"] = "stopping…"
        return running

    def resume_all(self):
        dlstop.resume()
        self.set("update.stopped", "")

    def run_sources(self, ids, force=False):
        """Run several sources in parallel (background). Returns ids started."""
        if dlstop.stopped():
            return []
        ids = [i for i in ids if i in SOURCES and i not in self.running and build.allowed(i)]
        if not ids:
            return []
        with self.lock:
            self.running.update(ids)
        threading.Thread(target=self._run_batch, args=(ids, force), daemon=True).start()
        return ids

    def _run_batch(self, ids, force):
        uls_ids = [i for i in ids if i.startswith("uls:")]
        later = [i for i in ids if i in AFTER_ULS] if (uls_ids or WEEKLY_UNDER_DAILY in ids) else []
        others = [i for i in ids if not i.startswith("uls:") and i not in later]
        jobs = ([("uls", uls_ids)] if uls_ids else []) + [(i, [i]) for i in others]
        try:
            with ThreadPoolExecutor(max_workers=4) as ex:
                for f in [ex.submit(self._run_job, j[0], j[1], force) for j in jobs]:
                    try:
                        f.result()
                    except Exception:
                        pass  # one job's failure never stops the others (its own status says what went wrong)
            for i in later:  # these need the town list the licence import builds (a new copy has none until then)
                self._run_job(i, [i], force)
        finally:  # nothing stays "running" after the batch ends (11/2: 911 centres showed running for good)
            with self.lock:
                self.running.difference_update(ids)

    def _mark(self, ids, **kw):
        if kw.get("state") in ("error", "ok", "skipped"):
            kw["failed"] = kw["state"] == "error"  # kept across restarts (state isn't saved): _due retries sooner
        for i in ids:
            self.status[i].update(kw)
        # a progress line alone stays in memory, where the page reads it (snapshot). Saved, it opened a second connection to
        # uls.db that waited app.py's 60 s busy timeout for the write lock the licence rebuild itself holds, then failed: at
        # every 50,000 rows of the search table, about 4 h of the server's rebuild (11/17). A state, a date or a count is saved.
        if set(kw) - {"message"}:
            self._save()

    def _run_job(self, job, ids, force):
        now = lambda: time.strftime("%Y-%m-%d %H:%M")
        if dlstop.stopped():  # stopped while this one waited its turn in the batch
            self._mark(ids, state="skipped", message="not run: downloads are stopped")
            return
        if job in SWITCH_ONLY and not (self.config().get(job) or {}).get("enabled"):  # Update all, Run now and the desk's Done alike
            self._mark(ids, state="skipped", message="off: it runs only once switched on in Data & updates (its terms)")
            return
        self._mark(ids, state="running", message="starting…")
        try:
            if job == "uls":
                # ULS services are rebuilt together into one search table
                services = [i.split(":", 1)[1] for i, c in self.config().items() if i.startswith("uls:") and c["enabled"]]
                services = sorted(set(services) | {i.split(":", 1)[1] for i in ids})
                stale = set(services) if force else set()
                newer = {}
                for svc in services:
                    rm = remote_modified(uls_import.BASE_URL.format(svc))
                    sid = "uls:" + svc
                    # an unreadable date means "check" (it used to read as "unchanged", which left the data at its
                    # first import for good); a saved copy downloaded after the FCC's file date is current, so a
                    # first auto-update doesn't pull ~530 MB it already has
                    local = os.path.join(uls_import.DATA_DIR, f"l_{svc}.zip")
                    have = time.strftime("%Y-%m-%d %H:%M", time.gmtime(os.path.getmtime(local))) if os.path.exists(local) else None
                    if rm is None or (rm != self.status.get(sid, {}).get("remote") and not (have and have >= rm)):
                        newer[svc] = rm
                    elif sid in self.status:
                        self.status[sid]["remote"] = rm
                # Cody 11/28: the full files are a monthly resync (uls_import.RESYNC_DAYS). A newer FCC file counts only once
                # the one loaded here is 28 days older than it (the daily changes keep the licences current between); then
                # every newer one goes on together, so the services stay in step. Run now (force) rebuilds whatever the age
                loaded = {} if force else self._loaded_asof(newer)
                if force or any(uls_import.resync_due(rm, loaded.get(svc)) for svc, rm in newer.items()):
                    stale |= set(newer)
                    for svc, rm in newer.items():  # noted as seen only when it goes on: one held back counts again next check
                        if "uls:" + svc in self.status:
                            self.status["uls:" + svc]["remote"] = rm
                if not stale and all(self.status[i].get("last_updated") or self.data_dates().get(i) for i in ids):
                    held = sorted(loaded.get(svc) or "" for svc in newer)
                    self._mark(ids, state="ok", last_checked=now(), message="already current" if not newer else
                               f"the FCC's newer full files wait for the monthly resync, due {uls_import.RESYNC_DAYS} days after "
                               f"the ones loaded here (FCC files of {held[0][:10]}); the daily changes keep them current until then")
                    return
                # a source switched off keeps what it loaded: the table is rebuilt whole, so leaving its saved copy out dropped its data
                # (add only, Cody 11/5). Off means it isn't checked or downloaded, not that it's thrown away
                kept = sorted(svc for svc in (i.split(":", 1)[1] for i in SOURCES if i.startswith("uls:")) if svc not in services
                              and os.path.exists(os.path.join(uls_import.DATA_DIR, f"l_{svc}.zip")))
                paths = []
                for svc in services + kept:  # download only what changed; reuse the saved copy of the rest
                    self._mark(["uls:" + svc] if "uls:" + svc in self.status else [], message="downloading…" if svc in stale else "using saved copy…")
                    p = uls_import.download(svc, svc in stale, lambda m, end="\n": None)
                    if p:
                        paths.append(p)
                        if svc in stale:
                            self.archive(p)
                    else:
                        raise RuntimeError(f"could not download l_{svc}.zip from the FCC")
                self._mark(ids, message="rebuilding database…")
                states = [s for s in (self.get("update.states", "") or "").split(",") if s]
                # each step's progress shows in its status line (it said only "rebuilding database…" for hours on the server)
                n = uls_import.run_import(self.db, paths, states, False,
                                          lambda m, end="\n": self._mark(ids, message=(m.strip() or "rebuilding database…")[:160]))
                self._mark(["uls:" + s for s in services if "uls:" + s in self.status], state="ok",
                           message=f"{n:,} rows", last_checked=now(), last_updated=now(), rows=n)
                import finder  # the licensee name index for Search is rebuilt for the new data
                finder.build_index(self.db)
                try:  # each DAS job's licences against the new data (daswatch.py): changes go to the job and the board
                    import daswatch
                    daswatch.run_all(self.db, log=lambda m: None)
                except Exception as e:
                    print(f"DAS licence watch after the FCC update: {type(e).__name__}: {str(e)[:200]}", flush=True)
            elif job == "uls_daily":  # the FCC's daily change files over the weekly licences (ulsdaily.py)
                import ulsdaily
                from datadesk import clean, fetchkit
                with self.lock:
                    rebuilding = sorted(i for i in self.running if i.startswith("uls:") or i == WEEKLY_UNDER_DAILY)
                if rebuilding:  # another batch is rebuilding the licences: the changes go on after it (next tick), not under it
                    self._mark(ids, state="idle", message="waiting for the weekly licence or tower rebuild to finish; the daily changes go on after it")
                    return
                try:
                    r = ulsdaily.run(self.db, uls_import.DATA_DIR, log=lambda m: self._mark(ids, message=str(m)[:200]), force=force)
                except fetchkit.Refused as e:  # stops here; the Data desk files it for a person. Never tried another way
                    raise RuntimeError(clean.scrub_text(f"{e} (HTTP {e.status or 'page'}): stopped, not tried another way")) from e
                if r.get("skipped"):
                    self._mark(ids, state="skipped", message=r["skipped"], last_checked=now())
                    return
                self._mark(ids, state="ok", message=r["message"], last_checked=now(), last_updated=now(), rows=r["rows"], weekly=r["weekly"])
            elif job == "fcc_rules":  # the FCC rules watch (fccrules.py): new filings in the DAS dockets, by the ECFS API
                import fccrules
                key = (self.get("creds", {}) or {}).get("api_data_gov_key")
                if not key:
                    raise RuntimeError("add your api.data.gov key (free) on Data & updates, Keys")
                r = fccrules.run(self.db, key)
                self._mark(ids, state="ok", message=r["message"], last_checked=now(), last_updated=now(), rows=r["rows"])
            elif job == "asr":
                import towers
                rm = remote_modified(towers.URL)
                local = os.path.join(uls_import.DATA_DIR, "r_tower.zip")
                have = time.strftime("%Y-%m-%d %H:%M", time.gmtime(os.path.getmtime(local))) if os.path.exists(local) else None
                current = rm and (rm == self.status["asr"].get("remote") or (have and have >= rm))
                if not force and current and (self.status["asr"].get("last_updated") or self.data_dates().get("asr")):
                    self._mark(ids, state="ok", message="already current", last_checked=now(), remote=rm)
                    return
                states = [s for s in (self.get("update.states", "") or "").split(",") if s]
                n = towers.run(self.db, refresh=True, states=states, log=lambda m, end="\n": None)
                self.archive(os.path.join(uls_import.DATA_DIR, "r_tower.zip"))
                self._mark(ids, state="ok", message=f"{n:,} towers", last_checked=now(), last_updated=now(),
                           rows=n, remote=rm)
            elif job == "bcast":
                import broadcast
                notes = []
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = broadcast.run(con, uls_import.DATA_DIR, fetch=True, log=notes.append)
                finally:
                    con.close()
                refused = [x for x in notes if "not downloaded" in x]
                self._mark(ids, state="ok", last_checked=now(), last_updated=now(), rows=n,
                           message=f"{n:,} stations" + (" (FCC refused the download: used the saved lists)" if refused else ""))
            elif job == "faa":
                import faa
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = faa.run(con, uls_import.DATA_DIR, fetch=True, log=lambda m, end="\n": None)
                finally:
                    con.close()
                self._mark(ids, state="ok", message=f"{n:,} frequencies", last_checked=now(), last_updated=now(), rows=n)
            elif job == "nwr":
                import noaa
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = noaa.run(con, uls_import.DATA_DIR, fetch=True, log=lambda m, end="\n": None)
                finally:
                    con.close()
                self._mark(ids, state="ok", message=f"{n:,} transmitters", last_checked=now(), last_updated=now(), rows=n)
            elif job == "grantee":  # every FCC grantee code and its company (fccid.py)
                import fccid
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = fccid.import_grantees(con, log=lambda m: self._mark(ids, message=m))
                    src = fccid.grantee_source(con)
                finally:
                    con.close()
                msg = (f"{n:,} grantee codes: the FCC's own list of {src['at']}"
                       + (" (from the DAStastic site)" if src["file"] == "the RF Recon site" else ", imported here")
                       if src["source"] == "fcc-download" else f"{n:,} grantee codes (FCC open data, last updated March 2021)")
                self._mark(ids, state="ok", message=msg, last_checked=now(), last_updated=now(), rows=n)
            elif job == "bdc":  # carrier coverage hexagons for the carrier-coverage states (bdc.py)
                import bdc
                states = [s for s in re.split(r"[,\s]+", self.get("bdc.states", "") or "") if s]
                r = bdc.run(uls_import.DATA_DIR, self.get("creds", {}) or {}, states, log=lambda m: self._mark(ids, message=m))
                self._mark(ids, state="ok", message=f"{r['hexagons']:,} hexagons for {', '.join(r['states'])} (release {r['as_of']})",
                           last_checked=now(), last_updated=now(), rows=r["hexagons"])
            elif job == "psap":  # the FCC's 911 call centre registry, placed at town centres
                import psap
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = psap.run(con)
                finally:
                    con.close()
                self._mark(ids, state="ok", message=f"{n:,} call centres (FCC rows of {psap.SOURCE_DATE})", last_checked=now(), last_updated=now(), rows=n)
            elif job == "spectrum":  # which carrier holds which block in each market (spectrum.py)
                import spectrum
                r = spectrum.refresh(uls_import.DATA_DIR, log=lambda m: self._mark(ids, message=str(m).strip()[:200]))
                self._mark(ids, state="ok", message=f"{r['licences']:,} licence lines in {r['markets']:,} markets", last_checked=now(), last_updated=now(), rows=r["licences"])
            elif job == "mw_pending":  # microwave links filed, not yet granted (mw_pending.py)
                import mw_pending
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = mw_pending.run(con, log=lambda m: self._mark(ids, message=m.strip()))
                finally:
                    con.close()
                self.archive(os.path.join(uls_import.DATA_DIR, "a_micro.zip"))  # a week already archived is skipped
                self._mark(ids, state="ok", message=f"{n:,} pending links", last_checked=now(), last_updated=now(), rows=n)
            elif job == "fss":  # the FCC's protected C-band earth stations (fss.py)
                import fss
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    n = fss.run(con)
                finally:
                    con.close()
                self._mark(ids, state="ok", message=f"{n:,} earth stations", last_checked=now(), last_updated=now(), rows=n)
            elif job == "fcc_boosters":  # Class B signal boosters registered with the FCC (boosters.py): only when the FCC's list changed
                import boosters
                con = sqlite3.connect(self.db, timeout=60)
                try:
                    r = boosters.run(con, force=force, log=lambda m: self._mark(ids, message=str(m)[:200]))
                finally:
                    con.close()
                if r.get("unchanged"):
                    self._mark(ids, state="ok", message=f"already current: {r['rows']:,} registrations, the FCC's data as of {r['as_of']}", last_checked=now())
                else:
                    self._mark(ids, state="ok", last_checked=now(), last_updated=now(), rows=r["rows"],
                               message=f"{r['rows']:,} registrations, the FCC's data as of {r['as_of']}"
                                       + (f"; {r['quarantined']} set aside (no position in the US, or no registration number)" if r["quarantined"] else ""))
            elif job == "bdc_extra":  # the rest of the FCC Broadband Data Collection that helps RF work (bdc_extra.py)
                import bdc_extra
                r = bdc_extra.run(uls_import.DATA_DIR, self.get("creds", {}) or {}, log=lambda m: self._mark(ids, message=m))
                self._mark(ids, state="ok", last_checked=now(), last_updated=now(), rows=r["checks"] + r["fixed_wireless_cells"] + r["link_budgets"],
                           message=f"release {r['release']}: {r['checks']:,} coverage checks, {r['fixed_wireless_cells']:,} fixed wireless cells, "
                                   f"{r['link_budgets']:,} link budget lines, {r['providers']:,} providers")
            elif job == "artemis":  # waterfalls and audio for the Signal ID Wiki signals (artemis.py)
                import artemis
                st = artemis.fetch(log=lambda m: self._mark(ids, message=m))
                self._mark(ids, state="ok", message=f"{st['signals']:,} signals, release v{st['version']} ({st['date']})",
                           last_checked=now(), last_updated=now(), rows=st["signals"])
            elif job == "das_prospects":  # the public building lists the DAS Prospects view searches (prospects.py)
                import prospects
                from datadesk import persons
                started = persons.now()
                r = prospects.refresh(uls_import.DATA_DIR, log=lambda m: self._mark(ids, message=str(m)[:200]))
                refused = sorted(r.get("refused") or {})
                answer = prospects.refused_text(r["refused"][refused[0]]) if refused else ""
                # a refusal (both CMS lists) files the Data desk's Needs a person task on this copy's own database, where Data
                # & updates reads it, and this run re-tests one marked done (prospects.desk_refusals); the lists keep their rows.
                # A locked database (a rebuild holding it) doesn't fail the lists' run: the task waits for the next one
                unfiled = ""
                try:
                    dc = sqlite3.connect(self.db, timeout=60)
                    dc.row_factory = sqlite3.Row
                    try:
                        prospects.desk_refusals(dc, r, started)
                    finally:
                        dc.close()
                except sqlite3.Error as e:
                    unfiled = f" (Needs a person not written this run: {str(e)[:80]})"
                r.pop("refused", None)
                bad = sorted(s for s in (r.pop("errors", None) or {}) if s not in refused)
                n = sum(v for v in r.values() if isinstance(v, int))
                for a in self.active_area() or []:  # high-rises (75 ft / 7 floors and up) around each mission area
                    try:
                        n += prospects.highrises(uls_import.DATA_DIR, a[0], a[1], min(10, a[2] or 10),
                                                 log=lambda m: self._mark(ids, message=str(m)[:200]))
                    except Exception as e:
                        bad.append(f"high-rises ({str(e)[:80]})")
                self._mark(ids, state="error" if (bad or refused) and not n else "ok", last_checked=now(), last_updated=now(), rows=n,
                           message=f"{n:,} buildings"
                                   + (f"; {answer}, so {' and '.join(refused)} kept their last rows (Needs a person){unfiled}" if refused else "")
                                   + (f"; failed: {', '.join(bad)}" if bad else ""))
            elif job == "permits":  # building permits and COs for the DAS Prospects trigger (permits.py)
                import permits
                todo = permits.enabled(self.config()["permits"].get("datasets"), self._states())
                if not todo:
                    self._mark(ids, state="skipped", message="no permit dataset switched on for the states set", last_checked=now())
                    return
                r = permits.refresh(uls_import.DATA_DIR, todo, log=lambda m: self._mark(ids, message=str(m)[:200]))
                bad = r.pop("errors", None) or {}
                n = sum(v for v in r.values() if isinstance(v, int))
                try:  # the areas people watch: new permits there land as leads on Needs you (leads.py). It sends nothing, and a failure here isn't the pull's
                    import leads
                    got = leads.after_refresh(self.db, uls_import.DATA_DIR, self.config()["permits"].get("datasets"), self._states())
                    said = f"; {got['new']} new lead{'' if got['new'] == 1 else 's'} on Needs you" if got["new"] else ""
                except Exception as e:  # noqa: BLE001
                    said = f"; the prospect watch didn't run: {str(e)[:120]}"
                self._mark(ids, state="error" if bad and not n else "ok", last_checked=now(), last_updated=now(), rows=n,
                           message=f"{n:,} permits from {len(todo) - len(bad)} of {len(todo)} datasets"
                                   + (f"; failed: {', '.join(sorted(bad))}" if bad else "") + said)
            elif job == "usfa_fd":  # fire departments for a DAS job's AHJ guess (ahj.py)
                import ahj
                r = ahj.refresh(uls_import.DATA_DIR, log=lambda m: self._mark(ids, message=str(m)[:200]))
                self._mark(ids, state="ok", last_checked=now(), last_updated=now(), rows=r["departments"],
                           message=f"{r['departments']:,} departments, {r['stations']:,} stations")
            elif job == "part_prices":  # DAS part prices: price list links and online prices on open requests (das.py, prices.py)
                import das as dasmod
                con = sqlite3.connect(self.db, timeout=60)
                con.row_factory = sqlite3.Row
                try:
                    dasmod.migrate(con)
                    lists = dasmod.refresh_price_lists(con)
                    creds = self.get("creds", {}) or {}
                    open_q = [r["id"] for r in con.execute("SELECT id FROM das_rfq WHERE status='open' AND created_at >= datetime('now','-60 days')")]
                    online = [dasmod.online_quotes(con, rid, creds)["online"] for rid in open_q] if open_q else []
                finally:
                    con.close()
                srcs = sorted({x for o in online for x in o["keys"]})
                self._mark(ids, state="ok", last_checked=now(), last_updated=now(), rows=len(lists) + len(open_q),
                           message=f"{len(lists)} price list link{'s' if len(lists) != 1 else ''} re-read; {len(open_q)} open request{'s' if len(open_q) != 1 else ''}"
                                   + (f" priced online ({', '.join(srcs)})" if srcs else " (no Mouser or Digi-Key key saved)"))
            elif job == "part_crawl":  # suppliers' product pages at night (partcrawl.py): starts each site's reader in its window, returns at once
                import das as dasmod
                import partcrawl

                def connect():
                    c = sqlite3.connect(self.db, timeout=60)
                    c.row_factory = sqlite3.Row
                    dasmod.migrate(c)
                    return c
                r = partcrawl.start_due(connect, uls_import.DATA_DIR, dasmod, log=lambda m: self._mark(ids, message=str(m)[:200]))
                self._mark(ids, state="ok", last_checked=now(), last_updated=now(),
                           message=r.get("note") or ("reading " + ", ".join(r["started"]) if r["started"] else "waiting: " + "; ".join(r["waiting"])))
            elif job == "tiles":  # base maps and terrain kept for each mission area (tilecache.py)
                import tilecache
                areas = self.active_area()
                if not areas:
                    self._mark(ids, state="skipped", message="no active mission area", last_checked=now())
                    return
                c = tilecache.prefetch([(a[0], a[1], a[2]) for a in areas], log=lambda m: self._mark(ids, message=m))
                self._mark(ids, state="ok" if not c["missed"] else "error", last_checked=now(), last_updated=now(), rows=c["new"] + c["kept"],
                           message=f"{c['new'] + c['kept']:,} tiles kept for {len(areas)} area(s) ({c['new']:,} new)"
                                   + (f"; {c['none']:,} have no USGS tile (open sea or a map's gap)" if c.get("none") else "")
                                   + (f"; {c['missed']:,} didn't download (tried again next run)" if c["missed"] else ""))
            elif job == "sigwiki":  # reference catalog, not tied to an area
                import connectors
                import sigwiki
                con = connectors.open_db(self.crowd)
                try:
                    n = sigwiki.fetch(con, log=lambda m, end="\n": None)
                finally:
                    con.close()
                self._mark(ids, state="ok", message=f"{n:,} signals", last_checked=now(), last_updated=now(), rows=n)
            elif job == "opencellid_us":  # the whole country, not an area (cells.load_country)
                import cells
                import connectors
                key = (self.get("creds", {}) or {}).get("opencellid_key")
                if not key:
                    raise RuntimeError("add your OpenCelliD key in Settings")
                con = connectors.open_db(self.crowd)
                try:
                    # OpenCelliD serves each file twice a day: a retry asks only for the ones that didn't come
                    got = cells.loaded_since(con, 20)
                    todo = [m for m in cells.US_MCCS if m not in got]
                    r = cells.load_country(con, key, uls_import.DATA_DIR, mccs=todo, log=lambda m: self._mark(ids, message=m[:160])) if todo else \
                        {"kept": 0, "read": 0, "files": [], "missing": []}
                finally:
                    con.close()
                if not r["files"] and not got:
                    raise RuntimeError("no country file came: " + "; ".join(r["missing"])[:260])
                short = [m for m in cells.COUNTRY_MCCS if m not in set(r["files"]) | got]
                if short:  # without 310 and 311 it isn't the country file (cells.country_file): tried again in 2 h, not 30 days (review 11/10)
                    raise RuntimeError(f"MCC {' and '.join(short)} didn't come, so this isn't the whole country file yet (tried again soon; "
                                       f"the files that came are kept): " + "; ".join(r["missing"])[:200])
                self._mark(ids, state="ok", last_checked=now(), last_updated=now(), rows=r["kept"],
                           message=(f"{r['kept']:,} cells from MCC {', '.join(r['files'])}" if r["files"] else "the country file came in today already")
                           + (f"; not got: {'; '.join(r['missing'])}"[:200] if r["missing"] else ""))
            else:
                import connectors
                creds = self.get("creds", {}) or {}
                areas = self.active_area()
                if not areas:
                    self._mark(ids, state="skipped", message="no active mission area", last_checked=now())
                    return
                con = connectors.open_db(self.crowd)
                total, queued, held = 0, 0, []
                for lat, lon, radius, state in areas:
                    if job == "wigle":
                        if not (creds.get("wigle_name") and creds.get("wigle_token")):
                            raise RuntimeError("add your WiGLE API name and token in Settings")
                        try:
                            total += connectors.fetch_wigle(con, lat, lon, radius, creds["wigle_name"], creds["wigle_token"],
                                                            kinds=("network", "bluetooth", "cell"))
                        except Exception as e:  # WiGLE refuses the server's address: the PC fetcher brings it (crowdpull.py)
                            import crowdpull
                            if not crowdpull.refused(e):
                                raise
                            crowdpull.enqueue(con, "wigle", lat, lon, radius, ("network", "bluetooth", "cell"), "scheduled")
                            queued += 1
                    elif job == "opencellid":
                        if not creds.get("opencellid_key"):
                            raise RuntimeError("add your OpenCelliD key in Settings")
                        total += connectors.fetch_opencellid(con, lat, lon, radius, creds["opencellid_key"])
                    elif job == "repeaterbook":
                        if not creds.get("repeaterbook_token"):
                            raise RuntimeError("no RepeaterBook token: Your API keys doesn't take one (RepeaterBook's policy discourages tools that mix sources)")
                        total += connectors.fetch_repeaterbook(con, lat, lon, radius, creds["repeaterbook_token"], state)
                    elif job == "osm_towers":  # OpenStreetMap's towers for the tower report (osmtowers.py): a kept tile isn't asked again
                        import osmtowers
                        main = sqlite3.connect(self.db, timeout=30)
                        main.row_factory = sqlite3.Row
                        try:
                            srv, why = osmtowers.configured_server(main)  # https to a public host, plain text or JSON (review 11/10)
                            if why:
                                raise RuntimeError(f"{why}: nothing was asked")
                            r = osmtowers.fetch_area(con, lat, lon, radius, con=main, server=srv)  # main: a refusal files its person task
                        finally:
                            main.close()
                        total += r["rows"]
                        if r["held"]:
                            held.append(r)
                            break  # a refusal, a busy server or the day's 100: no more areas this run (the kept tiles stand in)
                    else:  # the no-key open sources; an area fetched recently is skipped (-1), not downloaded again
                        import opensources
                        total += max(0, opensources.fetch(con, job, lat, lon, radius, force=force))
                con.close()
                if held:  # a run that stopped part-way isn't done: an error the desk can see (a refusal: a person task), tried again in
                    # 2 h for the tiles still missing (kept ones aren't asked again). It was "ok" for 90 days with 5 of 6 tiles never fetched (review 11/10)
                    raise RuntimeError(f"{total:,} points, then {held[0]['stopped']}; the rest is asked again in {self.RETRY_H} h")
                self._mark(ids, state="ok", message=f"{total:,} points for {len(areas)} area(s)" + (
                    f"; {queued} area(s) queued for the PC fetcher (WiGLE won't answer the server)" if queued else "") + (
                    f"; {held[0]['stopped']}" if held else ""), last_checked=now(), last_updated=now(), rows=total)
        except dlstop.Stopped:  # Stop all downloads: not a failure, so no quicker retry (state skipped)
            self._mark(ids, state="skipped", message=f"stopped by you {now()}: the data you had is kept", last_checked=now())
        except Exception as e:
            self._mark(ids, state="error", message=str(e)[:300], last_checked=now())
        finally:
            with self.lock:
                self.running.difference_update(ids)

    def tick(self):
        """Called periodically: run every enabled, due source if allowed."""
        self.refresh_net()
        if not self.get("update.auto", False) or not self.net.get("online") or dlstop.stopped():
            return
        if not self.link_allowed():
            for sid, c in self.config().items():
                if c["enabled"]:
                    self.status[sid]["message"] = "waiting for " + " or ".join(LINK_NAMES[k] for k in self.links())
            return
        due = [sid for sid, c in self.config().items() if c["enabled"] and self._due(sid, c)]
        # the 24/7 server (RF_RECON_HEAVY_HOURS="2-5", its local time): the heavy rebuilds (FCC licences, carrier
        # coverage) start only in that window, when no one is saving; the rest run whenever they're due
        win = os.environ.get("RF_RECON_HEAVY_HOURS", "")
        if re.fullmatch(r"\d{1,2}-\d{1,2}", win):
            a, b = (int(x) for x in win.split("-"))
            if not (a <= time.localtime().tm_hour < b):
                for sid in [s for s in due if s.startswith("uls:") or s in ("bdc", "bdc_extra", "mw_pending", "tiles")]:
                    due.remove(sid)
                    if self.status[sid].get("state") != "running":  # one already running (Run now) keeps its progress line
                        self.status[sid]["message"] = f"due: runs in the night window ({a}:00 to {b}:00)"
        if self.heavy():  # heavy mode: nothing new starts beside a rebuild; what's due starts at the first tick after it
            for sid in due:
                if sid not in self.running:
                    self.status[sid]["message"] = "due: waits for the rebuild running now"
            return
        big = [s for s in due if self.is_heavy(s)]
        if big:  # a rebuild starts alone (the licences' services together, with what goes on after them), the rest next tick
            first = [s for s in big if s.startswith("uls:")] or big[:1]
            due = first + ([s for s in due if s in AFTER_ULS] if first[0].startswith("uls:") or first[0] == WEEKLY_UNDER_DAILY else [])
        self.run_sources(due)

    def start(self, every_s=600):
        def loop():
            time.sleep(5)
            while True:
                try:
                    self.tick()
                except Exception:
                    pass
                time.sleep(every_s)
        threading.Thread(target=loop, daemon=True).start()
