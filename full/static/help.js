"use strict";
/* DAStastic — Help window: "?" in the header, or press ? / F1. Opens on the section for the tab you're on. */

// DAStastic for Android (android/, built outside this repo): served by the 24/7 server; the public web version leaves it out
const RF_APK = (/github\.io$/.test(location.hostname) || location.protocol === "file:" ? "https://44-207-142-90.sslip.io/" : "") + "static/android/rf-recon-android.apk";
const HELP = [
  ["start", "Quick start", `
    <p><b>New to this?</b> The <i>Start</i> tab takes one job from an address to the AHJ package, a question at a time. It's the same job the DAS tab shows, and every other tab stays where it is.</p>
    <ol><li><b>Pick a place.</b> Type an address, town or county in the Pin box and choose a suggestion, paste a Google Maps link,
      type <span class="mono">lat, lon</span>, use ◎ GPS, or press <b>📍 Move pin</b> on the map and click where it goes. Set the radius.</li>
    <li><b>Show what's here.</b> Everything licensed, every tower and every survey point inside the circle loads, nearest first.</li>
    <li><b>Narrow it.</b> The filter rail beside the results (on a phone, the <i>Filters</i> bar): switch sources, signal types,
      bands, categories and station types off, or press <i>only</i>. Filters apply on the tabs that list the rows: the rail shows on those and leaves the others.</li>
    <li><b>Read it.</b> <i>Area report</i> is the one-page answer; <i>Spectrum</i> and <i>Analyzer</i> go deep.</li>
    <li><b>Go there.</b> Make a mission, import what you collect, and the app tells you what's licensed, what's allowed and what's unexplained.</li></ol>
    <p>The address bar always holds the current view, a DAS job and its section or a Start job and its step too, so a bookmark, a copied link or a reload reopens exactly this, and Back walks back through them.</p>`],
  ["guides", "Guides", () => helpGuides()],
  ["search", "Searching", `
    <ul><li><b>Pin + radius</b>: address, place, county, coordinates or Maps link. Counties and towns resolve offline from the FCC data;
      street addresses need a connection (OpenStreetMap / Photon). Picking a county searches the whole county.</li>
    <li><b>County</b>: a state and county, exactly as the FCC records it.</li>
    <li><b>Nationwide</b>: licence search anywhere in the US by call sign, licensee, radio service or frequency (like the FCC ULS licence search).</li>
    <li><b>Search</b> box: licensee, call sign, city or address text. <b>Freq from / to</b>: MHz.</li>
    <li><b>FCC fields</b> (the licence search): presets (aviation, public safety, business, marine, paging, broadcast auxiliary), radio service
      codes, technology, emission designator, grant and expiry dates.</li>
    <li><b>Fixed sites only</b> hides mobile and area licences that have no transmitter location.</li></ul>`],
  ["filters", "Filters (the rail)", `
    <ul><li>The <b>filter rail</b> sits left of the results on Map, Area report, Analyzer, Dashboard, Topology, Site profile, Agencies and
      Spectrum: the tabs it changes. The other tabs don't use it, so it isn't there. On a wide screen it stays in view as you scroll;
      <b>‹</b> (or <b>L</b>) folds it to a strip that says how many filters are on, and it stays folded until you open it. From 700 to
      1,099 px wide the strip opens the rail over the results (Esc or a press outside closes it). On a phone, the <b>Filters</b> bar
      under the tabs opens it from the bottom at about 60% of the screen, so the map and list stay in view above; drag its handle up for
      more, and <b>Show N items</b> closes it.</li>
    <li>At the top: the count (items, frequencies and the radius they're within), <b>⇩ Export</b> (CSV, KML, ATAK package, ⎙ Prep sheet),
      <b>📡 Push to ATAK</b>, <b>Clear</b> (back to the defaults: the mission's sources, every value on), and a pill for each change
      (<i>Signal: only DMR</i>); press a pill to undo just that one.</li>
    <li><b>Sections</b>: Sources (licensed and registered, crowd and networks, your own; sources with nothing here fold into
      <i>+ n with nothing here</i>, which opens so you can switch them on before a search), Signal type, Band, Category and Station
      type. Press a section's name to fold or open it (remembered). Its head says what's changed (<i>1 off</i>, <i>only 1/6</i>,
      <i>2 hidden</i>) and its box switches the whole section: all on, or with everything on, all off.</li>
    <li><b>Rows</b>: the box in the map's colour is on (ticked) or off (an outline, the name faded); the number is how many items have
      it with the other filters on, and it stays when the row is off. Everything starts on: untick what you don't want.
      <b>only</b> (or <b>Alt + click</b>) shows that one alone; press it again for what was on before. A value a new search brings
      comes in on, and <i>only</i> holds through a pin move.</li>
    <li>The <b>Filter list</b> box finds a filter by name: sections with a match open, the rest say <i>0 matches</i>.</li>
    <li>Keys: <b>L</b> the rail (the sheet on a phone), <b>/</b> the filter box, <b>↑ / ↓</b> move through the rows, <b>Space</b> on / off,
      <b>O</b> only, <b>A</b> all on in that section, <b>← / →</b> fold / open it, <b>Esc</b> leave the rail.</li>
    <li>The filters are in the address bar too, so a reload or a copied link keeps them.</li></ul>`],
  ["map", "Map", `
    <ul><li>Every result as a dot, sized by how many entries share the site; towers outlined. Click a dot for what's there, then <i>Details</i>.</li>
    <li>The pin moves only when you ask: press <b>📍 Move pin</b> (top left), then click where it goes, or right-click the map (a long press on a touch screen) and pick <b>Move pin here</b>. A plain click leaves it where it is. Rings mark distance. <b>List</b> / <b>Table</b> switches the side list.</li>
    <li><b>Markers</b> mark a spot and leave the pin where it is, on every map with Draw:
      <ul><li>Right-click the map (a long press on a touch screen) and pick <b>＋ Marker here</b>.</li>
      <li>Press <b>＋ Marker</b> (top left), then click where it goes. Shift-click to drop several. Esc or the button again stops.</li>
      <li>Type an address, a place or lat, lon in the Pin box and press <b>＋ Mark</b> at the box's right end (or Shift+Enter). It says where the marker went; <b>Zoom to</b> shows it.</li>
      <li>Press <b>Mark it</b> on anything shown beside the map: the marker takes its name.</li></ul>
      Click a marker to name it, add a note, change its colour, copy where it is, open Street View, <b>Move</b> it, <b>Delete</b> it (Undo for a few seconds) or <b>Search here</b>, the one button there that moves the pin.
      Markers stay with the open mission, the DAS job or this copy, and are listed and exported (KML, GeoJSON) with the drawings (Draw, the pen button).
      A view-only login sees them but can't add or change them. In DAStastic lite: tap the map, then <b>＋ Marker here</b>; <b>⚑</b> lists them, nearest first, and exports KML.</li>
    <li><b>Zoom bar</b> at the top right of every map (the layers button is top left): − and +, and 🔒, mouse-wheel zoom on or off for every map. It is locked whenever DAStastic opens, so the wheel scrolls the page; <b>hold the left mouse button (or Ctrl) and scroll</b> to zoom anyway. Click 🔒 to let the wheel zoom until DAStastic is opened again. Pinch still zooms.</li>
    <li><b>Layers</b> (top left of the map): Street, USGS satellite / topo / terrain relief, Esri hi-res satellite (a copy sold to others and DAStastic lite show the USGS maps only and open on Topo);
      overlays for county and state lines, microwave backhaul links (FCC), live ships (AIS: the personal build only) and live NEXRAD weather radar.
      USGS maps and county lines you view are kept by the copy serving the page (this PC, or the server), and a mission area's USGS maps are kept ahead
      (to zoom 16). The web version and DAStastic lite keep the USGS map tiles you view in that browser; county lines aren't kept there.
      Street and Esri are for use with signal only (their terms): with no signal the map shows USGS Topo, and goes back to your map when signal returns.
      USGS satellite + labels is gone: USGS retires that map on November 16, 2026, and a saved choice of it opens USGS satellite. A
      "DAStastic - Satellite + labels (USGS)" map source exported to ATAK, WinTAK or iTAK stops working then: delete it there. In DAStastic lite,
      save the map around the pin again for places you'll work with no signal.</li>
    <li><b>Boundaries</b> (in Layers): <i>State</i>, <i>County</i> and <i>City / town</i> lines, each on its own, or <i>All boundaries</i> for the three, from the Census Bureau's 1:500,000 boundary files (2025; cities, towns, villages, boroughs and census-designated places). They draw under every other layer and never take a click; counties load for the states in view from zoom 7, cities and towns from zoom 9. State and county names show where they fit; city and town names only on the satellite and relief maps, since the others name them already. In DAStastic lite they're under Layers and filters, and the web version and lite keep the ones you've seen for use with no signal.</li>
    <li><b>Heatmap</b>: <i>Predicted with terrain</i> (Okumura-Hata, suburban, from the 60 strongest licensed transmitters, with the hills counted for
      the 25 strongest where terrain is kept), <i>Predicted from licences</i> (free space: best case), <i>Measured</i> (your captures and WiGLE),
      <i>Carrier coverage</i> (the FCC Broadband Map, by carrier and technology) or <i>Density</i>.
      ⇩ exports it as KMZ (Google Earth, ATAK) and GeoTIFF (QGIS, ArcGIS).</li></ul>`],
  ["report", "Area report", `
    <ul><li>One page for a pin and radius: a summary sentence, counts, every band with its range, licensees and technology mix,
      predicted coverage by band, technologies, and every licensed frequency by band.</li>
    <li><b>Coverage by band</b>: pick a band chip; <i>Show where the band is at least</i> sets the level drawn. It's Okumura-Hata (suburban, handheld
      at 1.5 m) from the band's 60 strongest licensed transmitters, with the hills counted for the 25 strongest where terrain is kept.</li>
    <li><b>Signals not on the FCC licence list</b>: every capture and crowd point, checked against licences within 40 mi and against bands where
      transmitting is allowed without a site licence. What's left is <b>Unlisted</b>, with what it could be from the Signal ID Wiki (personal build).
      Each row has a <b>claim</b> (Confirmed, Probably true, Possibly true, Doubtful, Improbable, Can't judge: how many independent origins agree),
      the source's <b>grade</b> A to F (✓ when earned from its track record) and a <b>single source</b> tag when only one origin says it.</li>
    <li><b>Licensed, not heard</b>: licences loud enough here that your captures should have heard them, in bands they covered.
      <b>Carrier coverage vs your captures</b>: where a capture decoded cell IDs, the FCC map's claimed carriers against what was heard.
      <b>Track record</b>: how each source held up against your captures, pooled across missions.</li>
    <li>⎙ <b>Print report</b> prints the report as shown (the buttons and pickers left off).</li></ul>`],
  ["analyzer", "Analyzer", `
    <ul><li>A Wireshark-style record list: display filters such as <span class="mono">type == "DMR" && dbm &gt; -80</span>,
      <span class="mono">freq &gt;= 450 && freq &lt; 470</span>, <span class="mono">licensee contains "county"</span>, or a preset.
      <span class="mono">type</span> and <span class="mono">time</span> read what the Type and Time columns show.</li>
    <li><b>Alt + click</b> a source, type, frequency, ident or band cell to keep only that value; <b>Alt + Shift + click</b> drops it.
      A plain click or tap offers <i>Keep only this</i> and <i>Drop this</i> as buttons.</li>
    <li><b>Columns</b> turns columns on and off; <b>Order</b> sorts by time, distance, frequency or level (↑ / ↓ reverses); <b>Rows</b> sets how many show.</li>
    <li>↑ / ↓ move through records; the field tree and raw panes show everything about the selected one. Statistics: hierarchy, endpoints, IO graph.</li></ul>`],
  ["dashboard", "Dashboard", `<ul><li>Counts, a map and charts (signal types, sources, bands, categories, levels, distances, activity over time).
    A bar or slice in Signal types, Sources, Bands or Categories filters every tab by it (a Sources bar shows that source alone; the same bar again
    puts the layers back). A Top names bar shows its whole name; the histograms don't filter.</li></ul>`],
  ["topology", "Topology", `
    <ul><li><b>Logical</b>: licensee → licence → frequencies, repeater output → input. <b>Physical</b>: sites and towers where they are.
      <b>Co-channel</b>: frequencies shared by several licensees or sites (possible interference).</li>
    <li>Drag to pan. <b>Ctrl + wheel</b> or pinch zooms; the plain wheel scrolls the page. −, +, Fit, 1:1 and ⛶ full screen are in the toolbar.</li>
    <li><b>Find</b> jumps to a node and lights up its links. <b>Layout</b> and <b>Up to … nodes</b> change how much is drawn and how.</li></ul>`],
  ["profile", "Site profile", `<ul><li>A dossier of the area: counts, the mission's watch-list frequencies checked against everything,
    signal types, categories and the nearest sites. With filters on, the counts and lists follow them; Watch checks every result.</li>
    <li>⎙ <b>Prep sheet</b> (the filter rail's <i>Export</i>) prints the frequency checklist for the field: every frequency in the results with a <i>Heard?</i> box.</li></ul>`],
  ["agencies", "Agencies", `<ul><li>RadioReference-style: category → licensee → frequencies, with input frequencies, tones and your labels.
    Add alpha tags, tones and descriptions in any record's detail window, or import a RadioReference-style CSV in Data &amp; updates.</li></ul>`],
  ["spectrum", "Spectrum", `
    <ul><li>Every frequency in the results at its exact position; zoomed in, each signal is drawn at its real channel width.</li>
    <li><b>Range</b>: type From / To, pick a preset, use − + ◀ ▶, <b>drag</b> across the plot to zoom into it, <b>Ctrl + wheel</b> to zoom at the cursor,
      <b>Shift + drag</b> to pan. The strip underneath is the whole result: click or drag it to move the window.</li>
    <li><b>Scale</b>: Auto switches to a log axis when the range runs from HF to microwave. <b>Height</b>: entries, strongest predicted dBm or measured dBm.</li>
    <li><b>Band plan</b> strip above the plot: the allocations, named where a band is over 50 px wide. <b>Known signals</b> (Signal ID Wiki,
      personal build): hover the strip for what's on that frequency. <b>Channel widths</b> draws each licence at its emission's width.</li>
    <li><b>Markers</b>: click the plot (it snaps to a nearby signal) or type a frequency. Each shows the distance from M1, what's on it and what it could be;
      name it, centre on it, or add it to the mission's watch list.</li></ul>`],
  ["mission", "Mission", `
    <ul><li>A mission holds an area, targets (signal types, bands, watch-list frequencies), default layers and collection settings.
      Change anything during the mission: every change is logged with the time.</li>
    <li><b>Import field captures</b>: WiGLE / Kismet CSV, GPX tracks, rtl_power / hackrf_sweep, analyzer CSV (with lat / lon, or just time and
      readings), KML / KMZ. Import a timed GPS track first (GPX, KML with gx:Track, or a WiGLE file); later files without coordinates are
      placed from it by time, within the mission's track match (30 s by default). A KML line (LineString) has no times, so it can't place them.
      <i>Place un-positioned points at the mission pin</i> places the rest there. A file nothing can place is refused, with the reason.</li>
    <li><b>Receiver</b> beside the import: the instrument's model, whether it was calibrated, and when. A calibrated instrument's levels grade A,
      an uncalibrated one's C (relative only); ✎ on a capture sets it later.</li>
    <li><b>Field log</b>: a quick reading at your GPS position or the pin. With <i>Auto-identify</i> it's checked against the nearest active
      licence on the frequency (within ±6.25 kHz, in a 40 mi box), then the band plan and the Signal ID Wiki (personal build); with a Type
      chosen, the licence check is skipped.</li>
    <li>Below the mission: <b>Find a signal</b>, <b>Compare with another survey</b>, and <b>Replay</b> / <b>When heard</b> / <b>Lines of bearing</b>
      (sections of their own in this help).</li></ul>`],
  ["find", "Search (Ctrl+K)", `
    <ul><li>One box over everything DAStastic holds: places, licences (call sign, licensee or a frequency such as <span class="mono">851.7125</span>),
      towers (owner or ASR number), 911 call centres, broadcast, aviation and NOAA stations, microwave links, FCC equipment makers, your labels and
      talk groups, survey and crowd points, missions, DAS jobs and the DAS research. <b>Ctrl+K</b> (⌘K) opens it from anywhere.</li>
    <li>The buttons under the box limit it to one kind. A frequency finds every licence, broadcast, FAA and NOAA station on it, under
      <i>Licences &amp; frequencies</i> or <i>Broadcast, aviation, NOAA</i> alike.</li>
    <li>A place and kind words (<span class="mono">Charlotte fire</span>, <span class="mono">Arlington schools</span>) list the licences around
      that place by category: a city's fire radios are often licensed to the city.</li>
    <li>Results are grouped, nearest to the pin first, each with a way to go there. Licensee names are indexed once after each FCC
      update (about a minute); until then call signs and frequencies work. Personal-only sources (WiGLE, RepeaterBook and the others under Data credits and this build) are in the personal build only: on Omnyra's own copies, logins ticked Omnyra team get them (the Signal ID Wiki and Artemis only if they're admin too), and every other login, admins included, gets the sold build.</li></ul>`],
  ["cells", "Cell sites", `
    <ul><li>The cells around the pin from OpenCelliD, your own captures and, in the personal build, WiGLE; grouped into sites
      (one LTE eNB, 5G gNB or UMTS RNC each) with their global cell IDs and sectors.</li>
    <li>Each site is matched to the nearest FCC-registered tower (ASR) within 1 km: its owner, height and the licensees on it.
      A sector's direction is an estimate, from the tower toward the cell's crowd position.</li>
    <li><b>Operator</b>, <b>Technology</b> and the text box narrow the list; click a site for its sectors, estimated coverage and tower.</li>
    <li><b>By tower</b> lists the towers the tower engine places (the Towers tab's), each with every carrier's sites on it: an FCC-registered
      tower, a carrier's licence site, a mapped mast, or <b>○</b> an estimate where the crowd's cells match no structure, with how far off
      it may be. Topology's tower table is the same. There the count line, <b>Find</b> and the site a row opens all go by those towers;
      Operator and Technology are applied before the nearest 500 are kept, and the towers stop at 20 mi from the pin.</li>
    <li>Where the engine says fresh cells are due here, OpenCelliD is asked for them by itself, once (never for a view-only login, nor a
      copy with no OpenCelliD key).</li>
    <li>Carrier coverage at the pin (FCC Broadband Map) and the speed checks and fixed wireless offered there show above, where loaded.</li>
    <li><b>Import an OpenCelliD download</b> (a free account's country file, 310 to 316 for the US) keeps the cells in the states set in Data &amp; updates.</li></ul>`],
  ["towers", "Towers", `
    <ul><li>Type an address in the box and pick it, or press <b>◎ GPS</b> beside it for where you stand ("Your location"): the report
      runs by itself (the tab has no other search fields; on a phone it comes straight on screen). AT&amp;T, Verizon and T-Mobile, each with a verdict (in reach, marginal, far: no off-air BDA, or not known yet
      where this copy's crowd cells don't reach) and its 3 closest towers. Every verdict says a roof reading decides.</li>
    <li>The map shows towers only: <b>■</b> registered with the FCC, <b>▲</b> mapped in OpenStreetMap (Omnyra's own copy only), <b>◆</b> a carrier's
      licensed site, <b>○</b> estimated from crowd cells, with a bubble for how far off it may be. Grey: no carrier known there.
      The credit line under the scale bar names the licences; <b>Credits</b> shows them in full.</li>
    <li>Click a tower for its tiles; the map stays where it is (<b>Zoom to</b> moves it). A tower outside every carrier's 3 closest is
      looked up when clicked. <b>⚙ Tiles</b> picks and orders the tiles, which also sets the printed report's columns and the CSV's first
      columns. Tap a band for its downlink MHz and licensed block. Bearings are from true north; the distance tile and the printed report
      give the magnetic one for a compass too.</li>
    <li>An <b>eNB or gNB number</b> in the box ("eNB 812442", "gNB 1234567", or a bare 6 or 7 digits; 5 digits is a ZIP) finds that site in
      this copy's crowd data for the carrier picked, or all three: the tower it's on, how far and which way from the pin, and whether it's one of
      the report's 3 closest (picked out on the map, which stays where it is), with Run the report here, Street View and a CellMapper link.</li>
    <li><b>✔ Set where it really is</b> (admin and team logins): an estimate with no registered structure near it says so, since a rooftop or a
      short pole under 200 ft (away from airports) needn't be registered with the FCC. Open the tower, press ✔ Set where it really is (under
      More on any other tower), click where the real structure is on the map (on a tower's mark it goes at that tower; Esc cancels; the map stays
      where it is), then give its type (rooftop for an estimate), the building or site's name, its height and a note, and Save. It's kept on
      this copy for everyone on it, with who and when and every change: the tower shows as <b>✔ confirmed on site</b> in the estimate's
      place, with High confidence, in the report, the print and CSV, a DAS job's tower block (its ✓ and ✗ stay with it), Cell sites and the
      eNB lookup. ✎ Change and Remove (with Undo) are on it; a view-only login sees it but can't change it.</li>
    <li>Under a tower's tiles: Street View, Google Maps and ⎙ Tower report (print or save as PDF, with a map and what to check on site:
      each channel with its PCIs, and old cells apart, "check it's still on the air"); <b>More</b> has 🎯 Hunt (Find a signal), ☆ Save
      (with the open DAS job or mission, where the map's ✎ Draw lists it), CSV, 🔗 a link that opens this report, ⚙ Tiles and All towers.
      On a phone the results sheet can be dragged, or tapped (half, peek, full); ✕ closes it and <b>Summary</b> brings it back.</li>
    <li><b>Show crowd readings</b> adds the OpenCelliD and survey points: where phones were, not towers. Off unless Data &amp; updates says otherwise.</li>
    <li>When the report says a top-up is due, <b>Top up this area</b> asks OpenCelliD for fresh cells here (a view-only login can't).</li>
    <li>With a survey on the map (<a href="#" data-help="survey">Survey map</a>), each tower's tiles end with <b>Seen on site</b> and the printed report has a <i>Site survey</i> section.</li>
    <li>A DAS job's <b>Pre-survey</b> and its <b>Discovery report</b> show the same 3 closest per carrier at the job's pin, with each
      carrier's verdict. On the Pre-survey a top-up runs by itself where one is due, <b>⎙ Tower report</b> prints the report with the
      job's address, and <b>✓ Seen</b> / <b>✗ Not seen</b> on each tower keeps what the site visit found on the job (and in that print).
      A mark stays with its tower when the tower's estimate moves with new crowd data; one whose tower isn't in today's answer is listed apart.</li></ul>`],
  ["survey", "Survey map (drive and walk surveys)", `
    <p>A drive or walk survey painted on the map as coloured squares, the same colours as the walk test: <b>▦ Survey</b> beside the ruler and ✎ Draw,
      on the Towers tab's map and the Map tab's. Runs are kept with the open DAS job, else the open mission, else this copy. The map never moves by itself:
      only <b>Zoom to</b> (a square's) and <b>Zoom to run</b> move it.</p>
    <ul><li><b>What the colours mean.</b> Each square is the median of the serving readings in it, judged against its pass line: <b>red</b> weak,
      <b>amber</b> on the line, <b>green</b> good, with a hard step at the line, so a failing square is never amber. The line is the open DAS job's
      cellular target, else Common: RSRP −95 dBm below 3.3 GHz, −100 dBm from 3.3 GHz (C-band, CBRS), SINR 5 dB. RSRQ has no line, so its colours run
      from the run's lowest to its highest. <b>Hatched</b>: below the line. <b>Faint</b>: fewer than 3 moments of measurement, so indicative only.
      With several carriers on, a square shows its <b>weakest</b> carrier, the one a DAS would have to fix; a carrier the device measures all along
      with nothing heard in a square makes it a dead spot (hatched red). <i>Not measured by this run</i> names a required carrier the run never measured:
      no pass, no fail. <b>Best server</b> colours each square by the site most of its readings came from.</li>
    <li><b>The legend</b> (bottom right; ▸ opens the rest on a phone): Show RSRP, RSRQ, SINR or Best server; Carrier, Band and Tech chips (on the Towers tab
      its AT&amp;T, Verizon and T-Mobile chips filter the squares too); the square size (25 m from zoom 17, 50 m at 15–16, 100 m at 13–14, 200 m further
      out, or one you pick); Zoom to run; and the readings shown as ⇩ CSV (imports back), KML or KMZ (Google Earth, ATAK). ✕ hides the squares.</li>
    <li><b>Click a square</b> for what's in it, per carrier and band: readings, median, best and worst RSRP, RSRQ and SINR, PCIs, the serving sites (and the
      tower each is on, on the Towers tab), the time and the device. <b>⇩ Readings CSV</b> saves that square's readings; <b>Only this site</b> shows only
      its best server's readings on the map (<i>Show all sites</i> brings the rest back).</li>
    <li><b>Import a file</b> (▦ Survey › ⇪ Import a file): every row is kept, with no cap; a file goes into one place once. Positions worse than 50 m and
      RSRP outside −156 to −31 dBm are left out and counted. After an import a note offers <b>Zoom to run</b>.
      <ul><li><b>G-NetTrack Pro</b> (Android): stop the log, then share or copy its text log (.txt or .csv) to this computer and import it as it is.</li>
      <li><b>PCTEL or another scanner</b>: export the drive as CSV or Excel (.xlsx) and import it. Columns are found by their names (time, latitude,
        longitude, RSRP, the carrier or MCC-MNC, EARFCN or NR-ARFCN, PCI, cell ID or eNB); a scanner's run is judged as measuring every carrier it reports.</li>
      <li><b>The template</b> (▦ Survey › ⇩ Template): the columns DAStastic writes, with four example readings; fill it from any other log. A CSV saved
        from the map imports back the same way.</li></ul></li>
    <li><b>Record</b> (DAStastic for Android 1.3 or newer, on the phone): ▦ Survey › <b>● Record</b>, drive or walk, then <b>■ Stop</b>. A reading
      every 2 seconds with GPS; the squares paint as you go. The status line shows the time, readings, serving cell, GPS accuracy, battery and uploads
      waiting. With no signal the readings wait on the phone and go up when the signal is back, in smaller pieces on a weak signal; one that
      couldn't go up by Stop is tried again every 30 seconds while DAStastic is open, and with the next Record, and the status line says so.
      Stop says on the map whether every reading reached the server (or only the run's end is still to be confirmed). A run the server won't keep (a view-only login, a job not shared, a run deleted) isn't tried again: ▦ Survey offers its readings
      as a CSV, or to discard them. The screen stays on, and it stops by itself at 15% battery unless the phone is charging (plan on a car charger:
      about 20–30% an hour); the map says when it did. On a phone Record folds the legend (▸ opens it). <b>Follow me</b> keeps your dot in view: on
      with Record on a phone, it pans only when the dot leaves the middle of the part of the map nothing covers (a results sheet, the status line,
      the legend), and never zooms; dragging or pinching the map, or a Zoom to, turns it off (the note offers it back). The phone
      records for one thing at a time: Record waits while the DAS walk test logs, and Start walk offers to stop a survey. On a computer, a
      view-only login and a copy that can't keep a run (the web version) the menu says why there's no Record.</li>
    <li><b>Seen on site</b> (Towers tab): a tower whose site a run's serving readings name (carrier, technology and eNB or gNB) says <i>Seen on site</i>,
      and <i>✓ Verified on site</i> from 3 moments on (a moment is a second the cell was measured in; a primary and its carrier-aggregation leg are
      two readings in one moment), with the date, who recorded it and the best RSRP; <b>Best RSRP here</b> is the best within 100 m of the site. A
      carrier the run never measured says <i>Not measured by this run</i>, and an ex-Sprint site is never matched. It follows a recording as it
      goes. The printed tower report adds a <i>Site survey</i> section, as the run and the site were when you pressed Print: the squares around the
      site (what they show and any chip that filters them), each tower seen or not, the bands and PCIs heard. A recording's Stop and an import also
      give the tower report its serving cells as heard on site (the readings, when, the best RSRP): never where a site or its tower is, and only for
      logins that can open the run's job. A site only the run heard is named under its carrier, not placed. The same readings count once: a log imported into two places, or a run's CSV imported back, isn't heard twice (readings that only partly overlap still are). Runs that ended before this version get theirs when DAStastic starts. The sample never does.</li>
    <li><b>Phone readings are indicative</b>: a phone isn't calibrated, so they never count toward a public-safety pass.</li>
    <li><b>Keep only what's within 2 mi of the site</b> (in the menu): readings further out are never stored for the next import or recording.
      Reports show squares, never the track.</li>
    <li><b>Sample survey (not a real site)</b>: made-up readings drawn where the map is, for a demo. Labelled SAMPLE, never saved, never listed with
      the real runs, and it never marks a tower seen.</li></ul>`],
  ["hunt", "Find a signal", `
    <ul><li>Mission › 🎯 <b>Find a signal</b>: walk toward a signal (a rogue booster, a stuck transmitter). Type what you're looking for (MHz) and how
      close a match counts (one channel up to 5 MHz; a rogue BDA rebroadcasts a whole band, so 1 MHz).</li>
    <li>At each stop: <b>📍 Use my location</b>, type the <b>level</b> you read off any receiver (72 means −72 dBm), and if you can, the
      <b>direction</b> it's strongest: the phone's compass, or a bearing typed in (magnetic off a hand compass, or true off a map).</li>
    <li><b>The steadiness gate</b>: a compass direction is saved only when the last half second of readings agree within 5° and the phone
      doesn't call its compass uncalibrated or rough (over ±20°). Save waits up to 4 s for that; if it doesn't settle, it says why
      (a figure 8 calibrates it) and offers <b>Save the level only</b>. The compass is turned to true north with NOAA's World Magnetic Model
      at your position; where it can't be (no position, or a date outside 2025-2030), the stop is saved as magnetic and says so.</li>
    <li>After each stop: where it probably is (from the levels, the directions, or both), how far and which way from you, ±how many metres,
      and warmer or colder than the stop before. <b>Put the pin there</b> moves the search pin to the best guess.</li>
    <li><b>Next stop</b>: after a few stops a purple ring on the map says where to stand next: round to another side of it so the levels pin it
      down, or off to the side of your lines so the directions cross wider. <b>The stop counter</b> counts toward 8 stops, then 10, and says
      how much tighter the next ones make the estimate.</li>
    <li>The estimate also uses the mission's imported readings on the frequency (counted apart from your stops); a sweep's levels are relative dB,
      so they never weigh in.</li></ul>`],
  ["replay", "Replay, When heard, Lines of bearing", `
    <ul><li>In an opened mission. <b>Replay</b>: the mission's readings on a map in time order, at 1 minute up to 6 hours a second, showing the
      last minute up to everything so far.</li>
    <li><b>When heard</b>: when signals are heard, by hour and weekday.</li>
    <li><b>Lines of bearing</b>: every reading with a direction (Find a signal stops, field log bearings, imported azimuth columns) drawn as a
      line, and where they cross.</li></ul>`],
  ["compare", "Compare with another survey", `
    <ul><li>In an opened mission: pick a <b>baseline</b> (another mission, the same place on another day) and how far a level must move to count as
      changed (3 to 15 dB). DAStastic lists what's <b>new</b> since the baseline, what's <b>gone</b>, and what <b>changed level</b>.</li>
    <li>Signals match by MAC or cell ID where there is one, else by 6.25 kHz channel and signal type.</li></ul>`],
  ["receivers", "Receivers and calibration", `
    <ul><li>Every capture can say what took it: the receiver's model, whether it was calibrated, and the calibration date (Mission › Import field
      captures, or ✎ on a capture).</li>
    <li>A calibrated instrument's levels grade A in the Area report's claims; an uncalibrated receiver's levels are relative only and grade C.</li>
    <li>For a phone in the DAS walk test, <b>Phone vs instrument</b> corrects the phone's readings against a calibrated instrument (Help › Android app).</li></ul>`],
  ["data", "Data &amp; updates", `
    <ul><li><b>Connection</b>: online / offline and the link type (a phone tether counts as cellular).</li>
    <li><b>Automatic updates</b>: one switch for all, which networks it may use (<i>All</i>, <i>Wi-Fi</i>, <i>Ethernet</i>, <i>Cellular / phone tether</i>), and per source: on / off, how often, Run now, last result. <b>■ Stop all downloads</b> stops every download at once (FCC licences, carrier coverage, prospect lists and the rest) and starts nothing again, automatic updates included, until <b>Resume downloads</b>; the data you had is kept.</li>
    <li><b>Ways in</b> (on Cody's PC, and on the server for the admin): every way people get DAStastic or its data (the 24/7 server, Cody's PC,
      DAStastic for Android, the remote link, the web version, DAStastic lite, field packs, the install kit, the Drive folder, exports, Push to ATAK),
      the version each runs, and which work with Cody's PC off. On the server, field packs and Push to ATAK are the admin's.</li>
    <li><b>DAS course: who has it</b> (wherever people sign in: the server, or Cody's PC with the remote link on): tick the accounts that have the course, and see each one's lessons, mastery,
      exams passed, current lesson and last use. They open it from the DAS tab; their progress saves to their sign-in.</li>
    <li><b>Server files</b> (on the server, for the admin): what the server keeps, with sizes and dates, and a copy of any job file, note, field pack
      or backup to download. Read only. App data lists sizes, and logins, keys and the sign-in secret never show.</li>
    <li><b>Data sources</b> are what DAStastic downloads; <b>Used live as you work</b> lists the maps, terrain, address search,
      building outlines, weather radar and live ships it reads as you go; <b>Other open and crowd sources</b> is the research: what else exists,
      what it costs and allows, and why it is or isn't in DAStastic.</li>
    <li><b>Your API keys</b> (WiGLE, OpenCelliD, aisstream, Mouser, Digi-Key, Shippo, FCC Broadband Map) are kept outside every database file:
      sealed for your Windows account on a PC, in a file only DAStastic's user reads on the server. No copy, kit or backup carries them.
      RepeaterBook's token isn't taken (its policy discourages tools that mix sources).</li>
    <li>Import your own map layer (CSV, KML, KMZ, GeoJSON) or RadioReference-style labels.</li></ul>`],
  ["notes", "Notes", `
    <ul><li>The <b>Note</b> button, bottom right on every screen (or the <b>N</b> key): a voice note, the screen recorded while you
      talk and point, a photo with a voice or written note, or just words. Each note keeps the time, the screen, the pin and the mission.</li>
    <li>On Cody's PC a note is a folder in <i>DAStastic › notes</i> in Drive (note.txt plus the recording or photo), so it opens there too.
      On the 24/7 server a note is kept on the server. From the PC's remote link a note goes to Cody's PC. In the web version and DAStastic lite
      it stays in that browser.</li>
    <li>To send one to Cody: <b>Share with Cody</b>, then <b>Send email now</b>. It's emailed from the page, numbered (report #1, #2 ...)
      with a short topic; the first time it asks for your send code, which is in the link Cody sent you. A note emailed once shows its report
      number in every browser, so it isn't sent twice.
      <b>Share another way</b> still opens the phone's share sheet.</li>
    <li>On a phone, record the screen with the phone's own screen recorder, then pick the video in <b>Record the screen</b>.</li></ul>`],
  ["mouse", "Mouse and keyboard", `
    <table><tbody>
    <tr><td><b>?</b> or <b>F1</b></td><td>This help, on the current tab's section</td></tr>
    <tr><td><b>N</b></td><td>Leave a note</td></tr>
    <tr><td><b>Ctrl + K</b> (⌘K)</td><td>Search, from anywhere</td></tr>
    <tr><td><b>L</b></td><td>Show or fold the filter rail (the Filters sheet on a phone)</td></tr>
    <tr><td><b>/</b></td><td>The filter rail's Filter list box</td></tr>
    <tr><td><b>↑ / ↓</b>, <b>Space</b>, <b>O</b>, <b>A</b>, <b>← / →</b>, <b>Esc</b></td><td>In the filter rail: move, on / off, only, all on in the section, fold / open the section, leave</td></tr>
    <tr><td><b>Enter</b> in the Pin box</td><td>Take the highlighted suggestion (↑ / ↓ to move), or search coordinates</td></tr>
    <tr><td><b>Ctrl + wheel</b></td><td>Zoom the spectrum or topology at the cursor (the plain wheel scrolls the page)</td></tr>
    <tr><td><b>Drag</b> / <b>Shift + drag</b></td><td>Spectrum: zoom into a range / pan</td></tr>
    <tr><td><b>↑ / ↓</b></td><td>Analyzer: previous / next record</td></tr>
    <tr><td><b>Esc</b></td><td>Close a window or the suggestions</td></tr>
    <tr><td><b>[</b> / <b>]</b></td><td>DAS: the previous / next floor (Design, Grid test, Screening)</td></tr>
    <tr><td><b>Ctrl + Z</b></td><td>DAS walk test: undo the last change</td></tr>
    <tr><td><b>Alt + click</b> / <b>Alt + Shift + click</b></td><td>Analyzer: keep only / drop a cell's value</td></tr>
    <tr><td colspan="2">On a DAS floor plan (Design, Antennas and coverage): see <i>Walls on floor plans</i> below.</td></tr></tbody></table>`],
  ["das", "DAS", () => helpDas()],
  ["walls", "Walls on floor plans", `
    <p>DAS › a job › Design › <i>Antennas and coverage</i>. Walls change the predicted coverage by their measured loss.</p>
    <ul><li><b>Draw walls</b> (<b>W</b>): drag along a wall, or click its start and then its end. The pointer snaps to drawn walls' ends,
      the plan's own line ends and crossings, onto a plan line, and square to the plan; the marker says which. A drag that runs along one
      plan line locks onto it (blue preview), ending on a double-line wall puts the wall on its centre. <b>Shift</b> while drawing: square
      to the plan. <b>Ctrl</b> held: no snap for that wall. <b>X</b> turns snap off and on.</li>
    <li><b>Snip</b> (<b>S</b>): drag a box; the walls inside the plan are found at once, all as the wall type picked. <b>Smart</b>
      (<b>Shift+S</b>): each wall gets its own type from what DAStastic knows: a word beside it on the plan (CMU, CONC, GYP, CURTAIN WALL),
      a stair, elevator or shaft box, glazing drawn as three thin lines, a hatched (block) or solid (concrete) fill and the wall's thickness,
      outside walls from the job's other floors, its construction and the building type.</li>
    <li><b>Lasso</b> (<b>L</b>, <b>Shift+L</b> Smart): draw any loop, a circle too; it closes where you started.</li>
    <li>What's found is shown dashed: green sure (0.75 or more), amber check it, grey probably not a wall. Hover one for how sure and why.
      <b>Enter</b> adds the sure ones, <b>Shift+Enter</b> all, <b>Esc</b> discards; click one to leave it out; <b>M</b> or <b>1</b>-<b>9</b>
      over one changes its type. From a PDF whose every find is sure, the walls go straight in ("Added 14 walls · Ctrl+Z").</li>
    <li><b>Remove</b> (<b>E</b>): click a wall or antenna, or drag a box around several. In any other tool, hold <b>Shift</b> to remove;
      in Remove, hold Shift to draw. <b>Delete</b> removes what's under the pointer.</li>
    <li><b>Ctrl+Z</b> / <b>Ctrl+Shift+Z</b>: undo / redo, 30 steps per floor; a snip's walls are one step. <b>A</b> antennas, <b>M</b> /
      <b>Shift+M</b> next / previous wall type, <b>Ctrl+Y</b> redo too, <b>Backspace</b> removes like Delete, <b>1</b>-<b>9</b>, <b>0</b> the first ten, <b>B</b> / <b>F</b> next band / floor (Shift: back).</li>
    <li>The 💡 button names the best tool for this plan: <i>Smart snip</i> for a PDF with clean lines or a wall layer, <i>Snip, then review</i>
      for a mixed PDF, <i>Snip (detected): confirm</i> for a clear plan image, <i>Draw with snap</i> for a hard one, <i>Draw by hand</i>
      when no lines could be read (a photo). Click it to switch. Plans saved from a PDF (Plans) are read from the PDF itself: the best case.</li></ul>`],
  ["sources", "Where the data comes from", `
    <ul><li><b>FCC ULS</b> licences (land mobile, paging, broadcast auxiliary, marine and aviation ground) and <b>FCC ASR</b> towers: authoritative, updated weekly by the FCC.</li>
    <li><b>Broadcast</b> AM, FM and TV stations (FCC Media Bureau), <b>NOAA Weather Radio</b> transmitters with the counties each warns, and
      <b>FAA aviation</b> frequencies: towers, ATIS, approach, CTAF, navaids and ILS (new FAA cycle every 28 days).</li>
    <li><b>Signal Identification Wiki</b> (sigidwiki.com): what a signal could be. Personal build only; kept on this PC; open its pages for audio and decoding notes.</li>
    <li><b>Your captures</b>, and crowd layers with your own keys: <b>OpenCelliD</b> (CC BY-SA) in every build; <b>WiGLE</b> (non-commercial) and <b>RepeaterBook</b> (personal use) in the personal build only.</li>
    <li>Also: FCC microwave links and pending applications, satellite earth stations, 911 call centres (FCC PSAP registry), FCC Broadband Map carrier
      coverage, SatNOGS, the DAS sources (prospect lists, USFA fire departments, parts prices) and, in the personal build only, LoRaWAN
      (TTN, Helium), Meshtastic, PSKReporter, WSPR, RadioID look-ups, live ships (aisstream) and Artemis. Data &amp; updates › Data sources lists every one,
      with its terms and when it last ran.</li>
    <li><b>RadioReference</b>: every licence's detail window links to its RadioReference call-sign page and the FCC's own record, and the Area report links to the state.
      Its data isn't copied in: its terms forbid that and its API needs Premium. Import its CSV exports as labels instead.</li>
    <li><b>Not in any public list</b>: federal users (NTIA's records aren't public) and cellular sites (licensed by market area, not by site).</li>
    <li>Predicted levels: <i>Strongest signals</i>, Spectrum heights and <i>Licensed, not heard</i> are <b>free space</b> (best case, no terrain
      or buildings); the terrain heatmap, the Area report's coverage by band and an emitter's coverage are Okumura-Hata with the hills where terrain
      is kept. Licensed doesn't mean on the air: mark what you hear.</li></ul>`],
  ["credits", "Data credits and this build", () => {
    // the personal build names its personal-use sources too (personal_only), so Search's note can point here on any build
    const b = S.build || {}, out = Object.entries((b.build === "personal" ? b.personal_only : b.left_out) || {});
    if (!b.build) return `<p class="hint">This copy didn't say which build it is (restart DAStastic to load it).</p>`;
    return `<p>This is the <b>${b.build === "personal" ? "personal" : "sold"} build</b>.
      ${b.build === "personal" ? "It carries every source, including these whose terms allow personal use only (the Signal ID Wiki and Artemis answer only logins that are both admin and on the team). Don't sell or share what it shows from them:"
        : "It leaves out every source whose terms bar commercial use or sharing:"}</p>
    ${out.length ? `<ul>${out.map(([k, why]) => `<li><b>${esc(k)}</b>: ${esc(why)}</li>`).join("")}</ul>` : ""}
    <ul>${Object.values(b.notices || {}).map(n => `<li>${esc(n)}</li>`).join("")}</ul>`; }],
  ["glossary", "Glossary", `
    <table><tbody>
    <tr><td><b>ERP</b></td><td>Effective radiated power: transmitter power times antenna gain, in watts.</td></tr>
    <tr><td><b>Emission designator</b></td><td>e.g. <span class="mono">8K10F1E</span>: 8.1 kHz wide, FM, digital voice (P25). The app decodes them in Details.</td></tr>
    <tr><td><b>Station class</b></td><td>FB base, FB2 repeater, MO mobile, FX fixed. Repeaters also list an input frequency.</td></tr>
    <tr><td><b>NAC / CC / tone</b></td><td>P25 network access code, DMR colour code, analog CTCSS / DCS tone: what separates users on one frequency.</td></tr>
    <tr><td><b>Part 15 / Part 95</b></td><td>Unlicensed devices (Wi-Fi, Bluetooth, ISM) / personal radio licensed by rule (FRS, GMRS, MURS, CB).</td></tr>
    <tr><td><b>Unlisted</b></td><td>A surveyed signal with no FCC licence nearby on its frequency and no allocation that allows it: worth a second look.</td></tr></tbody></table>`],
  ["android", "Android app", () => `
    <p>DAStastic for Android opens this DAStastic in a full-screen app and lets the DAS walk test read the phone's own LTE / 5G signal.
      On Wi-Fi it also pushes live markers into ATAK and listens on that Wi-Fi for the TAK team.
      Android 10 or newer. (iPhones can't: Apple gives no app the phone's signal readings.)</p>
    <p><a href="${RF_APK}" download="DAStastic (Android) 1.3.apk" style="display:inline-block;padding:8px 14px;border-radius:10px;background:var(--accent);color:var(--on-accent,#fff);font-weight:600;text-decoration:none">⇩ Download the Android app (1.3)</a>
      <span class="hint">Open this page on the phone and tap it there.</span></p>
    <ol><li>On the phone, tap the download to open it.</li>
    <li>The first time, Android says installs from that app are blocked: tap <b>Settings</b>, turn on <b>Allow from this source</b>, go back,
      tap <b>Install</b>. Once only. If Play Protect warns about an unknown app, tap <b>Install anyway</b>: it isn't on the Play Store.</li>
    <li>Open <b>DAStastic</b> and sign in as usual, or with <b>Sign in with Google</b> (1.3 or newer: it opens Google in the phone's browser and comes back signed in). The sign-in is kept.</li>
    <li><b>DAS › a job › Grid test › Walk › Point › Read the phone</b>, then tap where you stand: the spot takes the phone's serving cell.
      The first time, allow <b>location</b> (precise, while using the app): Android only gives signal readings to apps that have it,
      and the phone's Location must be on.</li>
    <li><b>Continuous › Start walk</b> logs the phone's signal as you go; tap your position as you walk, then <b>Stop</b>: the readings
      are placed on the walk by time. Keep the app open while walking (it keeps the screen on).</li>
    <li><b>Correct the phone against a calibrated instrument</b> (once per phone): <b>Point › Phone vs instrument</b>, then at 5 or more
      spots, strong signal and weak, tap where you stand and type what the instrument beside the phone reads for the same cell. The
      <i>Phone correction</i> table under the walk shows how far this phone reads off on each band (and how sure); from then on the
      phone's readings are corrected as they're taken, and <i>Correct this floor's earlier phone readings</i> fixes ones taken before.
      The table stays on the phone for later jobs.</li>
    <li><b>Record a drive or walk survey</b> (1.3 or newer): the map's <b>▦ Survey › ● Record</b>, then <b>■ Stop</b>; see <a href="#" data-help="survey">Survey map</a>.</li>
    <li><b>ATAK on the same Wi-Fi</b>: <b>📡 Push to ATAK</b> sends what's on the map as live markers to ATAK on this phone and to every
      ATAK, iTAK and WinTAK on the Wi-Fi the phone is on; pushing again updates them. The map's layer menu › <b>TAK team (this network)</b>
      shows the ATAK users on that Wi-Fi by callsign, and their markers. Off Wi-Fi, Push to ATAK saves the package instead.</li></ol>
    <ul><li>Phone readings are cellular only (no public-safety channels) and not calibrated: they show in the cellular view and never
      count toward a public-safety pass.</li>
    <li>Android gives a new reading every few seconds at most; on a dual-SIM phone only the default SIM is read; Android 10 doesn't
      report the 5G band.</li>
    <li>Back on the app's first page opens its menu: the server, the web version (no server), reload, exit.</li>
    <li>A new version installs over this one: tap its download the same way. Your sign-in stays, and jobs are on the server.</li></ul>`],
  ["files", "Where your files are", `
    <ul><li><b>The 24/7 server</b>: its FCC data, database, DAS jobs, field packs and notes are on the server.</li>
    <li><b>Cody's PC</b>: the app runs from its own folder (<span class="mono">rf-recon\\app</span> in the Windows user folder, outside Drive since 11/3);
      FCC data and the database stay on the PC (<span class="mono">rf-recon\\data</span>): gigabytes that shouldn't sync or go over a phone connection.
      The docs, field packs, backups (missions, captures, labels and settings, not API keys, every 6 hours) and notes are in the <b>DAStastic</b> folder in Google Drive.</li>
    <li><b>The web version and DAStastic lite</b>: the data is a state pack from the DAStastic site, or a field pack you load (from Drive or the server's
      admin), kept in that browser with everything you do there.</li></ul>`],
];

