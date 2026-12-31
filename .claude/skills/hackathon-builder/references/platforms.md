# Platforms: how students start, and what goes wrong

All three paths end in the same Python guide. The course's setup pack installs uv, Python and OpenCode
on every platform; the launchers use `uv run --no-project --python 3.13`, then fall back to a real Python ≥ 3.9.

## Windows
Start: unzip (right-click → Extract All), double-click `START-WINDOWS.cmd` (or `AUTOPILOT-WINDOWS.cmd`).
| Failure | Handling |
|---|---|
| Double-clicked inside the zip preview (runs from `%TEMP%\...zip\`) | launcher: `lib\start.py` missing → "unzip first"; start.py also checks the path |
| Half-extracted / OneDrive placeholder files | start.py hashes every kit file and names the missing or damaged ones |
| `python` is the Microsoft Store stub | launcher tests the version before using it; prefers uv |
| SmartScreen "Windows protected your PC" | walkthrough: More info → Run anyway (screenshot) |
| Path with spaces, `&`, `(`, umlauts | launcher quotes every path; `chcp 65001`; tested with a space in the path |
| PowerShell execution policy | not used by the launcher (cmd + Python) |
| Antivirus quarantines `.cmd` | Plan: run `uv run --no-project --python 3.13 python lib\start.py` from PowerShell (walkthrough box) |

## Mac
Start: double-click the zip in Finder, then double-click `START-MAC.command`. macOS blocks a downloaded file the first time. Since macOS 15
"right-click → Open" no longer gets past this. What works: close the message, open **System Settings > Privacy & Security**, scroll down to the
line about the file, click **Open Anyway**, and confirm. Once per file. The zip stores mode 755 for `.command`/`.sh` (Finder's unzip keeps it).
Way around for everyone: ask the AI in the opened folder to "start the hackathon guide"; it runs `bash START-MAC.command`.
| Failure | Handling |
|---|---|
| macOS blocks the .command | System Settings > Privacy & Security > Open Anyway (once); or let the AI start it |
| bash 3.2 (Apple's) | launcher avoids arrays, `[[ ]]`, `${x,,}`, `mapfile`; Python does the work |
| uv not on PATH in a fresh Terminal | launcher also looks in `~/.local/bin`, `~/.cargo/bin`, `/opt/homebrew/bin`, `/usr/local/bin` |
| `python3` triggers the Command Line Tools installer | only used if uv is missing; the email says to install the AI pack first |
| iCloud "Optimise Mac storage" placeholders in Documents/Desktop | start.py hash check names the files; unzip to a local folder |
| Clipboard | `pbcopy` (built in) |

## Codespace
**Not tested on the real service (NOT RUN), and no public hackathon offers it.** The paths below are those of one course; adapt them. Do not promise it to learners before a real run.
Start: in the course Codespace, drag the zip into the Explorer, then in the terminal:
`python3 -m zipfile -e <name>.zip .` and `bash <folder>/START-CODESPACE.sh`. The work folder goes to
`/workspaces/MetaScience/<Template>` (persists across restarts, unlike `~`).
| Failure | Handling |
|---|---|
| `unzip` not installed in the image | use `python3 -m zipfile -e` (always present) |
| Mode bits lost by `zipfile` | always start with `bash <file>` |
| No clipboard tool | the guide prints the prompt; select and copy in the browser |
| OpenCode web UI port | course devcontainer forwards 4096; the walkthrough shows where |
| Codespace stops after 30 min idle | state is saved after every step; start again and it resumes |
| Free monthly hours | a hackathon session uses ~3-4 h of the free 120 core-hours (2-core); state it in the email |
