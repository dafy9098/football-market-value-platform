# UI pack: Value Scout dashboard (mockup design)

1. Unzip at the repo root (it writes into `dashboard/`, replacing app/, components/ and lib/api.ts files with the same names).
2. `cd dashboard` then `bun add @fontsource/barlow`
3. Optional cleanup, these old files are no longer used:
   components/app-shared.tsx, app-shell.tsx, app-header.tsx, app-sidebar.tsx, section.tsx, stat-card.tsx,
   flag-badge.tsx, change-value.tsx, player-avatar.tsx
4. `bun run lint && bun run typecheck && bun run build`

Pages: / (Rising), /players, /players/[id], /compare, /model.
Needs the backend contract v3 (/players filters, /meta, /insights).