// Guides (Cody 11/8, item 10): the eight features he named, each one's short text and steps, from the same texts the "?"
// beside each feature opens (static/research/help_tips.json, helptips.js). The full guide, with a screenshot of every step and
// what to check when you see something else, is a PDF in the DAStastic Drive folder: named here, not linked, since a Drive
// link opens only for the people the folder is shared with
function helpGuides() {
  const T = window.RFHelpTips, tips = T && T.ready() ? T.list().filter(t => !t.extra) : [];
  if (!tips.length) return `<p class="hint">The guides didn't load on this page. Reload it to see them.</p>`;
  return `<p>The eight features, one at a time: what each is for, the steps, and what to check when you see something else. The same text opens from the small <b>?</b> beside each feature.</p>
    <p class="hint">The full guide, with a screenshot of every step, is <i>DAStastic - feature guides (2026-11-08).pdf</i> in the DAStastic folder in Google Drive, under docs, guides. Ask Cody for a copy if that folder isn't shared with you.</p>
    ${tips.map(t => `<details class="help-guide" id="help-guide-${esc(t.id)}"><summary><b>${esc(t.title)}</b> <span class="hint">· ${esc(t.tab)}</span></summary>
      <p>${esc(t.short)}</p>${(t.steps || []).length ? `<ol>${t.steps.map(s => `<li>${esc(s)}</li>`).join("")}</ol>` : ""}
      ${(t.if_you_see || []).map(x => `<p class="hint" style="margin:2px 0">If you see <b>${esc(x.see)}</b>: ${esc(x.check)}</p>`).join("")}</details>`).join("")}`;
}

