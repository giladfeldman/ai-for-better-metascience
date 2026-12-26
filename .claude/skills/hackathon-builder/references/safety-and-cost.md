# Safety and cost

## Money and accounts
- Paper / sandbox accounts only. Code refuses live endpoints and live key prefixes (not prose).
- The AI's tool set never includes a tool that acts (orders, posts, publishes). Look-up tools only.
- Acting scripts: preview → typed confirmation → act; idempotent (deterministic client id, check the service
  first, receipt written at once); `--simulate` for tests and for students without an account.
- Accounts: offer an account-free route (simulated service) so no student is forced to sign up.

## Keys
- Wizard asks, checks the prefix and makes one live call, stores under `~/.config/metascience/keys/`
  (user-only permissions), never prints them, never writes them in the work folder.
- The build's secret scan fails on anything key-shaped in the kit; the hand-in scan blocks key-shaped text.

## Data and privacy
- No personal data in requests or User-Agent strings. Hand-ins carry no home-folder paths.
- Student work is not research data. Students can delete everything (it is a folder in their home).

## Cost
- Students: $0. Teachers: $0 recurring (no always-on service, no paid GitHub, no metered API in the kit).
- Free AI: shared per IP; plan a no-AI route and stagger autopilot use (half the teams in learn mode).
- Codespaces: free hours per student account; a session uses a few core-hours.
- Testing: run locally; external services once per release.
