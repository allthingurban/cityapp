# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Open City Toolkit (OCT) / CityApp is a web GIS platform for spatial planning, currently deployed for India (Odisha/Bhubaneswar focus). It integrates GeoServer, GRASS GIS, and a Node.js web frontend, connected via a file-based IPC mechanism. The currently active modules are:
- **Module 4**: Rural Sanitation Strategy (generates district-level FSM/URC priority tables as PDF)
- **Module 5**: Large Dense Villages identification (generates state-level tabular PDFs)

## Running the App

**Start the full system (GeoServer + Node.js + module launcher):**
```bash
~/cityapp/scripts/base/ca_starter.sh
```
This auto-writes `webapp/.env`, starts GeoServer, Node.js on port 3000, and the inotifywait-based module launcher.

**Stop everything:**
```bash
~/cityapp/scripts/base/ca_shutdown.sh
```

**Start Node.js only (for frontend-only development):**
```bash
cd ~/cityapp/webapp && node app.js
```

**Install Node.js dependencies (first time or after package.json changes):**
```bash
cd ~/cityapp/webapp && npm install
```

**Lint:**
```bash
cd ~/cityapp/webapp && npx eslint webapp/views/**/*.js webapp/app.js
```

There is no test suite (`npm test` exits with error by design).

## Architecture

### File-based IPC (the core pattern)

The browser communicates with the bash backend entirely through filesystem events watched by `inotify`:

- **`data_from_browser/`** — Node.js writes files here; the module launcher (`cityapp_module_launcher.sh`) watches via `inotifywait`. A file named `launch` triggers the corresponding module; `request` carries user replies; `leave_session` exits.
- **`data_to_client/`** — Bash scripts write `.message` and `.processing` files here; Node.js watches via `fs.watch()` and streams responses to the browser.

`webapp/app.js` bridges HTTP ↔ filesystem: POST routes write to `data_from_browser/`, then await a file event in `data_to_client/` (10-second timeout default, 1-second for `/poll`).

### Backend: Bash + GRASS GIS + Python

- **`scripts/base/`** — Core lifecycle scripts (start, shutdown, restart, module launcher, one-second heartbeat).
- **`scripts/shared/functions.sh`** — Shared bash library sourced by all modules. Key functions: `Send_Message` (writes JSON `.message` files), `Request` / `Request_Map` (waits for `inotifywait` events), `Running_Check` / `Process_Check` (heartbeat signals), `Close_Process` (cleanup + kill), plus GRASS GIS wrappers (`Add_Osm`, `Gpkg_Out`, `Geotiff_Out`, `Set_Region`, etc.).
- **`scripts/modules/<module_name>/`** — Each module is a self-contained directory with a main `cityapp_<module_name>.sh` (user dialogue + orchestration) and optionally a Python script for data processing.
- **`scripts/shared/messages/<lang>/`** — Plain-text message files, one line per message. `Send_Message` looks up lines by number and wraps them as JSON.
- **`scripts/shared/variables/`** — Persistent state files (current language, resolution, last launched module, etc.).

### Python environment

`pycityapp/` is a Python virtualenv. Activate with:
```bash
source ~/cityapp/pycityapp/bin/activate
```
Python modules use: `geopandas`, `matplotlib`, `numpy`, `pandas`, `pypdf`. Input data (`.parquet`, `.gpkg`) lives in `geoserver_data/india/`. Output PDFs go to `webapp/public/download_file/merged-pdf.pdf` for browser download.

### Frontend: Node.js + Leaflet + Pug

- **`webapp/app.js`** — Express server (port 3000). No build step; serves static files and proxies IPC.
- **`webapp/views/launch/`** — Main view. `index.pug` is the entry template. `script.js` contains the entire frontend state machine (`handleResponse()`, message-id `switch` cases, `launch_app()`, `reply()`, `poll()`). `legend.js` adds map legend logic. `style.css` is the sidebar/dialog CSS.
- **`webapp/views/map/`** — Leaflet map component (`index.pug` + `script.js`). Map layers are WMS tiles served from GeoServer (`vector` and `raster` workspaces). `script.js` also includes India-specific layers (states, water stress, monitoring, etc.).
- Frontend JS is plain ES6 (no bundler). jQuery + Bootstrap 4 + Leaflet 1.x + Leaflet-Draw are loaded from `node_modules` via Express static routes.

### GeoServer integration

- GeoServer runs on port 8080. Data layers are `.gpkg` and `.tif` files in `geoserver_data/` (symlinked to GeoServer's data dir).
- `geoserver_workspaces/` contains predefined `raster` and `vector` workspaces (symlinked into GeoServer).
- Modules export results from GRASS into `geoserver_data/` via `Gpkg_Out` / `Geotiff_Out`, making them immediately available as WMS layers.

## Adding a New Module

1. Create `scripts/modules/module_N/` with `cityapp_module_N.sh` (source `functions.sh`, set standard vars, use `Send_Message`/`Request` pattern).
2. Add a message file at `scripts/shared/messages/en/module_N`.
3. Add the menu option in `webapp/views/launch/index.pug` (`option(value='module_N') Label`).
4. Add `case 'module_N.1.message':` handlers in `webapp/views/launch/script.js` for each dialogue step.

## Key Environment Variables (`webapp/.env`)

| Variable | Purpose |
|---|---|
| `DATA_FROM_BROWSER_DIR` | Path to `data_from_browser/` (relative to `webapp/`) |
| `DATA_TO_CLIENT_DIR` | Path to `data_to_client/` (relative to `webapp/`) |
| `GEOSERVER_URL` | Public URL of GeoServer (e.g. `http://<host>:8080/`) |
| `INITIAL_LAT` / `INITIAL_LON` | Map center (currently hardcoded in `app.js` to 20.66 / 78.59) |

`ca_starter.sh` regenerates `.env` on each start using `hostname -i`.
