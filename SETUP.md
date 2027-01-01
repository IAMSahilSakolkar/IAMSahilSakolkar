# S//OS profile README

## Deploy
1. Back up your repo, then copy everything in this ZIP into the root of `IAMSahilSakolkar/IAMSahilSakolkar`.
   This replaces `README.md` and `.github/workflows/profile.yml`. The old workflow must be replaced, or it can overwrite the new README.
2. Commit and push. Include the hidden `.github` folder (GitHub's drag-and-drop upload may skip it).
3. Actions tab > Update profile > Run workflow. If the push is refused: Settings > Actions > General > Workflow permissions > Read and write.

## Run locally
    pip install -r requirements.txt
    python scripts/generate.py

## Environment
`GITHUB_TOKEN` (optional locally): needed for contribution and commit data. Actions supplies it automatically. Never commit a token.

## Edit
`data/profile.json`: projects, repo names, ASCII art, status, quotes, milestones, links.

## What a profile README cannot do
GitHub runs no JavaScript, so there is no hover or tap reveal, rotation, zoom, tooltips or typed commands.
The art decodes automatically on load, the 3D graphs are isometric SVGs, and terminal commands are expandable rows.
Those interactive features belong in a website such as your portfolio.

Font: Jacquard 12, SIL Open Font License (`fonts/OFL.txt`).
