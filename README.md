# easymode

easymode is a Windows desktop app that automates Clash of Clans raids and Home Village upgrades in MuMuPlayer. It reads the game screen with OpenCV template matching and Tesseract OCR. easymode is an independent revamp of [BasePilot by Efe Bolukbasi](https://github.com/efebolukbasi/BasePilot).

[**Download for Windows**](https://github.com/davidebonfiglioo/easymode/releases/latest) · [MuMuPlayer setup](#set-up-mumuplayer) · [Run from source](#run-from-source)

Download `easymode.exe` from the release assets. The release includes a SHA-256 checksum and bundles English OCR. For MuMuPlayer, set the game to English and use a landscape display at **1600 × 900 and 240 DPI**.

> Supercell prohibits gameplay automation and may suspend accounts for using it. [Supercell Terms of Service](https://supercell.com/en/terms-of-service/)

![EasyMode Session screen with army settings, session duration, automation controls, and raid overview](docs/media/easymode-session.png)

*The v2.1.4 desktop interface with no game session connected.*

## Offline recognition demo

This 20-second replay uses synthetic frames to show OpenCV finding a visible control, rejecting an obscured control, and Tesseract reading the screen heading. In a Ranked session, easymode stops if it cannot confirm the result and leaves the game open for review.

![Offline recognition demo with a clear template match, a rejected obscured control, and OCR output](docs/media/easymode-offline-demo.gif)

## Set up MuMuPlayer

1. Install Clash of Clans in MuMuPlayer, set the game language to English, and configure the emulator display to landscape **1600 × 900 at 240 DPI**.
2. Open your Home Village and dismiss any pop-ups.
3. Start `easymode.exe` from the [latest Windows release](https://github.com/davidebonfiglioo/easymode/releases/latest), or [run from source](#run-from-source).
4. Open **Settings → Game window**, select the MuMuPlayer instance, and click **Test** and then **Use Window**. If the instance is missing, wait for Android to finish loading and click **Refresh**.
5. Open **Session**, choose your army and duration, and click **Start session**.

MuMu capture and touch use the SDK supplied by the installed emulator. The app also has a Google Play Games on PC capture option for 16:9 and 16:10 game windows.

## Farming and Ranked

- **Home Village farming** finds a match, deploys the chosen army, collects the result, and returns home for the next raid.
- **End Casual raids at 50%** is under **Army Strategy**. When enabled, the app exits farming raids once it reads 50% or higher and returns to the village.
- **Ranked battles** uses your tournament attacks. Join the tournament in Clash and wait for matchmaking to open. Then turn on Ranked in **Session** and confirm the prompt. Clash ends the battle naturally when your army is defeated or the battle finishes. easymode waits for the result, returns to Home Village, and starts the next attack if the session has time and attacks left. If the result cannot be confirmed, easymode pauses automation and leaves the game open.
- **Builder Base** has a separate Baby Dragon strategy. **Activity** shows session messages, and **Session** shows loot totals and loot per hour.

## Upgrades and walls

- **Maxer** selects affordable buildings or heroes and skips the Town Hall. **Keep free** reserves builders for walls or other work. The upgrade order is under **Settings**.
- **Upgrade walls** works one wall at a time, with a free builder and enough gold or elixir to meet **Min loot**. The app checks the wall price and keeps a gold buffer for matchmaking.
- **Run until maxed (∞)** runs until stopped. When both main storages stay full and there is no eligible upgrade, the app pauses farming and rechecks every minute. It resumes when it can spend resources or storage has room.
- **Dry Run** previews building and hero choices without spending on them. For an upgrade preview without wall purchases, leave **Upgrade walls** off. **Rusher** prioritizes the Town Hall when it can afford the upgrade.

## Army setup

Put **Barch Squad** in your main army and select **Barch Squad** under **Army Strategy**. The deployment pattern taps all four sides first, then fills the gaps along each edge while squads are available.

The other Home Village choices are **Edrags**, **Valkyries**, **Sneaky Goblins**, and **Super Minions**. Use the default deployment bar layout so the app can find troop portraits. Keep your Valkyrie recipe near the top of **Saved Recipes**. The reference army has 42 Valkyries, 11 Earthquake spells, 1 Log Launcher, and your heroes. [Army deployment](docs/armies.md) · [Timed attack rewards](docs/event-rewards.md)

## Run from source

Use Python 3.13 on Windows to match the release build.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The app uses the UB Mannheim build of Tesseract 5 for OCR. It looks for `C:\Program Files\Tesseract-OCR\tesseract.exe` by default. Set `TESSERACT_CMD` if you installed it elsewhere. [Download Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)

## Test and build for Windows

Run the regression suite with the same Python environment. The default suite uses simulated game input. Tests that require optional local screenshots can skip when those files are absent.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

To package the app, copy the Tesseract 5 executable, DLLs, and `tessdata` into `tesseract_bundle`, then run PyInstaller.

```powershell
New-Item -ItemType Directory -Force -Path tesseract_bundle | Out-Null
Copy-Item 'C:\Program Files\Tesseract-OCR\*' -Destination tesseract_bundle -Recurse -Force
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean easymode.spec
```

The build writes `dist/easymode.exe` with English OCR. The packaged smoke test checks that the executable can load its data and start the app.

```powershell
$report = Join-Path (Get-Location) 'dist/easymode-self-test.json'
$result = Start-Process -FilePath (Resolve-Path 'dist/easymode.exe') -ArgumentList ('--release-self-test "' + $report + '"') -WindowStyle Hidden -Wait -PassThru
Get-Content $report
if ($result.ExitCode -ne 0) { throw "easymode self-test failed" }
```

## Publish the first GitHub release

1. Create an empty GitHub repository and push the source to its default branch. This project already includes its README and MIT license.
2. In GitHub, enable Actions and run **Build Windows release** manually. Download the Windows artifact and check that it opens.
3. Push a version tag from the commit you tested. The workflow builds the executable, runs tests, and attaches the executable and its SHA-256 checksum to the GitHub release.

```powershell
git tag -a v2.1.4 -m "easymode 2.1.4"
git push origin v2.1.4
```

## License and attribution

The source is distributed under the MIT license. The LICENSE file retains Efe Bolukbasi’s original copyright and permission notice. The project includes compatibility work from ReBasePilot. The packaged Tesseract executable is licensed under Apache 2.0. [BasePilot v1.2.0](https://github.com/efebolukbasi/BasePilot/releases/tag/free-v1.2.0) · [ReBasePilot](https://github.com/chicknsoup/ReBasePilot/commit/bc14ab5) · [MIT license](LICENSE)

Clash of Clans is a trademark of Supercell Oy. The recognition templates include cropped portions of the game UI.