// DAS (Cody 11/8, the extra "?" texts on): the DAS tab's parts, each one's short text and steps, from the same texts the "?"
// beside each part opens. The "?" window's All help opens that part here; Help opens on this section from the DAS tab
function helpDas() {
  const T = window.RFHelpTips, tips = T && T.ready() ? T.list().filter(t => t.extra && t.tab === "DAS") : [];
  if (!tips.length) return `<p class="hint">This section didn't load on this page. Reload it to see it.</p>`;
  return `<p>The DAS tab holds every job, from Lead to Closed, and what the firm needs to run them. Each part below is the same text the small <b>?</b> beside it opens.</p>
    ${tips.map(t => `<details class="help-guide" id="help-das-${esc(t.id)}"><summary><b>${esc(t.title)}</b></summary>
      <p>${esc(t.short)}</p>${(t.steps || []).length ? `<ol>${t.steps.map(s => `<li>${esc(s)}</li>`).join("")}</ol>` : ""}
      ${(t.if_you_see || []).map(x => `<p class="hint" style="margin:2px 0">If you see <b>${esc(x.see)}</b>: ${esc(x.check)}</p>`).join("")}</details>`).join("")}`;
}

(function helpUi() {
  const hdrBtn = document.getElementById("themeBtn");
  const b = document.createElement("button");
  b.className = "hbtn"; b.id = "helpBtn"; b.title = "Help (? or F1)"; b.textContent = "?";
  hdrBtn.parentNode.insertBefore(b, hdrBtn);
  b.onclick = () => openHelp(S.tab);
  document.addEventListener("keydown", e => {
    const typing = window.RFKeys ? RFKeys.typing() : /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || "");  // keys.js: one rule for every shortcut
    const dialog = [...document.querySelectorAll("dialog[open]")].some(d => d.id !== "dlg" || !$("#helpQ"));  // another window is open
    if (dialog) return;  // keys.js: shortcuts wait while a dialog is open; F1 still opens Help while typing (it types nothing)
    if (e.key === "F1" || (e.key === "?" && !typing)) { e.preventDefault(); openHelp(S.tab); }
  });
})();

