# Dashboard client

The dashboard reconnects automatically after a closed or stalled stream, with a delay increasing from one to fifteen seconds. The Edge test also exercises forced disconnect recovery, CSV download, mock LTE acceptance, acknowledgement and resolution. The Vite proxy was separately verified with authenticated streaming at http://127.0.0.1:5173/.

React, Vite, TypeScript, Tailwind and Lucide are locked in frontend/package-lock.json. main.tsx owns session and route state. chart.tsx renders SVG traces and heatmaps. style.css includes desktop, tablet, mobile and dark palettes. The client replaces each WebSocket snapshot, limits history to 3000 clips, flags stale streams after eight seconds and keeps theme preference in localStorage. Authentication tokens stay out of JavaScript storage. Emergency history currently transfers in full and needs pagination before long deployments.

Run from WiShield in PowerShell.

    npm.cmd --prefix frontend run check
    npm.cmd --prefix frontend run build
    npm.cmd --prefix frontend test

The browser test uses installed Edge via playwright-core and starts a temporary server on port 8000. Stop any existing server first. Use the default database environment with no external database URL. The test creates a separate ignored database, navigates the views, checks chart rendering and the CNN card, exercises a simulated emergency and acknowledgement, checks mobile overflow and writes desktop and mobile screenshots. Component assertions run in the browser. No independent visual regression system.

For optional development start the backend first and run npm.cmd --prefix frontend run dev. Open http://127.0.0.1:5173. The dev server proxies API and WebSocket requests. The tested production bundle runs on the API origin without Vite.
