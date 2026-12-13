# Virtual Weather Station — initial release
Single-container personal-use weather dashboard. Open-Meteo model estimates, not physical measurements. NWS alerts and US radar animation. No API key for noncommercial Open-Meteo use; review provider terms before commercial deployment.

## Publish
Extract this archive. From the extracted directory run `git init -b main`, `git add .`, `git commit -m "Initial weather station"`, `git remote add origin https://github.com/presidiotech/virtual-weather-station.git`, `git push -u origin main`. Authenticate with GitHub as needed. Ensure hidden `.github` directory is included. In GitHub Actions wait for Build and publish to succeed. In your GitHub package settings make the container package public if you want anonymous pulls.

## Install
Copy docker-compose.yml into a Portainer stack or run `docker compose up -d` on a Docker host. Open http://SERVER-IP:8080. Change the host port if occupied. For local build before publishing: `docker build -t vws-local .` then `docker run --rm -p 8080:8080 -v weather-data:/app/data vws-local`.

## Operation
Search for a city or ZIP in Settings (coverage depends on geocoder). Units, theme and location are browser-local. Server caches model responses for 10 minutes by default; browser checks every 5 minutes. SQLite records samples when a dashboard requests weather, not continuously when closed. CSV and history charts use metric provider units. Radar is a US-wide animation plus link to official interactive radar. NWS alerts cover US locations. PWA shell requires HTTPS or localhost; live data needs internet. No built-in authentication: keep on trusted LAN or protect all routes with an authenticated reverse proxy. Public exposure can allow API quota abuse. Back up the weather-data volume before upgrades. Update with `docker compose pull && docker compose up -d`.

## Scope
Initial release: no monthly/yearly rainfall totals, no background collector, no interactive embedded radar, no configurable refresh UI, no offline weather data, no multi-location saved list. Rain totals are modeled estimates based on available hourly intervals, not gauge observations. Live provider calls and Docker builds need verification after deployment.
