# Minecraft Tools

[繁體中文](README.md) | [English](README_EN.md)

---

This is an open-source automated download and installation tool for Minecraft Java Edition. It offers two ways to get started: traditional interactive downloads and a quick installation command, allowing players with different levels of experience to choose the approach that suits them.

**No third-party launcher is required. You can use the official Minecraft Launcher without providing your Microsoft account credentials to this tool.**

This is a personal open-source side project, not an official Minecraft product.

> **Current status: P1-A development testing version**
>
> The base quick installation (P0) has been merged into the `main` branch. The double-click entry `start\install.cmd`, input validation, and interruption recovery (P1-A) exist only on the `feature/P1-work` branch. They have **not completed acceptance testing and are not merged into `main`**, and no official release has been published. See [Known Limitations](#known-limitations). Automatic deployment of the mod list (P1-B) is not implemented.

## Features and Usage Modes

### Mode 1: Traditional Interactive Downloads

Ideal for players who are familiar with installing Minecraft mods and prefer to manage their own game environments.

- Select a Minecraft version by following the interactive prompts.
- Download compatible mods from Modrinth using the mod list defined in `mods.json`.
- Customize the mod list and download location.
- After downloading, manually install Fabric Loader, the required dependency APIs, and the mods.

### Mode 2: Quick Installation (P1-A Development Testing)

Ideal for players who are unfamiliar with installing Minecraft mods or want to quickly set up an isolated game environment.

- Automatically download the specified Minecraft version.
- Automatically install Fabric Loader.
- Automatically download a compatible Fabric API version.
- Optionally create an installation profile in the official Minecraft Launcher.
- Set up an isolated game environment.
- Support installation previews, file integrity verification, rollback on installation failure, and recovery after interruption.
- On Windows, install by double-clicking `start\install.cmd` (recommended).

Quick installation currently sets up only the base game environment. Automatic deployment of additional mods listed in `mods.json` is not yet integrated. Other mods must still be installed manually; full mod deployment is planned for P1-B.

### Standalone Resource Pack Downloader

- Generate and download resource packs for a specified Minecraft version from Vanilla Tweaks.
- Use the same resource pack selection as TaurusTweaks, automatically selecting the appropriate list for the Minecraft version (26.x and later, or 1.21 and earlier).
- Use independently, without running the quick installation command.

### Feature Comparison

| Feature | Traditional Interactive Downloads | Quick Installation |
| --- | --- | --- |
| Select a Minecraft version | Supported | Supported |
| Download mods from `mods.json` | Supported | Planned for P1 |
| Automatically install Minecraft | — | Supported |
| Automatically install Fabric Loader | — | Supported |
| Automatically install Fabric API | — | Supported (optional) |
| Automatically resolve required mod dependencies | — | Planned for P1 |
| Create an official Launcher profile | — | Supported (optional) |
| Create an isolated game environment | — | Supported (when adding a Launcher profile) |
| Roll back failed installations | — | Supported |
| Manual installation of additional mods required | Yes | Still required |

## Requirements

- Python 3.9 or later.
- Use Python's built-in `venv` module to create an isolated virtual environment.
- Internet connection.
- For quick installation (`mctools install`), the target directory must be on a file system that supports hard links (such as NTFS), and you need permission to create them. exFAT and FAT32 are not supported.
- Git, if you use the `git clone` commands below.
- The quick installation instructions for the official Minecraft Launcher are primarily intended for Windows PowerShell. The official Minecraft Launcher must already be installed, opened, and signed into at least once.

## Mode 1: Traditional Interactive Download Guide (Windows PowerShell)

### 1. Obtain the Tool and Open the Project Directory

If you have not downloaded the project yet:

```powershell
git clone https://github.com/royee0503/Minecraft-Tools.git
cd .\Minecraft-Tools
```

If you already have the project, simply open its directory.

### 2. Create an Isolated Virtual Environment
```powershell
python -m venv .venv
```

This creates a `.venv` directory inside the project:
```text
Minecraft-Tools/
├── .venv/
├── modrinth_downloader.py
├── vanillatweaks_downloader.py
└── ...
```

### 3. Activate the Virtual Environment
```powershell
.\.venv\Scripts\Activate.ps1
```

Once activated, the PowerShell prompt will begin with `(.venv)`, for example:
```text
(.venv) PS C:\Users\<username>\Minecraft-Tools>
```

### 4. Verify That Python Is Using the Virtual Environment
```powershell
python --version
where.exe python
```

The first Python path returned by `where.exe python` should be inside the project's `.venv\Scripts\` directory.

### 5. Install Project Dependencies
```powershell
python -m pip install requests
# To use the mctools command instead: python -m pip install -e .
```

### 6. Run the Tool

Choose one of the two downloaders according to your needs:

```powershell
# Mod downloader
python modrinth_downloader.py

# Resource pack downloader
python vanillatweaks_downloader.py
```

Enter `deactivate` to exit the virtual environment. The next time you open a terminal, navigate to the project directory and run the activation command again.

After launching a downloader, follow the prompts to enter the Minecraft version. Both tools can be cancelled at any time: enter `q` or press Ctrl+C in the mod downloader; press Q in the resource pack downloader (on Windows terminals, cancellation is immediate; on other platforms, enter `q` and press Enter).

## Mode 2: Quick Installation (P1-A Development Testing)

### Recommended: Double-Click Installation on Windows (No Commands)

Get the `feature/P1-work` branch (`git clone -b feature/P1-work …`, or switch to that branch on GitHub, download the ZIP, and extract all of it).

1. Install [Python](https://www.python.org/downloads/) 3.9 or newer (tick "Add python.exe to PATH").
2. Open the official Minecraft Launcher once and sign in, then **close it**.
3. Get the complete project folder and double-click `start\install.cmd`.
4. Enter a Minecraft version (for example `26.4.1`, or `Q` to cancel).
5. Review the preview. Installation starts only if you type `Y`; pressing Enter cancels.

The first run creates `.venv` inside the project folder and downloads the required packages (network required); later runs reuse it. It installs Minecraft, Fabric Loader, and Fabric API into `%APPDATA%\.minecraft` and adds a Launcher installation that uses its own directory. Nothing is installed if the preview fails. The script's messages are in Traditional Chinese.

**Interruption and recovery**

- Ctrl+C during installation removes the files added by that run, and the window stays open with the result. Pressing Ctrl+C again does not interrupt the cleanup.
- After closing the window or a crash, double-click again. It first shows how many files were left behind:
  - `Y`: clean up safely. You then enter the version, review the preview, and type `y` **separately** to install.
  - `D`: list every file without changing anything.
  - `N` or Enter: cancel without changing anything.
- No manual lock removal is needed. For other messages, see [Lock Files and Recovery](#lock-files-and-recovery).

### Advanced: PowerShell Commands

To choose another directory, adjust versions, or skip Fabric, use the commands below.

### Testing Version Notice

- Back up important Minecraft world saves first, and preferably use a separate test directory.
- Completely close both the Minecraft Launcher and the Minecraft game before installation.
- Always preview the installation using `--dry-run` before running the actual installation. A successful preview does not guarantee a successful installation.
- Newly created game environments use separate directories. Existing worlds, mods, and game settings are not automatically synchronized.
- This is still a testing version. Please report any issues through [GitHub Issues](https://github.com/royee0503/Minecraft-Tools/issues).

### Installation Features

The `mctools install` command downloads the client, libraries, and assets for the specified version from official Mojang sources. Add `--loader fabric` to install Fabric Loader and a compatible Fabric API version (add `--no-fabric-api` to skip Fabric API). Add `--add-profile` to create an installation profile in the official Launcher.

### Install into the Official Minecraft Launcher

You need Windows, Python 3.9 or later, and the official Minecraft Launcher (opened and signed into at least once). Run the following commands in PowerShell.

**1. Obtain the Tool and Install `mctools`** (only required once; if you already downloaded the project and created the virtual environment in Mode 1, simply run the last installation command from the project directory)

```powershell
git clone https://github.com/royee0503/Minecraft-Tools.git
cd .\Minecraft-Tools
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
```

**2. Completely Close the Minecraft Launcher and Game, Then Preview the Installation**

Replace `26.4.1` with your desired Minecraft version.

```powershell
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --add-profile --dir "$env:APPDATA\.minecraft" --dry-run
```

The preview does not write any files. Continue only if the final output indicates that no files were written during the dry run (shown in Chinese as “（dry-run：未寫入任何檔案）”) and does not report any conflicts (“衝突”) or indicate that the program has stopped (“程式停止”).

**3. Run the Actual Installation** (use the same command as above, without `--dry-run`)

```powershell
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --add-profile --dir "$env:APPDATA\.minecraft"
```

**4. Launch the Game**

Open the Launcher, select the installation profile whose name starts with `mctools` (for example, `mctools fabric-loader-0.20.1-26.4.1`), and click Play. The profile uses an isolated directory, so it is normal for your existing world saves not to appear. To add mods, place them in `.minecraft\instances\<profile>\mods\`.

### Other Usage Examples

```powershell
# Download to a specified directory without modifying the Launcher
.\.venv\Scripts\mctools install 26.4.1 --loader fabric --dir D:\mc-test

# Install vanilla Minecraft without Fabric
.\.venv\Scripts\mctools install 26.4.1 --dir D:\mc-test

# Clean up an incomplete installation
.\.venv\Scripts\mctools rollback --dir D:\mc-test
```

### Installation Options and Safety Mechanisms

- `--dir` is required. A separate test directory is recommended.
- New files are first written to a `.pending` temporary file in the same directory, then published as hard links so that rollback can confirm they were created by this installation. If a hard link cannot be created, the installation stops with an error.
- Fabric Loader defaults to the latest stable version. Use `--loader-version` to specify a version.
- Game files and libraries are verified using SHA-1, while mods are verified using SHA-512 or SHA-1. Some Fabric library hashes are retrieved from the same server as the files themselves and can only protect against transfer corruption. Fabric version configuration files have no official hashes; they are retrieved over HTTPS and checked for the expected version fields. If an existing file does not match the expected content, the installation stops without overwriting or deleting it.
- If installation fails or you press Ctrl+C, files newly created by that installation are removed. Pre-existing files and files created by other programs are left untouched. Add `--keep-partial` to retain downloaded files for a later retry.
- If the program is forcibly terminated, run the same `mctools install` command again. It lists what the interrupted run left behind and asks `[Y/n]`; press Enter or `Y` to clean up and continue, with no manual lock removal. Press `n` to leave everything unchanged. See [Rolling Back an Incomplete Installation](#rolling-back-an-incomplete-installation).
- Before updating `installed.json`, the tool creates a backup in `<dir>\.mctools\backups\`.
- Mods are stored in `<dir>\instances\<profile>\mods\`, keeping the mods for different version profiles separate.
- Only release versions of Fabric API compatible with the specified Minecraft version are selected. If a newer version becomes available, rerunning the installer stops and asks you to manually remove the old JAR to prevent two versions from coexisting. An old JAR left by a previous incomplete installation will also cause the installer to stop; run `mctools rollback` first.
- After downloading Fabric API, the installer checks its required Loader version and stops if the requirement is not met. Specify a newer version with `--loader-version` or add `--no-fabric-api`. The `--dry-run` option does not download files, so it can only inspect existing JAR files.
- All downloads require HTTPS.
- `--add-profile` adds only a new profile without modifying existing profiles. Before writing, the Launcher configuration is backed up to `<dir>\.mctools\backups\`. The tool will not write to the configuration while the Launcher is open or if its configuration file is corrupted.
- The new profile uses a separate directory at `<dir>\instances\<profile>\`. Existing world saves, mods, and game settings do not appear in the new environment.
- When you no longer need the profile, delete it from the Installations tab in the Launcher. Deleting the profile is not the same as removing the downloaded game files.

### Rolling Back an Incomplete Installation

After a forced termination (such as closing the terminal window), simply run the original install command again:

- The tool first lists the files to remove, restore, and keep, then asks `[Y/n]`. With `--dry-run` it prints the full list without asking or changing anything.
- After you agree, it cleans up and verifies the result before continuing. If anything cannot be recovered safely, it stops and lists it.
- Non-interactive input is never treated as consent. It also stops when it cannot confirm that the previous process has exited (for example, a lock file left by an older version).
- A partial download kept with `--keep-partial` resumes without asking.

To clean up without continuing the installation (including a `--keep-partial` download you do not plan to resume), use `rollback`. Use the same `--dir` as the installation; the examples below use `D:\mc-test`:

```powershell
.\.venv\Scripts\mctools rollback --dir D:\mc-test
```

The tool's messages are in Traditional Chinese.

- On success it prints `已回滾 N 個未完成的安裝，移除 M 個檔案。` (rolled back N incomplete installations and removed M files). If there is nothing to clean up, it prints `沒有未完成的安裝。` (no incomplete installations).
- `rollback` does not take over a lock left by a forced termination. Run the install command again and agree to recovery instead; see [Lock Files and Recovery](#lock-files-and-recovery).
- If you installed with `--add-profile`, close the official Launcher before rolling back.
- `rollback` is not an uninstaller: successfully completed installations are not removed. Files modified after installation, or that cannot be confirmed as created by that installation, are kept.

## Lock Files and Recovery

A directory being written to contains `.mctools\lock`, which prevents two processes from writing at once. **Do not delete the lock file by hand**; removing a lock that is in use can damage data. Messages are shown in Traditional Chinese.

| Message | Meaning | What to do |
| --- | --- | --- |
| `另一個程序正在使用此目錄` (another process is using this directory) | An installation or download is running | Wait for it to finish, then run again |
| `上次的程式已結束但留下鎖檔` (the previous run ended but left a lock) | It was forcibly terminated | Run the installation or download again and agree to recovery |
| `無法確認鎖檔的擁有者是否已結束` (cannot confirm the lock owner has exited) | Lock left by an older version, or damaged | Use **Restart** on the computer, then run again |

After a restart, the tool can tell that the lock was left before this boot and asks whether to take it over. If you agree, it removes only files confirmed as created by the previous run; you never need to edit files yourself. Choose **Restart** in the Start menu: with Fast Startup enabled, Windows "Shut down" does not count. If the message persists, keep the folder and report it in [GitHub Issues](https://github.com/royee0503/Minecraft-Tools/issues).

`rollback` does not take over any leftover lock; to clean up, run the installation or download again and agree to recovery.

## Safety Principles

The following describes how the two standalone downloaders protect files. For the quick installer's safety mechanisms, see the installation guide above.

- Neither downloader overwrites or deletes previously downloaded mods or resource packs; each only cleans up its own temporary `.part` files. The mod downloader updates its own `installed.json` and `download_report.json`.
- **Mod downloader:** Verifies file size and integrity hashes after downloading (SHA-512 preferred, with SHA-1 as a fallback). Files without hashes are not downloaded, and files that fail verification are not retained. If a file with the same name already exists, its size and hash are verified first. It is skipped only if both match; otherwise, the tool reports an error without overwriting or deleting the file. Downloads are attempted up to three times in the event of a timeout, connection interruption, server error, or HTTP 429 response. If a newer mod version is available and the old JAR remains in the directory, the tool only reminds you to remove it manually; it never removes it automatically.
- **Resource pack downloader:** Downloads to a temporary file and saves it under its final filename only after confirming that it is a valid ZIP archive. If the filename already exists, suffixes such as (1) and (2) are added automatically. After downloading, the tool reads `Selected Packs.txt` inside the ZIP to check that all requested resource packs were included.

## Project Structure

```text
modrinth_downloader.py        Mod downloader entry point
vanillatweaks_downloader.py   Resource pack downloader entry point
start/
├── install.cmd      Windows double-click entry point
├── quick_install.py Environment setup, version prompt, preview, and confirmation
└── no_python.txt    Message shown when Python is missing
src/minecraft_tools/
├── cli/             Interactive interface, installation commands, and output
├── core/            Configuration loading and error classes
├── services/        Mod downloads, game installation, resource pack lists, and version mapping
├── providers/       External service and download source integrations
├── infrastructure/  Downloads, hash verification, and file paths
└── models/          Data structures
tests/               Unit and integration tests (offline)
```

## Automated Testing

Activate the virtual environment in the project directory, then run:

```powershell
python -m pip install -e ".[dev]"
python -m pytest
```

The test suite includes unit and integration tests and does not require connections to external services. Actual game startup and Launcher operation still require manual acceptance testing.

## File Descriptions

### `modrinth_downloader.py` - Minecraft Mod Downloader (Modrinth)

The entry point for the automated mod downloader. You do not need to modify the program itself; simply edit `mods.json`.

- Prompts for the target Minecraft version and validates the input using Modrinth's version list.
- Selects the latest suitable version of each mod based on the loaders and version types defined in `mods.json`. If no suitable version is found, the tool explains why (for example, the mod has not been updated, does not support the selected loader, or only has beta releases). This is not treated as an error, and you can run the tool again later.
- Files are downloaded to `<repository_dir>/<Minecraft version>/`.
- `installed.json` records the currently downloaded filename of each mod to detect older JAR files; `download_report.json` contains the complete report for the current run.
- If a mod has required dependencies, the tool only reminds you to check them separately; it does not automatically download them.

### `mods.json`

Edit this file to specify which mods the traditional interactive downloader should automatically download. The P0 quick installation command does not yet read this list. Example:

```json
{
  "repository_dir": "~/Downloads/Minecraft Mod Repository",
  "loaders": ["fabric"],
  "version_types": ["release"],
  "mods": [
    { "name": "AppleSkin", "project": "appleskin" },
    { "name": "Architectury", "project": "architectury-api" }
  ]
}
```

The traditional interactive downloader does not automatically download required mod dependencies. Depending on the mods you select, you must add dependencies such as Fabric API, Architectury, and Cloth Config to the list yourself or install them separately.

- `mods` (required): The list of mods. Set `project` to a Modrinth project slug or project ID; `name` is an optional display name.
- `loaders` (optional, default: `["fabric"]`): The mod loaders for which versions should be downloaded.
- `version_types` (optional, default: `["release"]`): Accepted version types: `release`, `beta`, and `alpha`.
- `repository_dir` (optional, default: `~/Downloads/Minecraft Mod Repository`): The download location. A subdirectory is created for each Minecraft version.

### `vanillatweaks_downloader.py` - Minecraft Resource Pack Downloader (Vanilla Tweaks)

The entry point for the automated resource pack downloader. It generates and downloads the requested resource packs from the Vanilla Tweaks website.

- Retrieves and displays currently available versions from the website at startup. No code changes are needed when the website adds new versions.
- Version input: press Enter without entering a version to select the latest version, or press Q to cancel. Invalid formats or unavailable versions prompt you to try again.
- Minor versions are automatically mapped to their corresponding base versions: 1.21.1 through 1.21.11 use 1.21, and 26.3.1 uses 26.3.
- Automatically selects the resource pack list according to the Minecraft version: `PACKS_26_3` (125 packs) for 26.x and later, or `PACKS_1_21_11` (122 packs) for 1.21 and earlier. The two lists are based on `Selected Packs.txt` from the TaurusTweaks 26.3 and 1.21.11 resource pack ZIP archives, respectively.
- Packs not yet available on the website for a selected version are reported as not yet updated and are not treated as errors.
- Files are saved as `~/Downloads/VanillaTweaks_MC<entered version>.zip`.
- To add or remove packs, edit the lists in `src/minecraft_tools/services/resourcepack_manager.py`. Use the website's internal pack names, such as `NoFog`.

## Known Limitations

- **Double-click installation awaits acceptance:** installing by actually double-clicking, launching the game from that installation, a fresh Windows without Python, and the Windows security warning for a downloaded ZIP have not been verified on real machines.
- **Interruption and recovery await real-machine acceptance:** Ctrl+C, closing the window, the recovery menu, and two windows at once have only automated tests for the double-click entry.
- **Recovery list on the command line:** the `mctools install` list can be long; add `--dry-run` to review it first.

- **Hard links:** `mctools install` cannot install to drives that do not support hard links (such as exFAT or FAT32).
- **Dependency resolution:** The resolver handles the version IDs pinned by dependencies. It is not a general version-range solver and is not guaranteed to cover every dependency combination.
- **Old installation records:**
  - For incomplete installations left by P0 versions from before the switch to hard links: if the program was interrupted after creating a file but before recording it, rollback still keeps that file. If it is Fabric API, a later install of a newer version may leave two versions side by side; remove the old JAR manually.
  - Incomplete installations left by development versions up to and including commit `879e3a1` cannot be rolled back.
- **Platforms:** macOS and Linux have not been verified. Actual game startup was tested only on the author's own setup with Windows 11 and the official Launcher.
- **Other untested scenarios:** Older Minecraft versions were only checked for producing an installation plan, not downloaded and launched. Rate limiting (429), server errors (500), insufficient disk space, and file systems without hard link support were tested only with simulations. Recovery after power loss has not been verified.

## Future Development Roadmap (P1)

The following P1-B items are planned and have not yet been implemented:

- [ ] Integrate `mods.json` into the quick installation command.
- [ ] Automatically download and deploy compatible mods to the specified isolated game environment.
- [ ] Automatically resolve required mods and dependencies.
- [ ] Deduplicate Fabric API and check version conflicts.
- [ ] Extend rollback support to failed mod deployments.
- [ ] Complete automated pytest testing and acceptance testing.

Traditional interactive downloads will continue to be supported and will not be removed as the quick installation feature expands.

## Reporting Issues and Contributing

Users are welcome to help test the tool and report issues.

- General bug reports and feature requests: [GitHub Issues](https://github.com/royee0503/Minecraft-Tools/issues)
- Security issues: [SECURITY.md](SECURITY.md)
- Contributions: [CONTRIBUTING.md](CONTRIBUTING.md)

When reporting an issue, please include your operating system, Minecraft version, usage mode, command, and error message. Do not publicly disclose your Microsoft account details, passwords, authentication tokens, or other personal information.

## Notes

- This is a personal, unofficial tool and is not affiliated with Mojang, Microsoft, Fabric, Modrinth, or Vanilla Tweaks.
- The resource pack downloader simulates browser interactions with the Vanilla Tweaks website. Changes to the website may cause it to stop working. Please do not schedule or repeatedly run downloads in a loop, to avoid placing unnecessary load on the website.
- The downloaded ZIP is generated by the Vanilla Tweaks website. It uses the same resource pack selection but does not include the custom names or icons created by the author of TaurusTweaks.

---

## License

The author's own source code and related documentation in this project are licensed under the **GNU General Public License v3.0 only (GPL-3.0-only)**. See the [LICENSE](LICENSE) file in the project root for the complete license terms.

You may use, study, modify, and distribute this project. If you distribute this project or derivative works, you must comply with the terms of GPL-3.0-only, including providing the corresponding source code and distributing GPL-covered derivative works under the same license terms.

### Third-Party Packages and External Content

This project does not relicense third-party packages, external website content, or works created by other authors under GPL-3.0-only. They remain subject to the respective licenses and terms of use provided by their original authors, maintainers, or sources.

- **Python packages and dependencies:** Subject to the licenses of each respective package.
- **Modrinth:** Mod files and project content are subject to the licenses specified by their respective mod authors.
- **Vanilla Tweaks:** Resource packs generated by the website and associated assets remain subject to their original licenses and the website's terms of use.
- **TaurusTweaks:** This project references `Selected Packs.txt` from its ZIP archives to prepare the resource pack selection lists. These lists and related content are not relicensed by this project.

When distributing this project, separately verify the licensing requirements of any third-party components, mods, resource packs, and data that are bundled or downloaded.
