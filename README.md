# S//OS
Static site, no build step and no secrets to add.

Run: `python3 -m http.server 8000`, then open http://localhost:8000
Deploy: put these files (including `.github`) in a new repository, import it in Vercel with the "Other" preset, then run the "Sync GitHub data" action once. If the push is refused, allow read and write under Settings > Actions > General.
Edit: `config.js` (projects, stack, progress, quotes). About text is in `index.html`.
Optional `GITHUB_TOKEN` env variable runs `node scripts/sync.mjs` locally.

Built in plain HTML, CSS and JavaScript (not React). The headline mask and layout are original; no code from the reference template is used.