function openHelp(section) {
  $("#dlgTitle").textContent = "Help: DAStastic (beta)";
  $("#dlgBody").innerHTML = `<p style="margin:0 0 8px"><a href="static/release-notes.html" target="_blank" rel="noopener"><b>What's new:</b> release notes: every change in order, then what the current build does</a></p>
    <input id="helpQ" placeholder="Search help…" style="width:100%;margin-bottom:8px">
    <div class="chips" style="margin-bottom:8px">${HELP.map(([id, t]) => `<span class="chip" data-hjump="${id}">${t}</span>`).join("")}</div>
    <div id="helpBody">${HELP.map(([id, t, body]) => (body = typeof body === "function" ? body() : body, `<div class="sec" id="help-${id}" data-text="${esc((t + " " + body.replace(/<[^>]+>/g, " ")).toLowerCase())}"><h3>${t}</h3>${body}</div>`)).join("")}</div>`;
  $("#dlgBody").querySelectorAll("[data-hjump]").forEach(c => c.onclick = () => $("#help-" + c.dataset.hjump)?.scrollIntoView({behavior: "smooth", block: "start"}));
  $("#helpQ").oninput = e => {
    const q = e.target.value.trim().toLowerCase();
    $("#helpBody").querySelectorAll(".sec").forEach(s => { s.hidden = q && !s.dataset.text.includes(q); });
  };
  $("#dlg").showModal();
  const target = $("#help-" + section) || $("#help-start");
  setTimeout(() => target.scrollIntoView({block: "start"}), 30);
}
document.addEventListener("click", e => { const a = e.target.closest?.("[data-help]");
  if (a) { e.preventDefault(); openHelp(a.dataset.help); } });
// the shared dialog (Help, details) closes on a press outside it, like every other layer; Escape already did (11/3)
document.getElementById("dlg")?.addEventListener("click", e => {
  const d = e.currentTarget, r = d.getBoundingClientRect();
  if (e.target === d && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) d.close();
});
