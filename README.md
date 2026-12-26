<div align="center">

# ZeroVM

**One tool to install, run and manage macOS, Windows, Linux, BSD, Android and iOS virtual machines.**

[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](#legal-notes)
[![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#requirements)
[![Hosts](https://img.shields.io/badge/hosts-Linux%20%7C%20Windows%20%7C%20macOS-success)](#requirements)
[![Guests](https://img.shields.io/badge/guests-87%20systems-orange)](#supported-systems)
[![Dependencies](https://img.shields.io/badge/third--party%20packages-none-lightgrey)](#features)

**Languages:** English (this page) · [Türkçe](#türkçe)

</div>

ZeroVM is a thin management layer on top of [QEMU](https://www.qemu.org/). It sets up Docker / WSL2 / Homebrew for you, downloads the right image, picks free ports, creates disks and opens the machine's screen in your browser, so you never have to write a `docker run` or `qemu-system-*` command yourself.

It ships as **three files** (`zerovm_core.py`, `zerovm.py`, `zerovm_gui.py`) that share the same data folder:

| Front end | Start it with | Best for |
| --- | --- | --- |
| 🌐 **Web interface** | `python3 zerovm_gui.py` | Everyday use: sidebar, hardware panel, drag-and-drop file sharing, live log |
| ⌨️ **Terminal menu** | `python3 zerovm.py` | SSH sessions, headless hosts, scripting-like workflows |

> The interface is available in **English** (default) and **Turkish**. See [Language](#language).

---

## Table of contents

- [Features](#features)
- [Supported systems](#supported-systems)
- [How each system runs](#how-each-system-runs)
- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Server and homelab installation](#server-and-homelab-installation)
- [Using the web interface](#using-the-web-interface)
- [Using the terminal menu](#using-the-terminal-menu)
- [Accounts and sign-in](#accounts-and-sign-in)
- [Activity log](#activity-log)
- [Automatic backup](#automatic-backup)
- [How it works](#how-it-works)
- [Advanced QEMU hardware](#advanced-qemu-hardware)
- [Android and iOS notes](#android-and-ios-notes)
- [Data layout](#data-layout)
- [Ports and connections](#ports-and-connections)
- [Shared folders and file transfer](#shared-folders-and-file-transfer)
- [Snapshots, clones and backups](#snapshots-clones-and-backups)
- [OS logos](#os-logos)
- [Language](#language)
- [Configuration](#configuration)
- [Security notes](#security-notes)
- [Uninstalling](#uninstalling)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Project structure and development](#project-structure-and-development)
- [Legal notes](#legal-notes)

---

## Features

**Systems**

- 🧩 **87 operating systems in the catalog** (macOS, Windows, Linux, BSD, Android, iOS; x86 and ARM, 32 and 64-bit), plus any `.iso`, `.qcow2` or `.img` you can link to.
- 🕰️ **Retro and legacy guests**: Windows 95 to Server 2008 R2, macOS High Sierra to Catalina, and 32-bit x86 / ARM systems.
- 🍎 **Native macOS on Intel Macs**: installed macOS guests run directly under QEMU with Hypervisor.framework (`-accel hvf`) and a local noVNC/websockify server. If HVF/QEMU is missing, the disk is not installed yet or the native start fails, ZeroVM falls back to the Docker image.
- 🤖 **Android with real KVM acceleration** on Windows through WSL2 (`/dev/kvm` + QEMU + noVNC), with validated ISO downloads and mirrors.
- 📱 **iOS / iPadOS** in a native GPU window through [`vphone-windows`](https://github.com/atomsprout/vphone-windows), [`vphone-linux`](https://github.com/YahiaAngelo/vphone-linux) and [`qemu-ios`](https://github.com/mada-02/iOS-Emulator), including a *Safe Mode*.
- 🪟 **Windows 7 legacy compatibility**: Windows 7 Ultimate automatically uses `DISK_TYPE=ide`, `BOOT_MODE=windows_legacy` and `VERSION=7u`, which avoids missing CD/DVD/USB 3.0 driver errors during setup.
- 🧠 **Sensible limits for old systems**: 32-bit and legacy guests start with capped RAM and CPU defaults so they are not handed more than they can use.

**Management**

- ⚡ **Power control**: start, safe shutdown, restart, pause, resume, force shutdown.
- 🔧 **Hardware settings** per system: RAM, CPU cores, disk size (can be enlarged), ports, extra port forwarding, notes, display name, and [advanced QEMU devices](#advanced-qemu-hardware).
- 💾 **Snapshots**, **clones** and **`.tar` backups** with validated restore.
- 📂 **Shared folder** between host and guest, with drag-and-drop upload and download in the GUI.
- 🔌 **Connection choices**: noVNC in the browser, RDP for Windows guests, or a local VNC client.
- 🔀 **Automatic port selection**: ports already in use are skipped, so several systems can run side by side.
- 📊 **Live resource monitor** (allocated RAM, data disk usage, per-container CPU graph), container logs and image updates.
- 🧹 **Full uninstall** that removes containers, images, disks and every ZeroVM file.

**Setup and interface**

- 👋 **First-launch Welcome & Setup Wizard**: detects OS, CPU, RAM, GPU and virtualization/KVM, shows a dependency checklist (`✓` / `✗`), tells you which VMs will run smoothly on your hardware, lets you pick the ZeroVM folder with a native folder picker, shows live download progress bars and installs missing dependencies in a single flow (one UAC prompt on Windows; at most one reboot request, never asked again afterwards).
- 🛠️ **Automatic environment setup**: Docker, WSL2 + Ubuntu-22.04 + QEMU/OVMF/noVNC (Windows), required Linux packages (Ubuntu/Debian/Arch/Fedora/openSUSE/Alpine/Gentoo/NixOS), and Homebrew `qemu`, `novnc`, `websockify`, `freerdp` plus Docker Desktop (macOS).
- 🎨 **Refreshed, responsive web interface**: six themes, movable sidebar, action bar and log, panel order and column count, keyboard shortcuts and a mobile-width layout.
- 🌍 **Bilingual interface** (English / Türkçe) you can switch at any time.
- 🧪 **No third-party Python packages**: only the standard library.

## Supported systems

| Family | Versions |
| --- | --- |
| **macOS** | Tahoe (26, experimental), Sequoia (15), Sonoma (14), Ventura (13), Monterey (12), Big Sur (11); experimental: Catalina (10.15), Mojave (10.14), High Sierra (10.13) |
| **Windows 64-bit** | 11 Pro (x86-64 & ARM64), 10 Pro (x86-64 & ARM64), 10 LTSC, 8.1 Pro, 7 Ultimate, Vista Ultimate, XP Professional x64, Server 2008 R2, Server 2003 R2 |
| **Windows 32-bit** | 10 22H2, 8.1, 8, 7 Ultimate, Server 2003 R2, XP Professional, 2000 Professional, ME, 98, 95 |
| **Linux** (39) | **x86-64 (23):** Ubuntu Desktop/Server, Kubuntu, Xubuntu, Linux Mint, Zorin OS, Debian, Fedora, Arch Linux, CachyOS, Manjaro, Gentoo, NixOS, Kali Linux, Tails, openSUSE, MX Linux, AlmaLinux, Rocky Linux, CentOS, Slackware, Alpine, ZimaOS<br/>**ARM64 (10):** Ubuntu Desktop/Server, Debian, Fedora, Arch, Kali, openSUSE, AlmaLinux, Rocky, Alpine<br/>**x86 32-bit (4):** Alpine 3.24, Debian 12, Slackware 15.0, antiX 23.2<br/>**ARM 32-bit (2, experimental):** Alpine 3.24, Debian 12 |
| **BSD** | FreeBSD 15.1 (x86-64 & ARM64), OpenBSD 8.0 (x86-64 & ARM64), NetBSD 11.1 (x86-64); 32-bit x86: FreeBSD 14.4, OpenBSD 8.0, NetBSD 11.1 |
| **Android** | Bliss OS 16 (Android 13), 15 (12L), 14 (11), Android-x86 9.0, 8.1; 32-bit: Android-x86 9.0 |
| **iOS** | iOS 27 (iPhone 16 · `vphone`), iOS 27.1 (iPhone Duo · `vphone`), iPadOS 27 (iPad mini · `vphone`), iPhone OS / iOS 1–7 (`qemu-ios`) |
| **Custom** | Any direct `.iso`, `.qcow2` or `.img` download link |

Default disk sizes range from 8 GB (Windows 95, Alpine ARM 32-bit) to 64 GB (macOS, Windows 10/11). You can choose another size when creating a system and enlarge it later (see [Limitations](#limitations) for exceptions).

32-bit Windows 8, 8.1 and 10, Windows XP x64 and Server 2003 use ISOs from archive.org. 32-bit Windows 8 / 8.1 / 10 are installed by hand. 32-bit and legacy entries are new and have had limited testing.

Some systems print a login hint when started, for example Arch Linux (`arch` / `arch`) and Alpine, FreeBSD and NetBSD (`root`, no password).

## How each system runs

| Guest | Backend | Screen | Docker needed? |
| --- | --- | --- | --- |
| macOS 11–15, 26 | Intel Mac host with an installed disk: native QEMU + HVF. Otherwise [`dockurr/macos`](https://github.com/dockur/macos) | noVNC / VNC | Only for the first install and fallbacks |
| macOS 10.13–10.15 | [`sickcodes/docker-osx`](https://github.com/sickcodes/Docker-OSX), needs `/dev/kvm` | VNC client only (no password, localhost) | Yes |
| Windows | [`dockurr/windows`](https://github.com/dockur/windows) (x86-64), `dockurr/windows-arm` (ARM64) | noVNC, RDP | Yes |
| Linux, BSD, Custom (x86 32/64-bit, ARM64) | [`qemux/qemu`](https://github.com/qemus/qemu), `qemux/qemu-arm` (ARM64) | noVNC / VNC | Yes |
| ARM 32-bit (armv7) | `qemu-system-arm` installed on the host | Separate terminal window | No |
| Android | Windows host with WSL2 KVM: QEMU inside WSL2 + websockify/noVNC. Other hosts: `qemux/qemu` | noVNC / VNC | No on Windows with WSL2 KVM, otherwise yes |
| iOS | `vphone-windows` (Windows), `vphone-linux` (Linux/other), `qemu-ios` | Native window (Vulkan / OpenGL) | No |

```mermaid
flowchart LR
    GUI["zerovm_gui.py<br/>web interface"] --> CORE
    CLI["zerovm.py<br/>terminal menu"] --> CORE
    CORE{{"ZeroVM core<br/>ports · disks · config · snapshots"}}
    CORE --> D["Docker<br/>dockurr/macos · dockurr/windows(-arm) · qemux/qemu(-arm)"]
    CORE --> N["Native QEMU + HVF<br/>Intel macOS"]
    CORE --> W["WSL2 KVM + QEMU<br/>Android on Windows"]
    CORE --> I["vphone / qemu-ios<br/>iOS and iPadOS"]
    CORE --> O["docker-osx<br/>macOS 10.13 - 10.15"]
    CORE --> A["qemu-system-arm<br/>ARM 32-bit"]
```

## Requirements

**Host operating system**

- **Linux**: Ubuntu, Debian, Arch, Fedora, openSUSE and Alpine get automatic setup; Gentoo and NixOS get guided instructions.
- **Windows 10/11** with virtualization enabled in the BIOS/UEFI. ZeroVM sets up WSL2 and Docker Desktop for you.
- **macOS 11 or newer**. Intel Macs run installed macOS guests natively with Hypervisor.framework. QEMU, noVNC, websockify and FreeRDP are installed automatically through Homebrew.

| macOS host | macOS guest | Other guests |
| --- | --- | --- |
| Intel | Native QEMU + HVF with an installed disk; Docker for the first install and any fallback | Docker |
| Apple Silicon | Docker/TCG | Docker (`qemux/qemu-arm` for ARM64, `qemux/qemu` for x86-64) |

**Software**

- Python 3.8 or newer (no extra packages).
- Docker. ZeroVM can install and start it for you (see [Quick start](#quick-start)).
- Optional on Linux: `xfreerdp` / `remmina` for full-screen RDP with sound, `vncviewer` or `remmina` for local VNC. The web interface works without them.
- For ARM 32-bit guests: `qemu-system-arm` and `qemu-img` (`sudo apt install qemu-system-arm qemu-utils qemu-efi-arm`; on Windows install QEMU from qemu.org). On Linux a terminal emulator such as `xterm` is also needed.

**Hardware**

- A CPU with hardware virtualization (Intel VT-x / AMD-V). With `/dev/kvm` (or HVF on Intel Macs) systems run at near-native speed; without it ZeroVM falls back to slow software emulation and tells you so.
- Enough RAM and disk for the systems you want to run. By default a new system gets half of your RAM (2 to 8 GB, at least 4 GB for macOS and Windows) and half of your CPU cores (2 to 8).
- A broadband connection for the first start of each system: the OS image is downloaded then.

**What the Welcome wizard considers "smooth"**

| Guest | Recommended |
| --- | --- |
| Linux & BSD | KVM, 4 GB RAM, 2 CPU cores |
| Android | KVM, 8 GB RAM |
| Windows 10 / 11, macOS | KVM, 8 GB RAM, 4 CPU cores |
| iOS (`vphone` / `qemu-ios`) | 16 GB RAM, 8 CPU cores, a Vulkan-capable GPU |

## Quick start

1. Download `zerovm_core.py`, `zerovm.py` and `zerovm_gui.py` into the same folder.
2. Start the interface you prefer.

**Web interface**

```bash
python3 zerovm_gui.py
```

Your browser opens automatically on a private local address. On the first launch the **Welcome & First-Time Setup** screen checks your hardware and dependencies, lets you choose your language and ZeroVM folder and installs missing requirements with one click. Later launches go straight to your VMs; you can re-check dependencies any time under **Settings**.

**Terminal menu**

```bash
python3 zerovm.py
```

On Windows the terminal version asks for administrator permission by itself. On Linux it uses `sudo` where needed.

**Ubuntu Server / Homelab / Headless (TTY, no GUI)**

```bash
chmod +x install.sh
sudo ./install.sh --with-service --port 8090
```

- Installs only server dependencies (no X11/GUI packages), creates `zerovm` and `zerovm-web` commands, and optionally sets up a `zerovm-web.service` systemd unit accessible over your LAN.
- Direct CLI flags: `zerovm --list`, `zerovm --start <name> --lan`, `zerovm --stop <name>`, `zerovm --info <name>`.
- Headless web dashboard: `zerovm-web --host 0.0.0.0 --port 8090 --no-browser` (or `--token <secret>`).

3. Choose **New system**, pick a platform, processor (x86 / ARM), bits (32 / 64) and version, adjust RAM / CPU / disk if you like and press **Create**. The image downloads and the machine boots.

**After the first setup**

- **Mac / Windows / Desktop Linux**: after a fresh Docker installation on Linux, log out and back in so your user is in the `docker` group.
- **Windows**: restart the computer once and open Docker Desktop.
- **macOS**: run the setup once so Homebrew can provide QEMU, noVNC, websockify and FreeRDP. The first macOS installation has no installed disk, so it uses Docker; after it finishes, shut the system down and start it again to switch to native QEMU + HVF on Intel. Apple Silicon and non-macOS guests always use Docker.

## Server and homelab installation

ZeroVM automatically enters **headless / TTY mode** on Linux hosts when neither `DISPLAY` nor `WAYLAND_DISPLAY` is set (or when `ZEROVM_HEADLESS=1` / `--headless` is used): it skips X11/GUI packages (`freerdp*-x11`, `xterm`), never launches a local browser or `xdg-open` in your SSH session, defaults the LAN/Localhost prompt to LAN, and prints ready-to-use URLs and ports directly to the terminal.

### Automated Ubuntu Server / Homelab & Termux setup (`install.sh`)

**One-command automatic install (Linux Server):**
```bash
curl -fsSL https://raw.githubusercontent.com/burakceyy/zero-vm/main/install.sh | sudo bash -s -- --auto
```

**One-command automatic install (Android Termux):**
```bash
curl -fsSL https://raw.githubusercontent.com/burakceyy/zero-vm/main/install.sh | tr -d '\r' | bash -s -- --auto
```

**Or from a cloned repository:**
```bash
git clone https://github.com/burakceyy/zero-vm.git
cd zero-vm
chmod +x install.sh
sudo ./install.sh --auto --port 8090
```

What `install.sh` does (supports Ubuntu Server, Debian, Arch, Fedora, openSUSE, Alpine, and Android Termux):
- **Linux Servers:** Installs only headless dependencies (`python3`, `curl`, `docker.io`/`docker`, `qemu-kvm`, `qemu-utils`), enables/starts Docker, adds your user to `docker` and `kvm` groups, installs into `/opt/zerovm`, creates `/usr/local/bin/zerovm` and `/usr/local/bin/zerovm-web`, and (with `--auto` / `--with-service`) starts `zerovm-web.service` (`0.0.0.0:8090`) and opens the firewall port (`ufw` / `firewall-cmd`).
- **Android (Termux):** Automatically detects Termux, skips `sudo`/Docker, installs QEMU packages via `pkg`, creates `$PREFIX/bin/zerovm` and `$PREFIX/bin/zerovm-web`, and uses `/dev/kvm` automatically when rooted (`su`) or multi-threaded TCG otherwise.

### Managing VMs & Web UI from SSH / TTY

```bash
zerovm                            # Interactive TTY menu (LAN access by default)
zerovm --list                     # List installed VMs, states, and ports
zerovm --start ubuntu --lan       # Start a VM exposed on LAN (0.0.0.0)
zerovm --start ubuntu --local     # Start a VM bound to 127.0.0.1 only
zerovm --stop ubuntu              # Gracefully shut down a VM
zerovm --stop-all                 # Shut down all running VMs
zerovm --info ubuntu              # Show VM hardware, paths, and ports
zerovm --setup --yes              # Non-interactive host dependency check/setup
zerovm --web --lan --port 8090    # Launch Web GUI accessible over LAN / external network
zerovm --web --local --port 8090  # Launch Web GUI on localhost (for SSH tunneling)
zerovm --web-url                  # Show active systemd Web GUI status and URLs
zerovm --auto-backup              # Run due automatic backups for the signed-in account
zerovm --uninstall                # Completely uninstall ZeroVM (interactive confirmation)
```

### Headless Web Dashboard, HTTPS & Uninstalling

- **LAN mode (homelab):** The dashboard binds to `127.0.0.1` unless you pass `--host 0.0.0.0` (or set `ZEROVM_WEB_HOST`). A persistent `web_token` is saved in `settings.json` unless `--token` / `ZEROVM_WEB_TOKEN` is specified.
- **HTTPS by default:** The dashboard serves HTTPS using an auto-generated self-signed OpenSSL certificate. Pass `--ssl-cert <cert.pem> --ssl-key <key.pem>` (or `ZEROVM_SSL_CERT` / `ZEROVM_SSL_KEY`) for your own certificate, or `--http` only behind a TLS reverse proxy or SSH tunnel.
- **Local-only + SSH tunnel:** Keep `--host 127.0.0.1` (and `--local` on VMs) and forward the port from your workstation:
  ```bash
  ssh -L 8090:127.0.0.1:8090 -L 8006:127.0.0.1:8006 <user>@<server-ip>
  ```
- **Uninstall server binaries, service & aliases** (add `--purge` to also delete all VMs, containers, images, and data):
  ```bash
  sudo /opt/zerovm/install.sh --uninstall --purge
  ```

## Using the web interface

The window has three parts: a sidebar with your systems, the details of the selected system and a log panel at the bottom that shows what ZeroVM is doing.

**Sidebar**

- **New system**: create a system from the catalog or from a custom ISO link.
- A search box and the list of installed systems, each with a status dot (running, paused, off).
- **Restore from backup**: pick a `.tar` backup from your backups folder.
- **Tools** (collapsible): ZeroVM folder, Download logos, Logo folder, Delete logos, Resource monitor (administrator), Activity log and auto backup.
- **Settings**, **Uninstall completely**, **Exit**.
- 🎨 **Appearance** (next to the name): theme (Auto, Black, Synthwave, Forest, Sunset, Light), sidebar left/right, action bar top/bottom, log bottom/right/hidden, panel columns and panel order. Choices are stored in a browser cookie.
- **Shortcuts**: `/` search, `N` new system, `K` resource monitor.

**System page**

- **Start** opens the system in the browser (installing and booting it first if needed). **RDP / VNC** connects with a native client instead. For iOS guests the second option starts *Safe Mode*.
- **Shut down** is a safe ACPI shutdown (up to two minutes). **Restart** recreates the machine so changed settings take effect. **Pause** and **Resume** freeze and unfreeze it. **Force shut down** is the equivalent of pulling the plug.
- **Hardware** shows memory, CPU, disk usage and ports; **Settings** edits them, including the [advanced QEMU devices](#advanced-qemu-hardware).
- **Snapshots**: take, revert to and delete snapshots.
- **File sharing**: drag files onto the panel to send them to the guest; files the guest places in the shared folder can be downloaded.
- **Tools**: clone, back up, show logs, open the storage folder, update the image, clean up ISO files, delete the system.

Each account runs one long operation (install, clone, backup) at a time; other accounts are not blocked, except during setup or uninstall.

## Using the terminal menu

Everything the GUI does is also available from the numbered menu:

| Menu | Contents |
| --- | --- |
| **[1] System** | Install new, settings, clone, info, delete |
| **[2] Power** | Start, shut down, restart, pause, resume, force shut down, shut down all |
| **[3] Files** | Send to or receive from the shared folder, open it, how to mount it in the guest |
| **[4] Backup** | Create a backup, restore from a backup, automatic backup settings |
| **[5] Tools** | Open in browser, logs, resource usage, open storage folder, update image, clean up installation files, delete UI logos |
| **[6] Snapshot** | Take, revert, delete |
| **[7] Language** | Switch between Türkçe and English |
| **[8] Account** | Change display name, username or password, switch account or sign out. The administrator can also create, delete and reset accounts. Passwords need 12+ characters with upper and lower case, a digit and a symbol |
| **[9] Completely uninstall ZeroVM** | Administrator only. Removes everything (asks you to type `YES`) |

Prompts show defaults in brackets; press Enter to accept them. Yes/no questions accept `y` or `n` (the Turkish `e` / `h` and `EVET` also work). When you start a system, the terminal asks how to connect: browser (noVNC) or local VNC / RDP, and *Normal* or *Safe Mode* for iOS.

## Accounts and sign-in

The web panel and the terminal menu share the same accounts, and both ask for a username and password.

- **First account:** the browser asks for the access key printed by the server; the terminal simply asks you to create it. After that only the administrator (the first account) can add, delete or reset accounts.
- **Passwords:** 12 to 128 characters with upper and lower case, a digit and a symbol. Repeated wrong attempts are slowed down.
- **Separation:** each account sees only its own systems, backups, activity and live log, and runs its own long task. Deleting an account moves its systems and backups to the administrator.
- **Shared by everyone:** the computer's resources, Docker, the interface language and app settings.
- **Scripts:** set `ZEROVM_USER` and `ZEROVM_PASSWORD`.
- **Forgotten password:** `python3 zerovm_gui.py --reset-accounts` removes all accounts.

**HTTPS:** the panel uses a self-signed certificate created with OpenSSL (your browser warns once). Use `--ssl-cert` / `--ssl-key` for your own, or `--http` only behind a TLS proxy or SSH tunnel.

## Activity log

Sign-ins, account changes and system actions are recorded per account in `<data folder>/activity/<user>.jsonl`. Read your own log from **Tools → Activity log and auto backup** (web) or **Tools → Activity log** (terminal). Passwords are never written.

## Automatic backup

Off by default. Each account chooses an interval (1–720 hours) and how many copies to keep per system (1–30).

- Only powered-off systems are backed up; a running one is tried again later.
- Older **automatic** copies are removed after a new one succeeds. Manual backups are never removed.
- It runs while the web panel is open. Otherwise schedule `python3 zerovm.py --auto-backup` (cron / Task Scheduler) with the two environment variables above.
- Disk images are large; check free space before choosing many copies.

## How it works

For most systems ZeroVM runs one container named `zerovm-<id>` (for example `zerovm-windows_11`, `zerovm-linux_alpine_i386`). The Docker-based start is essentially:

```bash
docker run -d --name zerovm-<id> \
  -p 127.0.0.1:<web>:8006 \
  -p 127.0.0.1:<rdp or vnc>:<3389 or 5900> \
  -e RAM_SIZE=<n>G -e CPU_CORES=<n> -e DISK_SIZE=<n>G -e DISK_FMT=qcow2 -e AUDIO=Y \
  -e VERSION=<version>         # macOS and Windows images
  -e BOOT=<version or ISO URL> # Linux, BSD and custom systems
  -e ARGUMENTS="<extra qemu args>"  # only when advanced QEMU hardware is set
  -v <system folder>:/storage -v <shared folder>:/shared \
  --cap-add NET_ADMIN --stop-timeout 120 \
  [--device /dev/kvm | -e KVM=N] \
  <image>
```

- Disks are stored as `qcow2` inside the system's own folder, so a system is just a directory on your drive.
- All published ports are bound to `127.0.0.1` only, so nothing is exposed to your network.
- Starting a system that is already running just reconnects to it; ZeroVM never force-removes a running container.
- ZeroVM waits until the web console actually answers over HTTP before opening your browser, instead of only checking that the port is open.
- **Resumable & verified downloads**: ISO and tool downloads preserve `.part` files and resume via HTTP `Range` (`curl -C -`), verifying total size, HTML redirects, and format signatures (`CD001` ISO9660, ZIP CRC, `MZ` EXE). Direct `.iso` URLs (BSD / Custom) are downloaded on the host as `boot.iso`, and stopped Docker containers with matching settings are resumed with `docker start` instead of being recreated.
- **Docker Desktop recovery**: on Windows, hung Docker Desktop processes after quitting are detected and restarted cleanly, and the Windows autostart registry entry opens with `KEY_QUERY_VALUE | KEY_SET_VALUE` to avoid `WinError 5`.
- Linux hosts use `sudo docker` automatically when your user is not in the `docker` group.
- On Windows, KVM is checked inside WSL2; if it is missing you are told and can continue in slow mode.

**Native macOS (Intel + HVF)**

- A macOS guest with an installed disk is started directly by QEMU with `-accel hvf` and a local websockify/noVNC server.
- ZeroVM runs a temporary `dockurr/macos` container with a QEMU wrapper to capture the real command line, rewrites storage/shared paths, ports and the accelerator, starts QEMU itself and removes the temporary container. No Docker container is left for the native VM.
- If the native start fails, ZeroVM falls back to Docker without creating a Docker container first.
- Runtime state lives in the system folder as `qemu.pid`, `ws.pid`, `qmp.sock`, `native.args.json`, `qemu.log` and `ws.log`.
- Power actions use QMP (`stop`, `cont`, `system_powerdown`) and fall back to terminating the QEMU process. Logs come from `qemu.log`; resource usage is read from the QEMU process.

**Android on Windows (WSL2 KVM)**

- ZeroVM finds a WSL2 distro that exposes `/dev/kvm`, installs `qemu-system-x86`, `qemu-utils`, `ovmf`, `novnc` and `websockify` into it once, and runs `qemu-system-x86_64 -enable-kvm` there.
- websockify serves noVNC on the web port; QEMU's VNC display backs it. State files (`qemu.pid`, `ws.pid`, `wsl.pid`, `qemu.log`, `ws.log`) live in the system folder.

## Advanced QEMU hardware

Besides RAM, CPU and disk, every system exposes optional QEMU device choices. Leave a field on `auto` to use the image's default.

| Setting | Options |
| --- | --- |
| Disk controller | `virtio`, `scsi`, `ide`, `sata`, `nvme`, `usb` |
| Graphics card (VGA) | `virtio`, `vmware`, `std`, `qxl`, `cirrus`, `none` |
| Network card (NIC) | `virtio`, `e1000`, `e1000e`, `rtl8139`, `vmxnet3` |
| Boot mode | `uefi`, `legacy`, `windows`, `windows_legacy` |
| Machine / chipset | `q35`, `pc` |
| CPU type | `host`, `qemu64`, `max`, `kvm64` |
| USB controller | `qemu-xhci`, `usb-ehci`, `piix3-usb-uhci` |
| Sound card | `intel-hda`, `ac97`, `es1370`, `none` |
| Extra QEMU arguments | Free text appended to the command line |

Change them in the GUI under the system's **Settings** or in the terminal menu under System → Settings. Values are validated, and they take effect after the system is shut down and started again. Android systems default to the `vmware` display and UEFI boot, and the WSL2 QEMU path defaults to `q35`, `host` CPU, `qemu-xhci` USB and virtio disk/network.

> These are expert settings: an unsuitable combination (for example `nvme` on a guest without NVMe drivers) can stop a system from booting. Clear the field to go back to the default.

## Android and iOS notes

**Android**

- ISOs are downloaded directly and **verified** (ISO9660 signature, minimum size, HTML-redirect detection) and mirrors are tried when the primary link fails. The result is stored as `android.iso`; after installation the ISO is no longer needed.
- Bliss OS 16/15/14 and Android-x86 may need *No Hardware Acceleration* (or `nomodeset`) in the GRUB menu if the screen stays black; each system prints the exact hint when started.
- Network is user-mode NAT. Add port forwards in **Settings** for ADB or other services.

**iOS / iPadOS**

- iOS 27 / iPadOS 27 use the `vphone` backend (QEMU with Vulkan GPU). On Windows ZeroVM downloads and silently installs the latest `vphone-windows` release; on Linux it clones `vphone-linux` into `~/ZeroVM/tools`. `qemu-ios` is downloaded the same way on Windows for iOS 1–7.
- The first start opens the backend's setup wizard (WSL2 is used to build the iOS image). Create the virtual phone there, or import a `.zip`, then press **Start** in ZeroVM again once `Disk.img` exists in the system folder.
- **Safe Mode** starts `vphone` with `-Safe` (choose it as the second connection option) for hardware/GPU combinations that crash in normal mode.
- iPhone Duo can be folded and unfolded with `Ctrl+F`.
- iOS machines open a native window instead of a browser tab, so there is no noVNC address and no shared folder.
- iOS support is experimental and depends on third-party projects; 16 GB RAM, 8 CPU cores and a Vulkan GPU are recommended.

## Data layout

Everything ZeroVM stores lives in one folder, `~/ZeroVM` by default:

```
~/ZeroVM/
├── vms/            one folder per system: disk images, config.json
├── shared/         one folder per system, shared with the guest
├── snapshots/      one folder per system, one subfolder per snapshot
├── backups/        .tar backups
├── activity/       per-account activity logs
├── web-cert.pem    self-signed HTTPS certificate (with web-key.pem)
├── icons/          OS logos (.svg / .png / .webp / .jpg)
├── tools/          local iOS VM backends (vphone, qemu-ios) and their downloads
├── registry.json   which system lives where
├── settings.json   interface language & app defaults
├── .welcome_done   marker: welcome wizard completed
└── .env_ready      marker: environment setup finished
```

Accounts are stored outside this folder, in `~/.zerovm_accounts.json` (salted password hashes). A full uninstall does not remove that file.

Each system's `config.json` holds its hardware settings, ports, label, notes and image. ZeroVM writes `registry.json` atomically, and if it ever finds the file corrupt it renames it to `registry.json.bozuk-<timestamp>` instead of overwriting it.

Older versions kept data in scattered folders such as `~/zerovm_storage` and `~/web_os_storage`. On first start these are moved into `~/ZeroVM` automatically; nothing is overwritten if a name already exists.

## Ports and connections

Default web (noVNC) ports depend on the platform and are changed automatically when they are taken:

| Platform | Web | Second port |
| --- | --- | --- |
| macOS | 8006 | VNC 5900 |
| Windows | 8007 | RDP 3389 |
| Linux | 8008 | VNC 5901 |
| BSD | 8009 | VNC 5901 |
| Android | 8010 | VNC 5901 |
| iOS | none | Native GPU window (Vulkan / OpenGL) |
| Custom | 8011 | VNC 5901 |

macOS 10.13–10.15 publishes only a VNC port (from 5900). ARM 32-bit guests use user-mode networking and publish no ports.

When you create a system ZeroVM picks ports that no other installed system uses and that are free on your computer right now. You can change every port in **Settings** (allowed range 1024–65535) and add extra forwards such as `2222:22,8080:80` (host port : guest port), for example to reach an SSH server in the guest at `127.0.0.1:2222`.

**Connection modes**

- **Network access prompt (Localhost vs LAN)**: every time you start a VM, ZeroVM asks whether to bind ports to **Localhost only (`127.0.0.1`)** or **Open on Local Network (`0.0.0.0`)** so anyone connected to the same router can reach it at `http://<your-lan-ip>:<port>`. In LAN mode, ZeroVM automatically opens the required firewall ports (`netsh advfirewall` with UAC on Windows, `ufw` / `firewall-cmd` on Linux, `socketfilterfw` on macOS) and cleans up Windows rules when switching back to Localhost or deleting the VM.
- **Web browser (noVNC)**: works for every system except iOS. To hear sound in a Linux, BSD or macOS guest, open noVNC's *Settings → Advanced → Audio* in the browser tab.
- **Windows RDP**: the Windows images create the user `Docker` (password `admin`). ZeroVM opens `mstsc` on Windows, `xfreerdp` / `remmina` on Linux, or Windows App on macOS, with sound and clipboard. If the RDP service is not ready within about 25 seconds, it falls back to the browser.
- **Local VNC** (non-Windows guests): opens `remmina` or `vncviewer` when installed, otherwise falls back to the browser.

## Shared folders and file transfer

Each system has a folder on your computer, `~/ZeroVM/shared/<system id>`, that is mounted into the guest as `/shared`. In the GUI you can open that folder, drag files into the panel and download files the guest placed there. In the terminal menu use **Files**.

How to reach it from inside the guest:

| Guest | Command / location |
| --- | --- |
| Windows | Type `\\host.lan\Data` into File Explorer |
| Linux | `sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared` |
| macOS | Run `sudo -S mount_9p shared` in Terminal, then open it from Finder → Go → Computer |
| BSD | Not supported |
| Android | `su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"` |
| iOS | Not supported |
| macOS 10.13–10.15, ARM 32-bit | Not supported |

Systems that were started before sharing was enabled need one restart. Sharing can be switched off per system in **Settings**. Uploads never overwrite an existing file; a name like `file (1).txt` is used instead. Symbolic links are skipped when copying folders.

## Snapshots, clones and backups

All three work on the system's folder, so the system must be **shut down** first.

> ⚠️ **macOS 10.13–10.15:** the disk lives inside the Docker container, not in the system folder, so snapshots, clones and backups are not available for these systems. Deleting the system deletes the disk.

- **Snapshots** are full copies stored in `~/ZeroVM/snapshots/<id>/<name>`. Taking one is atomic (written to a temporary folder first). Reverting swaps the current folder for the snapshot copy and only deletes the old state after the swap succeeded.
- **Clones** create a new independent system (`<id>_klon1`, `_klon2`, ...) with your chosen name, its own free ports and no extra port forwards.
- **Backups** are uncompressed `.tar` archives (default folder `~/ZeroVM/backups`). Restoring validates the archive before extracting: only regular files and folders are accepted, path traversal is rejected, the settings must name a known ZeroVM image and an existing system is never overwritten.

Because these are plain copies, each snapshot, clone and backup needs as much free disk space as the system currently uses.

## OS logos

The GUI shows a letter badge for each system by default. To show real logos instead:

1. Click **Download logos** in the sidebar. ZeroVM downloads SVGs for any missing logo from public icon sets ([Simple Icons](https://simpleicons.org/), [Devicon](https://devicon.dev/), [Font Awesome Free](https://fontawesome.com/)) through the jsDelivr / Simple Icons CDNs. Dark logos are lightened so they stay visible in dark mode. Anything that cannot be found keeps its letter badge, and the log lists what was missed.
2. Or put your own files in `~/ZeroVM/icons` (**Logo folder** opens it). File names are the logo key, with a `.svg`, `.png`, `.webp` or `.jpg` extension.

Logo keys: `macos`, `windows`, `ubuntu`, `ubuntus`, `kubuntu`, `xubuntu`, `mint`, `zorin`, `debian`, `fedora`, `arch`, `cachy`, `manjaro`, `gentoo`, `nixos`, `kali`, `tails`, `suse`, `mx`, `alma`, `rocky`, `centos`, `slack`, `alpine`, `zima`, `freebsd`, `openbsd`, `netbsd`. Clones use the logo of the system they were cloned from.

Existing files are never replaced by the downloader. **Delete logos** (GUI) or **Delete UI logos** (terminal, Tools menu) removes them again. Logos are served to the page as sandboxed images with a restrictive content-security policy.

## Language

ZeroVM starts in **English**. Pick **Türkçe** in the sidebar selector (GUI) or in menu **[7] Language** (terminal) to switch. The choice is saved in `~/ZeroVM/settings.json` and used by both front ends from then on. The GUI reloads itself after switching. On the very first terminal launch you are asked to choose a language before anything else.

Output produced by Docker, QEMU and the guest systems themselves is not translated.

## Configuration

| Setting | How |
| --- | --- |
| Data folder | Set the `ZEROVM_HOME` environment variable, e.g. `ZEROVM_HOME=/data/zerovm python3 zerovm_gui.py`, or pick it in the Welcome wizard / **Settings** |
| App defaults (RAM, CPU, base port) | **Settings** in the GUI (`settings.json`) |
| Per-system hardware, ports, notes, name, QEMU devices | **Settings** in the GUI, or System → Settings in the terminal menu |
| Language | Sidebar selector / menu [7] |

Setting rules: RAM and CPU cannot exceed what your computer has; disks can only grow (up to 2048 GB); ports must be 1024–65535; port forwards use `host:guest` pairs. A system that is already running keeps its old settings until it is shut down and started again (**Restart** does both).

## Security notes

- The web interface listens on `127.0.0.1` unless you pass `--host`, uses HTTPS and requires sign-in. Requests with a different `Host` header are rejected, and changes need the session's `X-Token`.
- Do not share the access key or your password. On a LAN, anyone who can reach the panel sees the sign-in page.
- Virtual machine consoles are published on `127.0.0.1` only. Port forwards you add are also bound to `127.0.0.1`; expose them to your network yourself only if you understand the consequences.
- The default RDP account of the Windows images (`Docker` / `admin`) is meant for local use. Do not expose RDP to a network without changing it.
- On Windows hosts ZeroVM stores the RDP credentials in the Windows Credential Manager (`cmdkey`) so `mstsc` can connect without a prompt; the full uninstall removes that entry.
- Images are pulled from Docker Hub, the iOS backends from GitHub releases, and some legacy Windows ISOs from archive.org. These are third-party sources and ZeroVM does not verify their authenticity against the vendor. **Update image** pulls the newest version of the community image.
- Windows versions before 10 no longer receive security updates. Keep them on Localhost only.

## Uninstalling

- **Delete system** removes one system, its snapshots and its Docker container (if present), including native runtime files (`qemu.pid`, `ws.pid`, `qmp.sock`, `native.args.json`, `qemu.log`, `ws.log`).
- **Delete logos** removes only `~/ZeroVM/icons`.
- **Uninstall completely** (GUI sidebar, or terminal menu [9]) removes all ZeroVM containers and Docker images, every system disk (including custom locations) and native runtime files, shared files, snapshots, backups, logos, settings, the registry, the stored RDP credential and leftover folders from older versions. The terminal asks you to type `YES`; the GUI asks for confirmation.
  - If Docker is not running the files are still deleted; containers and images are skipped.
  - Files created by Docker as root are removed through a temporary container when your user cannot delete them.
  - Files in `~/ZeroVM` that ZeroVM did not create are left alone and the folder is kept.
- Docker, WSL2 and Docker Desktop themselves are **not** removed. Uninstall them with your system's normal tools if you want them gone.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| *"Docker is running but you lack access permission"* | Open **Settings → Check / Install Dependencies** once, then log out and back in so your user is in the `docker` group. |
| *"Docker not found"* | Open **Settings → Check / Install Dependencies** (GUI) or start the terminal version; both install Docker. On unsupported Linux distributions install Docker from your distribution's documentation. |
| Windows: Docker Desktop installed but nothing works | Restart the computer, open Docker Desktop once, wait until it says it is running, then start ZeroVM again. |
| Everything is very slow | KVM is off. On Linux make sure `/dev/kvm` exists and your user is in the `kvm` group (log out and in after setup). On Windows enable virtualization in the BIOS and nested virtualization for WSL2 (`.wslconfig`). On macOS, Docker/TCG is expected to be slow; native HVF on Intel is much faster. |
| *"Port … is unavailable, … will be used"* | Informational. Another program or system uses that port; ZeroVM chose the next free one. |
| The page does not open after a start | The first start downloads the OS image and can take several minutes. Check the log panel, or **Show logs** / `docker logs zerovm-<id>`. For a native macOS or WSL2 Android VM read `qemu.log` and `ws.log` in its system folder. |
| A system will not start after changing settings | Shut it down fully and start it again; new settings are applied when the machine is recreated. If you changed [advanced QEMU devices](#advanced-qemu-hardware), set them back to `auto` and try again. |
| RDP window does not open | Install `xfreerdp` (package `freerdp`) or `remmina` on Linux, or just use the browser connection. |
| No sound in the browser | Open noVNC's *Settings → Advanced → Audio* in the tab. |
| Delete / uninstall reports files that could not be removed | Close programs using the folder, start Docker so ZeroVM can remove root-owned files, then try again, or delete the listed folders manually. |
| A logo is missing after **Download logos** | Not every distribution has a logo in the public icon sets. Add your own file to `~/ZeroVM/icons` (see [OS logos](#os-logos)). |
| Android screen stays black / freezes on boot | In the GRUB menu choose **Advanced options → No Hardware Acceleration** (or press `e` and add `nomodeset`). |
| Android ISO download fails | ZeroVM validates every download and retries mirrors. Check your connection, then start the system again; a broken partial file is removed automatically. |
| iOS machine does not start | Make sure the backend was installed (see the log), that `Disk.img` exists in the system folder after the setup wizard, and try **Safe Mode**. A Vulkan-capable GPU is required for `vphone`. |
| macOS native start fails and falls back to Docker | Check that `sysctl -n kern.hv_support` prints `1`, that `qemu-system-x86_64 -accel help` includes `hvf`, and that an installed disk exists in `~/ZeroVM/vms/<id>/`. Read `qemu.log` / `ws.log` there. On Apple Silicon, Docker/TCG is the expected path for x86-64 guests. |
| noVNC page does not open but VNC works | Install `websockify` and `novnc` with Homebrew (`brew install websockify novnc`) and start the system again; otherwise ZeroVM opens the local VNC URL. |
| macOS install is slow | The first install has no installed disk, so Docker/TCG is used; after installation, shut down and restart to switch to native HVF on Intel. |
| Reusing an already downloaded ISO | Copy your `.iso` into the VM's storage folder (`~/ZeroVM/vms/<vm_id>/`) as `custom.iso` before starting. |

## Limitations

- Host support is Linux, Windows and macOS (x86-64 and ARM64). Cross-architecture emulation uses TCG and is much slower; 32-bit x86 guests on an x86-64 host use KVM. `dockurr/windows-arm` requires an ARM64 host or Docker binfmt/QEMU emulation.
- macOS 10.13–10.15 need KVM, have no web console or shared folder, and disk size and later hardware changes are not applied.
- ARM 32-bit guests are experimental: at most 2 GB RAM and 4 cores, no web screen, shared folder, port forwards or pause; **Shut down** terminates QEMU without a guest shutdown.
- Native macOS needs HVF, QEMU and an installed disk (larger than 512 MB) and is used only for macOS guests on Intel Macs. Everything else, including the installation phase and Apple Silicon, uses Docker. Dockerized macOS guests cannot pass `/dev/kvm`, so they run in TCG and are slow.
- Real KVM-accelerated Android needs Windows with a WSL2 distro that exposes `/dev/kvm`.
- iOS machines run in a native window, depend on third-party emulators and are experimental. They have no shared folder.
- Snapshots, clones and backups are full offline copies, not instant or incremental, and require the system to be off.
- Disks can only be enlarged, never shrunk.
- Shared folders are not available for BSD and iOS guests.
- Installing BSD systems and custom ISOs boots the installer from the ISO; you complete the operating system installation yourself. The installation media can be deleted afterwards with **Clean up ISO**, but only once the installation is fully finished.
- Only one long-running operation (install, clone, backup, ...) runs at a time.
- ZeroVM depends on the behaviour of third-party images; if one of them changes its options, a system may need an image update or a ZeroVM update.

## Project structure and development

```
zerovm_core.py  shared core logic (catalog, ports, disks, configs, snapshots,
                backups, QEMU/Docker/WSL2/HVF/iOS launchers, translations)
zerovm.py       terminal interface (imports zerovm_core)
zerovm_gui.py   web interface: HTTP server and single-page UI embedded as PAGE
                (imports zerovm_core)
```

Shared behaviour (such as `OS_CATALOG`, `QEMU_HW_FIELDS`, or launchers) lives in a single place in `zerovm_core.py`, while `zerovm.py` and `zerovm_gui.py` depend on it.

**Web server API** (sign-in uses a session cookie; `POST` requests also need the `X-Token` header)

| Request | Purpose |
| --- | --- |
| `GET /` | The single-page interface |
| `GET /api/state` | Systems, catalog, backups, busy flag, progress, log, logo list, QEMU hardware options |
| `GET /api/stats` | Per-container CPU / memory and data disk usage |
| `GET /api/activity` | Your activity log and auto backup settings |
| `POST /api/action` | `{action, id, data}`: create, web, rdp, stop, kill, pause, unpause, restart, delete, clone, snap_take, snap_restore, snap_delete, settings, save_app_settings, welcome_install, refresh_welcome, pick_home, reboot_pc, clear_log, backup, restore, logs, stats, update, cleanup, open_shared, open_storage, open_backups, open_home, open_icons, fetch_icons, delete_icons, set_lang, setup, uninstall, quit, auto_backup |
| `POST /upload?id=&name=` | Upload a file into a system's shared folder |
| `GET /download?id=&name=` | Download a file from a system's shared folder |
| `GET /icon?key=` | Serve a logo |

**Translations**

The source code is written with Turkish messages wrapped in `tr("...")`; the `EN` dictionary near the top of each file maps each Turkish text to its English version. English is shown by default, Turkish strings are shown when Turkish is selected, and any text missing from `EN` simply appears in Turkish. Messages with values use positional placeholders, for example `tr("[+] Restored: {}").format(name)`; keep the placeholders in the same order in the translation.

The web page has its own small dictionary, `EN_JS`, for the HTML and JavaScript texts: static text and attributes are translated by `trDom()` after every render, and dynamic strings go through `t()`.

To add a new text: write it in Turkish with `tr()` (or add it to the page markup), then add its English version to `EN` (or `EN_JS`). To add another language, add a code to `LANGS`, a dictionary for it and an option to the selectors.

**Testing tips**

- The core functions can be imported without side effects; set `ZEROVM_HOME` to a temporary folder to experiment safely.
- `python3 -c "import ast,sys; ast.parse(open('zerovm_gui.py', encoding='utf-8').read())"` is a quick syntax check; the embedded page script can be checked by extracting it and running `node --check`.

## Legal notes

ZeroVM is only a management tool. It does not contain, distribute or license any operating system.

- **Windows**: the images download Windows directly from Microsoft's servers (typically an evaluation edition). You are responsible for holding a valid license for continued use.
- **macOS**: Apple's license agreement allows macOS to run only on Apple-branded hardware. Check the terms that apply to you before using the macOS systems. Docker containers cannot pass `/dev/kvm` to QEMU, so Dockerized macOS guests run in software emulation (TCG) and are slow; native guests on Intel Macs use HVF and are much faster.
- **Android and iOS**: Android images come from the Bliss OS and Android-x86 projects. iOS machines rely on third-party emulator projects (`vphone-windows`, `vphone-linux`, `qemu-ios`) that have their own licenses; you are responsible for complying with Apple's terms for any iOS software you use.
- **Linux and BSD** distributions are downloaded from their official sources under their own licenses.
- **Legacy Windows ISOs** on archive.org are not distributed by Microsoft. Make sure you are licensed to use them.
- OS and distribution names and logos belong to their respective owners. Logos are not bundled with ZeroVM; they are downloaded on your request from public icon sets, or supplied by you, and are used only to label your own virtual machines.
- The Docker images used (`dockurr/macos`, `dockurr/windows`, `dockurr/windows-arm`, `qemux/qemu`, `qemux/qemu-arm`, `sickcodes/docker-osx`) are third-party projects with their own licenses and terms.

**License**: GPL-3.0

[↑ Türkçe sürüm aşağıda / Turkish version below](#türkçe)

---

<div align="center">

# Türkçe

**macOS, Windows, Linux, BSD, Android ve iOS sanal makinelerini tek yerden kurun, çalıştırın ve yönetin.**

**Diller:** [English](#zerovm) · Türkçe (bu bölüm)

</div>

ZeroVM, [QEMU](https://www.qemu.org/) üzerine kurulu ince bir yönetim katmanıdır. Docker / WSL2 / Homebrew kurulumunu yapar, doğru imajı indirir, boş portları seçer, diskleri oluşturur ve makinenin ekranını tarayıcınızda açar; yani tek bir `docker run` ya da `qemu-system-*` komutu yazmanız gerekmez.

Aynı veri klasörünü paylaşan **üç dosyadan** (`zerovm_core.py`, `zerovm.py`, `zerovm_gui.py`) oluşur:

| Arayüz | Başlatma | En uygun olduğu durum |
| --- | --- | --- |
| 🌐 **Web arayüzü** | `python3 zerovm_gui.py` | Günlük kullanım: kenar çubuğu, donanım paneli, sürükle-bırak dosya paylaşımı, canlı günlük |
| ⌨️ **Terminal menüsü** | `python3 zerovm.py` | SSH oturumları, ekransız sunucular |

> Arayüz **İngilizce** (varsayılan) ve **Türkçe** olarak kullanılabilir. Bkz. [Dil](#dil).

## İçindekiler

- [Özellikler](#özellikler)
- [Desteklenen sistemler](#desteklenen-sistemler)
- [Her sistem nasıl çalışır](#her-sistem-nasıl-çalışır)
- [Gereksinimler](#gereksinimler)
- [Hızlı başlangıç](#hızlı-başlangıç)
- [Sunucu ve homelab kurulumu](#sunucu-ve-homelab-kurulumu)
- [Web arayüzünü kullanma](#web-arayüzünü-kullanma)
- [Terminal menüsünü kullanma](#terminal-menüsünü-kullanma)
- [Hesaplar ve giriş](#hesaplar-ve-giriş)
- [İşlem kaydı](#işlem-kaydı)
- [Otomatik yedek](#otomatik-yedek)
- [Nasıl çalışır](#nasıl-çalışır)
- [Gelişmiş QEMU donanımı](#gelişmiş-qemu-donanımı)
- [Android ve iOS notları](#android-ve-ios-notları)
- [Veri düzeni](#veri-düzeni)
- [Portlar ve bağlantılar](#portlar-ve-bağlantılar)
- [Paylaşımlı klasörler ve dosya aktarımı](#paylaşımlı-klasörler-ve-dosya-aktarımı)
- [Anlık görüntü, klon ve yedek](#anlık-görüntü-klon-ve-yedek)
- [İşletim sistemi logoları](#işletim-sistemi-logoları)
- [Dil](#dil)
- [Yapılandırma](#yapılandırma)
- [Güvenlik notları](#güvenlik-notları)
- [Kaldırma](#kaldırma)
- [Sorun giderme](#sorun-giderme)
- [Sınırlamalar](#sınırlamalar)
- [Proje yapısı ve geliştirme](#proje-yapısı-ve-geliştirme)
- [Hukuki notlar](#hukuki-notlar)

## Özellikler

**Sistemler**

- 🧩 **Katalogda 87 işletim sistemi** (macOS, Windows, Linux, BSD, Android, iOS; x86 ve ARM, 32 ve 64-bit); ayrıca bağlantısını verebildiğiniz her `.iso`, `.qcow2` veya `.img`.
- 🕰️ **Retro ve eski sistemler**: Windows 95'ten Server 2008 R2'ye, macOS High Sierra'dan Catalina'ya ve 32-bit x86 / ARM sistemleri.
- 🍎 **Intel Mac'te yerel macOS**: kurulu macOS makineleri Hypervisor.framework ile (`-accel hvf`) doğrudan QEMU üzerinde ve yerel noVNC/websockify ile çalışır. HVF/QEMU yoksa, disk henüz kurulu değilse ya da yerel başlatma başarısız olursa ZeroVM Docker imajına düşer.
- 🤖 **Gerçek KVM hızlandırmalı Android**: Windows'ta WSL2 üzerinden (`/dev/kvm` + QEMU + noVNC); ISO indirmeleri doğrulanır ve yedek bağlantılar denenir.
- 📱 **iOS / iPadOS**: yerel GPU penceresinde [`vphone-windows`](https://github.com/atomsprout/vphone-windows), [`vphone-linux`](https://github.com/YahiaAngelo/vphone-linux) ve [`qemu-ios`](https://github.com/mada-02/iOS-Emulator) ile; *Güvenli Mod* dahil.
- 🪟 **Windows 7 Legacy uyumluluğu**: Windows 7 Ultimate, kurulumda eksik CD/DVD/USB 3.0 sürücüsü hatalarını önlemek için otomatik olarak `DISK_TYPE=ide`, `BOOT_MODE=windows_legacy` ve `VERSION=7u` kullanır.
- 🧠 **Eski sistemler için uygun sınırlar**: 32-bit ve eski sistemler, kullanabileceklerinden fazlası verilmesin diye sınırlı RAM ve CPU varsayılanlarıyla başlar.

**Yönetim**

- ⚡ **Güç kontrolü**: başlat, güvenli kapat, yeniden başlat, duraklat, devam ettir, zorla kapat.
- 🔧 Sistem başına **donanım ayarları**: RAM, CPU çekirdeği, disk boyutu (büyütülebilir), portlar, ek port yönlendirme, not, görünen ad ve [gelişmiş QEMU aygıtları](#gelişmiş-qemu-donanımı).
- 💾 **Anlık görüntüler**, **klonlar** ve doğrulamalı geri yüklenen **`.tar` yedekleri**.
- 📂 Bilgisayar ile sanal sistem arasında **paylaşımlı klasör**; GUI'de sürükle-bırak ile yükleme ve indirme.
- 🔌 **Bağlantı seçenekleri**: tarayıcıda noVNC, Windows için RDP ya da yerel VNC istemcisi.
- 🔀 **Otomatik port seçimi**: kullanılan portlar atlanır, birden fazla sistem yan yana çalışabilir.
- 📊 **Canlı kaynak izleme** (ayrılan RAM, veri diski doluluğu, konteyner başına CPU grafiği), konteyner günlükleri ve imaj güncelleme.
- 🧹 Konteynerleri, imajları, diskleri ve tüm ZeroVM dosyalarını silen **tam kaldırma**.

**Kurulum ve arayüz**

- 👋 **İlk açılış Karşılama ve Kurulum Sihirbazı**: işletim sistemi, CPU, RAM, GPU ve sanallaştırma/KVM bilgilerini algılar, bağımlılık listesini (`✓` / `✗`) gösterir, donanımınızda hangi VM'lerin akıcı çalışacağını söyler, ZeroVM klasörünü dosya gezginiyle seçtirir, canlı indirme çubukları gösterir ve eksik bağımlılıkları tek akışta kurar (Windows'ta tek UAC onayı; en fazla bir kez yeniden başlatma isteği, sonra bir daha sormaz).
- 🛠️ **Otomatik ortam kurulumu**: Docker, WSL2 + Ubuntu-22.04 + QEMU/OVMF/noVNC (Windows), gerekli Linux paketleri (Ubuntu/Debian/Arch/Fedora/openSUSE/Alpine/Gentoo/NixOS) ve Homebrew `qemu`, `novnc`, `websockify`, `freerdp` ile Docker Desktop (macOS).
- 🎨 **Yenilenen, duyarlı web arayüzü**: altı tema, taşınabilir kenar çubuğu, düğme çubuğu ve günlük, panel sırası ve sütun sayısı, klavye kısayolları ve mobil genişlik düzeni.
- 🌍 İstediğiniz an değiştirilebilen **iki dilli arayüz** (English / Türkçe).
- 🧪 **Üçüncü taraf Python paketi yok**: yalnızca standart kütüphane.

## Desteklenen sistemler

| Aile | Sürümler |
| --- | --- |
| **macOS** | Tahoe (26, deneysel), Sequoia (15), Sonoma (14), Ventura (13), Monterey (12), Big Sur (11); deneysel: Catalina (10.15), Mojave (10.14), High Sierra (10.13) |
| **Windows 64-bit** | 11 Pro (x86-64 ve ARM64), 10 Pro (x86-64 ve ARM64), 10 LTSC, 8.1 Pro, 7 Ultimate, Vista Ultimate, XP Professional x64, Server 2008 R2, Server 2003 R2 |
| **Windows 32-bit** | 10 22H2, 8.1, 8, 7 Ultimate, Server 2003 R2, XP Professional, 2000 Professional, ME, 98, 95 |
| **Linux** (39) | **x86-64 (23):** Ubuntu Desktop/Server, Kubuntu, Xubuntu, Linux Mint, Zorin OS, Debian, Fedora, Arch Linux, CachyOS, Manjaro, Gentoo, NixOS, Kali Linux, Tails, openSUSE, MX Linux, AlmaLinux, Rocky Linux, CentOS, Slackware, Alpine, ZimaOS<br/>**ARM64 (10):** Ubuntu Desktop/Server, Debian, Fedora, Arch, Kali, openSUSE, AlmaLinux, Rocky, Alpine<br/>**x86 32-bit (4):** Alpine 3.24, Debian 12, Slackware 15.0, antiX 23.2<br/>**ARM 32-bit (2, deneysel):** Alpine 3.24, Debian 12 |
| **BSD** | FreeBSD 15.1 (x86-64 ve ARM64), OpenBSD 8.0 (x86-64 ve ARM64), NetBSD 11.1 (x86-64); 32-bit x86: FreeBSD 14.4, OpenBSD 8.0, NetBSD 11.1 |
| **Android** | Bliss OS 16 (Android 13), 15 (12L), 14 (11), Android-x86 9.0, 8.1; 32-bit: Android-x86 9.0 |
| **iOS** | iOS 27 (iPhone 16 · `vphone`), iOS 27.1 (iPhone Duo · `vphone`), iPadOS 27 (iPad mini · `vphone`), iPhone OS / iOS 1–7 (`qemu-ios`) |
| **Özel** | Doğrudan indirilebilen herhangi bir `.iso`, `.qcow2` veya `.img` bağlantısı |

Varsayılan disk boyutları 8 GB (Windows 95, Alpine ARM 32-bit) ile 64 GB (macOS, Windows 10/11) arasındadır. Sistemi oluştururken farklı bir boyut seçebilir, sonradan büyütebilirsiniz (istisnalar için [Sınırlamalar](#sınırlamalar)).

32-bit Windows 8, 8.1 ve 10, Windows XP x64 ve Server 2003, archive.org'daki ISO'ları kullanır. 32-bit Windows 8 / 8.1 / 10 elle kurulur. 32-bit ve eski sistem girdileri yenidir ve sınırlı test edilmiştir.

Bazı sistemler başlatılırken giriş ipucu yazdırır; örneğin Arch Linux (`arch` / `arch`) ile Alpine, FreeBSD ve NetBSD (`root`, şifresiz).

## Her sistem nasıl çalışır

| Sistem | Altyapı | Ekran | Docker gerekir mi? |
| --- | --- | --- | --- |
| macOS 11–15, 26 | Kurulu diski olan Intel Mac ana sistemde yerel QEMU + HVF. Aksi halde [`dockurr/macos`](https://github.com/dockur/macos) | noVNC / VNC | Yalnızca ilk kurulum ve düşme durumlarında |
| macOS 10.13–10.15 | [`sickcodes/docker-osx`](https://github.com/sickcodes/Docker-OSX), `/dev/kvm` gerekir | Yalnızca VNC istemcisi (parolasız, localhost) | Evet |
| Windows | [`dockurr/windows`](https://github.com/dockur/windows) (x86-64), `dockurr/windows-arm` (ARM64) | noVNC, RDP | Evet |
| Linux, BSD, Özel (x86 32/64-bit, ARM64) | [`qemux/qemu`](https://github.com/qemus/qemu), `qemux/qemu-arm` (ARM64) | noVNC / VNC | Evet |
| ARM 32-bit (armv7) | Ana sisteme kurulu `qemu-system-arm` | Ayrı terminal penceresi | Hayır |
| Android | WSL2 KVM'li Windows'ta WSL2 içinde QEMU + websockify/noVNC. Diğer ana sistemlerde `qemux/qemu` | noVNC / VNC | WSL2 KVM'li Windows'ta hayır, diğerlerinde evet |
| iOS | `vphone-windows` (Windows), `vphone-linux` (Linux/diğer), `qemu-ios` | Yerel pencere (Vulkan / OpenGL) | Hayır |

```mermaid
flowchart LR
    GUI["zerovm_gui.py<br/>web arayüzü"] --> CORE
    CLI["zerovm.py<br/>terminal menüsü"] --> CORE
    CORE{{"ZeroVM çekirdeği<br/>portlar · diskler · ayarlar · anlık görüntüler"}}
    CORE --> D["Docker<br/>dockurr/macos · dockurr/windows(-arm) · qemux/qemu(-arm)"]
    CORE --> N["Yerel QEMU + HVF<br/>Intel macOS"]
    CORE --> W["WSL2 KVM + QEMU<br/>Windows'ta Android"]
    CORE --> I["vphone / qemu-ios<br/>iOS ve iPadOS"]
    CORE --> O["docker-osx<br/>macOS 10.13 - 10.15"]
    CORE --> A["qemu-system-arm<br/>ARM 32-bit"]
```

## Gereksinimler

**Ana sistem (host)**

- **Linux**: Ubuntu, Debian, Arch, Fedora, openSUSE ve Alpine'da otomatik kurulum vardır; Gentoo ve NixOS'ta yönlendirmeli kurulum sunulur.
- BIOS/UEFI'de sanallaştırma açık **Windows 10/11**. WSL2 ve Docker Desktop'ı ZeroVM sizin için kurar.
- **macOS 11 ve üzeri**. Intel Mac'ler kurulu macOS makinelerini Hypervisor.framework ile yerel çalıştırır. QEMU, noVNC, websockify ve FreeRDP Homebrew ile otomatik kurulur.

| macOS ana sistem | macOS makinesi | Diğer sistemler |
| --- | --- | --- |
| Intel | Kurulu disk varsa yerel QEMU + HVF; ilk kurulum ve düşürme durumunda Docker | Docker |
| Apple Silicon | Docker/TCG | Docker (ARM64 için `qemux/qemu-arm`, x86-64 için `qemux/qemu`) |

**Yazılım**

- Python 3.8 veya üstü (ek paket gerekmez).
- Docker. ZeroVM sizin için kurup başlatabilir (bkz. [Hızlı başlangıç](#hızlı-başlangıç)).
- Linux'ta isteğe bağlı: sesli tam ekran RDP için `xfreerdp` / `remmina`, yerel VNC için `vncviewer` veya `remmina`. Web arayüzü bunlarsız da çalışır.
- ARM 32-bit sistemler için: `qemu-system-arm` ve `qemu-img` (`sudo apt install qemu-system-arm qemu-utils qemu-efi-arm`; Windows'ta qemu.org'dan QEMU kurun). Linux'ta ayrıca `xterm` gibi bir terminal uygulaması gerekir.

**Donanım**

- Donanım sanallaştırmalı bir işlemci (Intel VT-x / AMD-V). `/dev/kvm` (Intel Mac'te HVF) varsa sistemler neredeyse yerel hızda çalışır; yoksa ZeroVM yavaş yazılım emülasyonuna geçer ve bunu size söyler.
- Çalıştırmak istediğiniz sistemler için yeterli RAM ve disk. Varsayılan olarak yeni bir sisteme RAM'inizin yarısı (2 ile 8 GB arası; macOS ve Windows için en az 4 GB) ve CPU çekirdeklerinizin yarısı (2 ile 8) verilir.
- Her sistemin ilk açılışı için internet bağlantısı: işletim sistemi imajı o sırada indirilir.

**Karşılama sihirbazının "akıcı" saydığı değerler**

| Sistem | Önerilen |
| --- | --- |
| Linux ve BSD | KVM, 4 GB RAM, 2 CPU çekirdeği |
| Android | KVM, 8 GB RAM |
| Windows 10 / 11, macOS | KVM, 8 GB RAM, 4 CPU çekirdeği |
| iOS (`vphone` / `qemu-ios`) | 16 GB RAM, 8 CPU çekirdeği, Vulkan destekli GPU |

## Hızlı başlangıç

1. `zerovm_core.py`, `zerovm.py` ve `zerovm_gui.py` dosyalarını aynı klasöre indirin (sunucu kurulumu için `install.sh` dosyasını da ekleyin).
2. Tercih ettiğiniz arayüzü başlatın.

**Web arayüzü**

```bash
python3 zerovm_gui.py
```

Tarayıcınız özel bir yerel adreste otomatik açılır. İlk açılışta **Karşılama ve İlk Kurulum** ekranı donanımınızı ve bağımlılıklarınızı kontrol eder, dil ve ZeroVM klasörünü seçtirir ve eksikleri tek tıkla kurar. Sonraki açılışlarda doğrudan sanal makineler açılır; bağımlılıkları istediğiniz zaman **Ayarlar** içinden yeniden kontrol edebilirsiniz.

**Terminal menüsü**

```bash
python3 zerovm.py
```

Windows'ta terminal sürümü yönetici iznini kendisi ister. Linux'ta gerektiğinde `sudo` kullanır.

**Ubuntu Server / Homelab / GUI Olmayan (TTY) Sistemler**

```bash
chmod +x install.sh
sudo ./install.sh --with-service --port 8090
```

- Yalnızca sunucu bağımlılıklarını kurar (X11/GUI paketleri yüklemez), `zerovm` ve `zerovm-web` komutlarını ekler ve isteğe bağlı olarak yerel ağdan (LAN) erişilebilen `zerovm-web.service` systemd servisini kurar.
- Doğrudan CLI parametreleri: `zerovm --list`, `zerovm --start <ad> --lan`, `zerovm --stop <ad>`, `zerovm --info <ad>`.
- Başsız (headless) web paneli: `zerovm-web --host 0.0.0.0 --port 8090 --no-browser` (veya `--token <gizli_anahtar>`).

3. **Yeni sistem**'i seçin; platformu, işlemciyi (x86 / ARM), biti (32 / 64) ve sürümü belirleyin, isterseniz RAM / CPU / disk değerlerini değiştirin ve **Oluştur**'a basın. İmaj iner ve makine açılır.

**İlk kurulumdan sonra**

- **Linux**: Docker'ı yeni kurduysanız oturumu kapatıp açın (kullanıcınızın `docker` grubuna girmesi için).
- **Windows**: bilgisayarı bir kez yeniden başlatın ve Docker Desktop'ı açın.
- **macOS**: kurulumu bir kez çalıştırın ki Homebrew QEMU, noVNC, websockify ve FreeRDP sağlasın. İlk macOS kurulumunda kurulu disk olmadığı için Docker kullanılır; kurulum bittikten sonra sistemi kapatıp yeniden başlatarak Intel'de yerel QEMU + HVF'ye geçin. Apple Silicon'da ve macOS dışı sistemlerde her zaman Docker kullanılır.

## Sunucu ve homelab kurulumu

ZeroVM, Linux üzerinde `DISPLAY` veya `WAYLAND_DISPLAY` bulunmadığında (ya da `ZEROVM_HEADLESS=1` / `--headless` kullanıldığında) otomatik olarak **başsız (headless / TTY) moda** geçer: X11/GUI paketlerini (`freerdp*-x11`, `xterm`) kurmaz, SSH oturumunda tarayıcı veya `xdg-open` açmaya çalışmaz, LAN/Localhost sorusunda varsayılan olarak LAN'ı seçer ve bağlantı adreslerini doğrudan terminale yazar.

### Ubuntu Server / Homelab ve Termux otomatik kurulum (`install.sh`)

**Tek komutla otomatik kurulum (Linux Sunucu):**
```bash
curl -fsSL https://raw.githubusercontent.com/burakceyy/zero-vm/main/install.sh | sudo bash -s -- --auto
```

**Tek komutla otomatik kurulum (Android Termux):**
```bash
curl -fsSL https://raw.githubusercontent.com/burakceyy/zero-vm/main/install.sh | tr -d '\r' | bash -s -- --auto
```

**Veya klonlanmış repodan:**
```bash
git clone https://github.com/burakceyy/zero-vm.git
cd zero-vm
chmod +x install.sh
sudo ./install.sh --auto --port 8090
```

`install.sh` betiğinin yaptıkları (Ubuntu Server, Debian, Arch, Fedora, openSUSE, Alpine ve Android Termux destekler):
- **Linux Sunucular:** Yalnızca sunucu bağımlılıklarını kurar (`python3`, `curl`, `docker.io`/`docker`, `qemu-kvm`, `qemu-utils`), Docker'ı başlatır, kullanıcınızı `docker` ve `kvm` gruplarına ekler, `/opt/zerovm` altına kurulum yapar, `/usr/local/bin/zerovm` ve `/usr/local/bin/zerovm-web` komutlarını oluşturur ve (`--auto` / `--with-service` ile) `zerovm-web.service` servisini (`0.0.0.0:8090`) başlatıp güvenlik duvarı portunu (`ufw` / `firewall-cmd`) açar.
- **Android (Termux):** Termux'u otomatik algılar, `sudo`/Docker aramaz, `pkg` ile QEMU paketlerini kurar, `$PREFIX/bin/zerovm` ve `$PREFIX/bin/zerovm-web` komutlarını oluşturur; cihaz rootluysa `/dev/kvm` hızlandırmasını, değilse çok çekirdekli TCG emülasyonunu kullanır.

### SSH / TTY üzerinden yönetim ve Web GUI

```bash
zerovm                            # Etkileşimli TTY menüsü (varsayılan: LAN erişimi)
zerovm --list                     # Kurulu sanal makineleri, durumları ve portları listeler
zerovm --start ubuntu --lan       # Sanal makineyi LAN'a açık (0.0.0.0) başlatır
zerovm --start ubuntu --local     # Sanal makineyi yalnızca 127.0.0.1 üzerinde başlatır
zerovm --stop ubuntu              # Sanal makineyi güvenli şekilde kapatır
zerovm --stop-all                 # Çalışan tüm sanal makineleri kapatır
zerovm --info ubuntu              # Donanım, dizin ve port bilgilerini gösterir
zerovm --setup --yes              # Etkileşimsiz bağımlılık kontrolü ve kurulumu yapar
zerovm --web --lan --port 8090    # Web arayüzünü LAN / başka ağdan erişime açar
zerovm --web --local --port 8090  # Web arayüzünü yalnızca localhost'ta başlatır (SSH tüneli için)
zerovm --web-url                  # Aktif systemd Web GUI durumunu ve adreslerini gösterir
zerovm --auto-backup              # Giriş yapan hesap için zamanı gelen otomatik yedekleri alır
zerovm --uninstall                # ZeroVM'i tamamen kaldırır (onay ister; -y ile onaysız)
```

### Headless Web Paneli, HTTPS ve Kaldırma

- **LAN modu (homelab):** `--host 0.0.0.0` verilmedikçe (veya `ZEROVM_WEB_HOST` ayarlanmadıkça) panel yalnızca `127.0.0.1` dinler. `--token` / `ZEROVM_WEB_TOKEN` verilmediğinde kalıcı `web_token` değeri `settings.json` içinde saklanır.
- **Varsayılan HTTPS:** Panel, OpenSSL ile otomatik oluşturulan kendinden imzalı sertifika üzerinden HTTPS ile sunulur. Kendi sertifikanız için `--ssl-cert <cert.pem> --ssl-key <key.pem>` (veya `ZEROVM_SSL_CERT` / `ZEROVM_SSL_KEY`), yalnızca bir TLS ters vekili veya SSH tüneli arkasındaysanız `--http` kullanın.
- **Yalnızca Localhost + SSH tüneli:** `--host 127.0.0.1` (ve VM'lerde `--local`) kullanıp kendi bilgisayarınızdan port yönlendirmesi yapabilirsiniz:
  ```bash
  ssh -L 8090:127.0.0.1:8090 -L 8006:127.0.0.1:8006 <kullanici>@<sunucu-ip>
  ```
- **Tam kaldırma** (`--purge` ile tüm VM'ler, konteynerler, imajlar, alias'lar ve veri klasörü dahil silinir):
  ```bash
  sudo /opt/zerovm/install.sh --uninstall --purge
  ```

## Web arayüzünü kullanma

Pencerenin üç bölümü vardır: sistemlerinizin listelendiği kenar çubuğu, seçili sistemin ayrıntıları ve altta ZeroVM'in ne yaptığını gösteren günlük paneli.

**Kenar çubuğu**

- **Yeni sistem**: katalogdan ya da özel bir ISO bağlantısından sistem oluşturur.
- Arama kutusu ve kurulu sistemlerin listesi; her birinin durum noktası vardır (çalışıyor, duraklatıldı, kapalı).
- **Yedekten geri yükle**: yedekler klasörünüzden bir `.tar` yedeği seçip geri yükler.
- **Araçlar** (açılır bölüm): ZeroVM klasörü, Logoları indir, Logo klasörü, Logoları sil, Kaynak izleme (yönetici), İşlem kaydı ve otomatik yedek.
- **Ayarlar**, **Tamamen kaldır**, **Çıkış**.
- 🎨 **Görünüm** (adın yanında): tema (Otomatik, Siyah, Synthwave, Orman, Gün batımı, Açık), kenar çubuğu solda/sağda, düğme çubuğu üstte/altta, günlük altta/sağda/gizli, panel sütunu ve panel sırası. Seçimler tarayıcı çerezinde saklanır.
- **Kısayollar**: `/` ara, `N` yeni sistem, `K` kaynak izleme.

**Sistem sayfası**

- **Başlat** sistemi tarayıcıda açar (gerekirse önce kurar ve açar). **RDP / VNC** bunun yerine yerel bir istemciyle bağlanır; iOS makinelerinde ikinci seçenek *Güvenli Mod*'u başlatır.
- **Kapat** güvenli (ACPI) kapatmadır, en fazla iki dakika sürebilir. **Yeniden başlat** makineyi yeniden oluşturur; değişen ayarlar böylece uygulanır. **Duraklat** ve **Devam ettir** sistemi dondurur ve çözer. **Zorla kapat** fişi çekmekle aynıdır.
- **Donanım** bellek, işlemci, disk kullanımı ve portları gösterir; **Ayarlar** bunları, [gelişmiş QEMU aygıtları](#gelişmiş-qemu-donanımı) dahil, düzenler.
- **Anlık görüntüler**: anlık görüntü alır, geri döner ve siler.
- **Dosya paylaşımı**: dosyaları panele sürükleyerek sanal sisteme gönderirsiniz; sistemin içinden paylaşım klasörüne koyduğunuz dosyaları indirebilirsiniz.
- **Araçlar**: klonla, yedek al, günlükleri göster, depolama klasörünü aç, imajı güncelle, ISO dosyalarını temizle, sistemi sil.

Her hesap aynı anda tek uzun işlem (kurulum, klonlama, yedekleme) yürütür; ortam kurulumu ve kaldırma dışında diğer hesaplar beklemez.

## Terminal menüsünü kullanma

GUI'nin yaptığı her şey numaralı menüden de yapılabilir:

| Menü | İçerik |
| --- | --- |
| **[1] Sistem** | Yeni kur, ayarlar, klonla, bilgi, sil |
| **[2] Güç** | Başlat, kapat, yeniden başlat, duraklat, devam ettir, zorla kapat, tümünü kapat |
| **[3] Dosya** | Paylaşım klasörüne gönder veya oradan al, klasörü aç, sanal sistemde nasıl bağlanacağı |
| **[4] Yedek** | Yedek al, yedekten yükle, otomatik yedek ayarı |
| **[5] Araçlar** | Tarayıcıda aç, günlükler, kaynak kullanımı, depolama klasörünü aç, imajı güncelle, kurulum dosyalarını temizle, arayüz logolarını sil, işlem kaydı |
| **[6] Anlık Görüntü** | Al, geri dön, sil |
| **[7] Dil / Language** | Türkçe ile English arasında geçiş |
| **[8] Hesap** | Görünen adı, kullanıcı adını veya parolayı değiştir, hesap değiştir ya da çıkış yap. Yönetici ayrıca hesap açar, siler ve parola sıfırlar. Parola en az 12 karakter olmalı; büyük ve küçük harf, rakam ve sembol içermeli |
| **[9] ZeroVM'i Tamamen Kaldır** | Yalnızca yönetici. Her şeyi siler (`EVET` yazmanızı ister) |

Sorularda varsayılan değerler köşeli parantez içinde gösterilir; kabul etmek için Enter'a basın. Evet/hayır sorularında hem `e` / `h` hem de `y` / `n` kabul edilir (`EVET` ve `YES` de çalışır). Bir sistemi başlatırken terminal bağlantı yöntemini sorar: tarayıcı (noVNC) ya da yerel VNC / RDP; iOS için *Normal* veya *Güvenli Mod*.

## Hesaplar ve giriş

Web paneli ve terminal menüsü aynı hesapları kullanır; ikisi de kullanıcı adı ve parola ister.

- **İlk hesap:** tarayıcı, sunucunun yazdırdığı erişim anahtarını ister; terminal doğrudan hesap oluşturmanızı ister. Sonrasında yalnızca yönetici (ilk hesap) hesap açabilir, silebilir ve parola sıfırlayabilir.
- **Parola:** 12-128 karakter; büyük ve küçük harf, rakam ve sembol. Art arda yanlış denemeler yavaşlatılır.
- **Ayrım:** her hesap yalnızca kendi sistemlerini, yedeklerini, işlem kaydını ve canlı günlüğünü görür, kendi uzun işlemini yürütür. Silinen hesabın sistemleri ve yedekleri yöneticiye geçer.
- **Ortak olanlar:** bilgisayarın kaynakları, Docker, arayüz dili ve uygulama ayarları.
- **Betikler:** `ZEROVM_USER` ve `ZEROVM_PASSWORD` ayarlayın.
- **Unutulan parola:** `python3 zerovm_gui.py --reset-accounts` tüm hesapları siler.

**HTTPS:** panel OpenSSL ile üretilen kendinden imzalı bir sertifika kullanır (tarayıcı bir kez uyarır). Kendi sertifikanız için `--ssl-cert` / `--ssl-key`, yalnızca TLS vekili ya da SSH tüneli arkasında `--http` kullanın.

## İşlem kaydı

Girişler, hesap değişiklikleri ve sistem işlemleri hesap başına `<veri klasörü>/activity/<kullanıcı>.jsonl` dosyasına yazılır. Kendi kaydınızı **Araçlar → İşlem kaydı ve otomatik yedek** (web) ya da **Araçlar → İşlem Kaydı** (terminal) ile okursunuz. Parolalar yazılmaz.

## Otomatik yedek

Varsayılan olarak kapalıdır. Her hesap bir aralık (1-720 saat) ve sistem başına saklanacak kopya sayısı (1-30) seçer.

- Yalnızca kapalı sistemler yedeklenir; açık olan daha sonra yeniden denenir.
- Eski **otomatik** kopyalar, yenisi başarıyla alındıktan sonra silinir. Elle alınan yedekler silinmez.
- Web paneli açıkken çalışır. Değilse yukarıdaki iki ortam değişkeniyle `python3 zerovm.py --auto-backup` komutunu zamanlayın (cron / Görev Zamanlayıcı).
- Disk imajları büyüktür; çok kopya seçmeden önce boş alanı kontrol edin.

## Nasıl çalışır

Çoğu sistem için ZeroVM `zerovm-<kimlik>` adında bir konteyner çalıştırır (örneğin `zerovm-windows_11`, `zerovm-linux_alpine_i386`). Docker tabanlı başlatma özünde şudur:

```bash
docker run -d --name zerovm-<kimlik> \
  -p 127.0.0.1:<web>:8006 \
  -p 127.0.0.1:<rdp veya vnc>:<3389 veya 5900> \
  -e RAM_SIZE=<n>G -e CPU_CORES=<n> -e DISK_SIZE=<n>G -e DISK_FMT=qcow2 -e AUDIO=Y \
  -e VERSION=<sürüm>              # macOS ve Windows imajları
  -e BOOT=<sürüm veya ISO adresi> # Linux, BSD ve özel sistemler
  -e ARGUMENTS="<ek qemu argümanları>"  # yalnızca gelişmiş QEMU donanımı ayarlıysa
  -v <sistem klasörü>:/storage -v <paylaşım klasörü>:/shared \
  --cap-add NET_ADMIN --stop-timeout 120 \
  [--device /dev/kvm | -e KVM=N] \
  <imaj>
```

- Diskler, sistemin kendi klasöründe `qcow2` olarak saklanır; yani bir sistem, diskinizde sadece bir klasördür.
- Yayınlanan tüm portlar yalnızca `127.0.0.1`'e bağlanır; ağınıza hiçbir şey açılmaz.
- Zaten çalışan bir sistemi başlatmak yalnızca ona yeniden bağlanır; ZeroVM çalışan bir konteyneri asla zorla silmez.
- ZeroVM, tarayıcıyı açmadan önce yalnızca portun açık olmasına değil, web konsolunun HTTP üzerinden gerçekten yanıt vermesine bakar.
- **Kaldığı yerden devam eden ve doğrulamalı indirmeler**: ISO ve araç indirmeleri `.part` dosyalarını korur, HTTP `Range` (`curl -C -`) ile kaldığı bayttan devam eder ve sonunda toplam boyut, HTML yönlendirmesi ve dosya imzasını (`CD001` ISO9660, ZIP CRC, `MZ` EXE) doğrular. BSD ve Özel `.iso` bağlantıları ana sistemde `boot.iso` olarak indirilir; ayarları değişmemiş durmuş Docker konteynerleri silinmek yerine `docker start` ile devam ettirilir.
- **Docker Desktop kurtarma**: Windows'ta Docker Desktop kapatıldıktan sonra arka planda asılı kalırsa süreçler temizlenip otomatik yeniden başlatılır ve Windows otomatik başlatma kayıt defteri anahtarı `WinError 5` hatasını önlemek için `KEY_QUERY_VALUE | KEY_SET_VALUE` izniyle açılır.
- Kullanıcınız `docker` grubunda değilse Linux'ta otomatik olarak `sudo docker` kullanılır.
- Windows'ta KVM, WSL2 içinde denetlenir; yoksa size söylenir ve yavaş modda devam edebilirsiniz.

**Yerel macOS (Intel + HVF)**

- Kurulu diski olan bir macOS makinesi `-accel hvf` ile doğrudan QEMU tarafından ve yerel websockify/noVNC sunucusuyla başlatılır.
- ZeroVM, geçici bir `dockurr/macos` konteynerini QEMU sarmalayıcısıyla çalıştırarak gerçek komut satırını yakalar, depolama/paylaşım yollarını, portları ve hızlandırıcıyı yeniden yazar, QEMU'yu kendisi başlatır ve geçici konteyneri kaldırır. Yerel makine için geriye Docker konteyneri kalmaz.
- Yerel başlatma başarısız olursa, önce Docker konteyneri oluşturmadan Docker'a düşülür.
- Çalışma durumu sistem klasöründe `qemu.pid`, `ws.pid`, `qmp.sock`, `native.args.json`, `qemu.log` ve `ws.log` dosyalarında tutulur.
- Güç işlemleri QMP üzerinden yapılır (`stop`, `cont`, `system_powerdown`); gerekirse QEMU süreci sonlandırılır. Günlükler `qemu.log` içinden alınır, kaynak kullanımı QEMU sürecinden okunur.

**Windows'ta Android (WSL2 KVM)**

- ZeroVM `/dev/kvm` sunan bir WSL2 dağıtımı bulur, ilk seferde içine `qemu-system-x86`, `qemu-utils`, `ovmf`, `novnc` ve `websockify` kurar ve orada `qemu-system-x86_64 -enable-kvm` çalıştırır.
- noVNC'yi websockify web portunda sunar; arkasında QEMU'nun VNC ekranı vardır. Durum dosyaları (`qemu.pid`, `ws.pid`, `wsl.pid`, `qemu.log`, `ws.log`) sistem klasöründe durur.

## Gelişmiş QEMU donanımı

RAM, CPU ve diskin yanında her sistem isteğe bağlı QEMU aygıt seçenekleri sunar. Bir alanı `auto` bırakırsanız imajın varsayılanı kullanılır.

| Ayar | Seçenekler |
| --- | --- |
| Disk denetleyici | `virtio`, `scsi`, `ide`, `sata`, `nvme`, `usb` |
| Ekran kartı (VGA) | `virtio`, `vmware`, `std`, `qxl`, `cirrus`, `none` |
| Ağ kartı (NIC) | `virtio`, `e1000`, `e1000e`, `rtl8139`, `vmxnet3` |
| Önyükleme (boot) | `uefi`, `legacy`, `windows`, `windows_legacy` |
| Makine / yonga seti | `q35`, `pc` |
| CPU türü | `host`, `qemu64`, `max`, `kvm64` |
| USB denetleyici | `qemu-xhci`, `usb-ehci`, `piix3-usb-uhci` |
| Ses kartı | `intel-hda`, `ac97`, `es1370`, `none` |
| Ek QEMU argümanları | Komut satırının sonuna eklenen serbest metin |

Bunları GUI'de sistemin **Ayarlar** bölümünden ya da terminal menüsünde Sistem → Ayarlar altından değiştirebilirsiniz. Değerler doğrulanır ve sistem kapatılıp yeniden başlatıldığında uygulanır. Android sistemleri varsayılan olarak `vmware` ekran ve UEFI önyükleme kullanır; WSL2 QEMU yolu ise `q35`, `host` CPU, `qemu-xhci` USB ve virtio disk/ağ kullanır.

> Bunlar uzman ayarlarıdır: uygunsuz bir kombinasyon (örneğin NVMe sürücüsü olmayan bir sistemde `nvme`) sistemin açılmasını engelleyebilir. Varsayılana dönmek için alanı boşaltın.

## Android ve iOS notları

**Android**

- ISO'lar doğrudan indirilir ve **doğrulanır** (ISO9660 imzası, asgari boyut, HTML yönlendirmesi tespiti); ana bağlantı başarısız olursa yedek bağlantılar denenir. Sonuç `android.iso` olarak saklanır; kurulumdan sonra ISO'ya gerek kalmaz.
- Ekran siyah kalırsa Bliss OS 16/15/14 ve Android-x86 için GRUB menüsünde *No Hardware Acceleration* (ya da `nomodeset`) gerekebilir; her sistem başlatılırken tam ipucunu yazdırır.
- Ağ, kullanıcı modunda NAT'tır. ADB veya başka hizmetler için **Ayarlar**'dan port yönlendirmesi ekleyin.

**iOS / iPadOS**

- iOS 27 / iPadOS 27 `vphone` altyapısını (Vulkan GPU'lu QEMU) kullanır. Windows'ta ZeroVM en yeni `vphone-windows` sürümünü indirip sessizce kurar; Linux'ta `vphone-linux`'u `~/ZeroVM/tools` içine klonlar. iOS 1–7 için `qemu-ios` Windows'ta aynı şekilde indirilir.
- İlk başlatma altyapının kurulum sihirbazını açar (iOS imajını oluşturmak için WSL2 kullanılır). Sanal telefonu orada oluşturun ya da bir `.zip` içe aktarın; sistem klasöründe `Disk.img` oluştuktan sonra ZeroVM'de tekrar **Başlat**'a basın.
- **Güvenli Mod**, normal modda çöken donanım/GPU kombinasyonları için `vphone`'u `-Safe` ile başlatır (ikinci bağlantı seçeneği olarak seçin).
- iPhone Duo `Ctrl+F` ile katlanıp açılabilir.
- iOS makineleri tarayıcı sekmesi yerine yerel pencere açar; bu yüzden noVNC adresi ve paylaşımlı klasör yoktur.
- iOS desteği deneyseldir ve üçüncü taraf projelere bağlıdır; 16 GB RAM, 8 CPU çekirdeği ve Vulkan destekli GPU önerilir.

## Veri düzeni

ZeroVM'in sakladığı her şey tek klasörde durur; varsayılan olarak `~/ZeroVM`:

```
~/ZeroVM/
├── vms/            her sistem için bir klasör: disk imajları, config.json
├── shared/         her sistem için bir klasör, sanal sistemle paylaşılır
├── snapshots/      her sistem için bir klasör, her anlık görüntü için bir alt klasör
├── backups/        .tar yedekleri
├── activity/       hesap başına işlem kayıtları
├── web-cert.pem    kendinden imzalı HTTPS sertifikası (web-key.pem ile)
├── icons/          işletim sistemi logoları (.svg / .png / .webp / .jpg)
├── tools/          yerel iOS VM araçları (vphone, qemu-ios) ve indirmeleri
├── registry.json   hangi sistemin nerede olduğu
├── settings.json   arayüz dili ve uygulama varsayılanları
├── .welcome_done   işaret: karşılama sihirbazı tamamlandı
└── .env_ready      işaret: ortam kurulumu tamamlandı
```

Hesaplar bu klasörün dışında, `~/.zerovm_accounts.json` dosyasında tutulur (tuzlanmış parola özetleri). Tam kaldırma bu dosyayı silmez.

Her sistemin `config.json` dosyası donanım ayarlarını, portlarını, adını, notunu ve imajını tutar. ZeroVM `registry.json` dosyasını atomik olarak yazar; dosyayı bozuk bulursa üzerine yazmak yerine `registry.json.bozuk-<zaman damgası>` adıyla yedekler.

Eski sürümler verileri `~/zerovm_storage` ve `~/web_os_storage` gibi dağınık klasörlerde tutuyordu. İlk açılışta bunlar otomatik olarak `~/ZeroVM` içine taşınır; aynı adlı bir şey varsa hiçbir şeyin üzerine yazılmaz.

## Portlar ve bağlantılar

Varsayılan web (noVNC) portları platforma göre değişir ve doluysa otomatik olarak değiştirilir:

| Platform | Web | İkinci port |
| --- | --- | --- |
| macOS | 8006 | VNC 5900 |
| Windows | 8007 | RDP 3389 |
| Linux | 8008 | VNC 5901 |
| BSD | 8009 | VNC 5901 |
| Android | 8010 | VNC 5901 |
| iOS | yok | Yerel GPU penceresi (Vulkan / OpenGL) |
| Özel | 8011 | VNC 5901 |

macOS 10.13–10.15 yalnızca bir VNC portu yayımlar (5900'den başlar). ARM 32-bit sistemler kullanıcı modu ağ kullanır ve port yayımlamaz.

Sistem oluştururken ZeroVM, kurulu diğer sistemlerin kullanmadığı ve bilgisayarınızda o an boş olan portları seçer. Tüm portları **Ayarlar**'dan değiştirebilirsiniz (izin verilen aralık 1024–65535). Ayrıca `2222:22,8080:80` gibi ek yönlendirmeler (ana sistem portu : sanal sistem portu) ekleyebilirsiniz; örneğin sanal sistemdeki bir SSH sunucusuna `127.0.0.1:2222` üzerinden ulaşmak için.

**Bağlantı yöntemleri**

- **Ağ erişimi seçimi (Localhost ve Yerel Ağ / LAN)**: her VM başlatılışında portların yalnızca **Localhost (`127.0.0.1`)** üzerinde mi yoksa **Yerel Ağda (`0.0.0.0`)** mı açılacağı sorulur; LAN modunda aynı modeme bağlı herkes `http://<yerel-ip>:<port>` üzerinden erişebilir. ZeroVM, LAN modunda gerekli güvenlik duvarı portlarını otomatik açar (Windows'ta UAC ile `netsh advfirewall`, Linux'ta `ufw` / `firewall-cmd`, macOS'ta `socketfilterfw`) ve Localhost'a dönüldüğünde veya VM silindiğinde Windows kuralını temizler.
- **Web tarayıcısı (noVNC)**: iOS dışındaki tüm sistemlerde çalışır. Linux, BSD veya macOS sistemlerinde ses için tarayıcı sekmesinde noVNC'nin *Settings → Advanced → Audio* seçeneğini açın.
- **Windows RDP**: Windows imajları `Docker` kullanıcısını (parola `admin`) oluşturur. ZeroVM Windows'ta `mstsc`, Linux'ta `xfreerdp` / `remmina`, macOS'ta Windows App programını ses ve pano ile açar. RDP servisi yaklaşık 25 saniye içinde hazır olmazsa tarayıcıya dönülür.
- **Yerel VNC** (Windows dışı sistemler): kuruluysa `remmina` veya `vncviewer` açılır, değilse tarayıcıya dönülür.

## Paylaşımlı klasörler ve dosya aktarımı

Her sistemin bilgisayarınızda `~/ZeroVM/shared/<sistem kimliği>` adında bir klasörü vardır ve bu klasör sanal sisteme `/shared` olarak bağlanır. GUI'de klasörü açabilir, dosyaları panele sürükleyebilir ve sanal sistemin oraya koyduğu dosyaları indirebilirsiniz. Terminal menüsünde **Dosya** bölümünü kullanın.

Sanal sistemin içinden erişim:

| Sistem | Komut / konum |
| --- | --- |
| Windows | Dosya Gezgini'ne `\\host.lan\Data` yazın |
| Linux | `sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared` |
| macOS | Terminal'de `sudo -S mount_9p shared` çalıştırın, sonra Finder → Git → Bilgisayar'dan açın |
| BSD | Desteklenmez |
| Android | `su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"` |
| iOS | Desteklenmez |
| macOS 10.13–10.15, ARM 32-bit | Desteklenmez |

Paylaşım özelliğinden önce başlatılmış sistemlerin bir kez yeniden başlatılması gerekir. Paylaşım, **Ayarlar**'dan sistem bazında kapatılabilir. Yüklemeler var olan bir dosyanın üzerine yazmaz; bunun yerine `dosya (1).txt` gibi bir ad kullanılır. Klasörler kopyalanırken sembolik bağlantılar atlanır.

## Anlık görüntü, klon ve yedek

Üçü de sistemin klasörü üzerinde çalışır, bu yüzden sistemin önce **kapatılmış** olması gerekir.

> ⚠️ **macOS 10.13–10.15:** disk, sistem klasöründe değil Docker konteynerinin içindedir; bu yüzden bu sistemlerde anlık görüntü, klon ve yedek kullanılamaz. Sistemi silmek diski de siler.

- **Anlık görüntüler**, `~/ZeroVM/snapshots/<kimlik>/<ad>` içinde saklanan tam kopyalardır. Alma işlemi atomiktir (önce geçici bir klasöre yazılır). Geri dönerken mevcut klasör anlık görüntü kopyasıyla değiştirilir ve eski durum ancak değişim başarılı olduktan sonra silinir.
- **Klonlar**, seçtiğiniz adla yeni ve bağımsız bir sistem oluşturur (`<kimlik>_klon1`, `_klon2`, ...); kendi boş portları vardır, ek port yönlendirmesi yoktur.
- **Yedekler** sıkıştırılmamış `.tar` arşividir (varsayılan klasör `~/ZeroVM/backups`). Geri yüklerken arşiv açılmadan önce doğrulanır: yalnızca normal dosya ve klasörler kabul edilir, dizin dışına çıkan yollar reddedilir, ayarlar bilinen bir ZeroVM imajını göstermelidir ve var olan bir sistemin üzerine asla yazılmaz.

Bunlar düz kopya olduğundan, her anlık görüntü, klon ve yedek için sistemin şu an kapladığı kadar boş disk alanı gerekir.

## İşletim sistemi logoları

GUI varsayılan olarak her sistem için bir harf rozeti gösterir. Gerçek logoları görmek için:

1. Kenar çubuğunda **Logoları indir**'e basın. ZeroVM eksik logoların SVG'lerini herkese açık simge setlerinden ([Simple Icons](https://simpleicons.org/), [Devicon](https://devicon.dev/), [Font Awesome Free](https://fontawesome.com/)) jsDelivr / Simple Icons CDN'leri üzerinden indirir. Koyu logolar, koyu temada görünsün diye açılaştırılır. Bulunamayanlar harf rozetiyle kalır ve günlük hangilerinin bulunamadığını yazar.
2. Ya da kendi dosyalarınızı `~/ZeroVM/icons` klasörüne koyun (**Logo klasörü** onu açar). Dosya adı logo anahtarıdır; uzantı `.svg`, `.png`, `.webp` veya `.jpg` olabilir.

Logo anahtarları: `macos`, `windows`, `ubuntu`, `ubuntus`, `kubuntu`, `xubuntu`, `mint`, `zorin`, `debian`, `fedora`, `arch`, `cachy`, `manjaro`, `gentoo`, `nixos`, `kali`, `tails`, `suse`, `mx`, `alma`, `rocky`, `centos`, `slack`, `alpine`, `zima`, `freebsd`, `openbsd`, `netbsd`. Klonlar, klonlandıkları sistemin logosunu kullanır.

İndirici var olan dosyaların yerine yenisini koymaz. **Logoları sil** (GUI) veya **Arayüz Logolarını Sil** (terminal, Araçlar menüsü) logoları yeniden kaldırır. Logolar sayfaya, kısıtlayıcı bir içerik güvenlik politikasıyla ve korumalı (sandbox) resim olarak sunulur.

## Dil

ZeroVM **İngilizce** açılır. **Türkçe**'yi kenar çubuğundaki seçiciden (GUI) ya da **[7] Dil** menüsünden (terminal) seçebilirsiniz. Seçim `~/ZeroVM/settings.json` dosyasına kaydedilir ve bundan sonra iki arayüz de onu kullanır. GUI dili değiştirince kendini yeniler. Terminalin ilk açılışında başka hiçbir şeyden önce dil sorulur.

Docker, QEMU ve sanal sistemlerin kendi çıktıları çevrilmez.

## Yapılandırma

| Ayar | Nasıl |
| --- | --- |
| Veri klasörü | `ZEROVM_HOME` ortam değişkenini ayarlayın, örn. `ZEROVM_HOME=/data/zerovm python3 zerovm_gui.py`; ya da Karşılama sihirbazından / **Ayarlar**'dan seçin |
| Uygulama varsayılanları (RAM, CPU, temel port) | GUI'de **Ayarlar** (`settings.json`) |
| Sistem başına donanım, port, not, ad, QEMU aygıtları | GUI'de **Ayarlar** ya da terminal menüsünde Sistem → Ayarlar |
| Dil | Kenar çubuğu seçicisi / menü [7] |

Ayar kuralları: RAM ve CPU bilgisayarınızdakini aşamaz; diskler yalnızca büyüyebilir (en fazla 2048 GB); portlar 1024–65535 arasında olmalı; port yönlendirmeleri `ana:konuk` çiftleridir. Çalışmakta olan bir sistem, kapatılıp yeniden başlatılana kadar eski ayarlarını korur (**Yeniden başlat** ikisini de yapar).

## Güvenlik notları

- Web arayüzü `--host` verilmedikçe `127.0.0.1` dinler, HTTPS kullanır ve giriş ister. Farklı `Host` başlığı taşıyan istekler reddedilir; değişiklikler oturumun `X-Token` değerini gerektirir.
- Erişim anahtarını ve parolanızı paylaşmayın. Yerel ağda panele ulaşabilen herkes giriş sayfasını görür.
- Sanal makine konsolları yalnızca `127.0.0.1` üzerinde yayınlanır. Eklediğiniz port yönlendirmeleri de `127.0.0.1`'e bağlanır; bunları ağınıza açmayı yalnızca sonuçlarını biliyorsanız kendiniz yapın.
- Windows imajlarındaki varsayılan RDP hesabı (`Docker` / `admin`) yerel kullanım içindir. Değiştirmeden RDP'yi bir ağa açmayın.
- Windows ana sistemlerde `mstsc` soru sormadan bağlanabilsin diye RDP bilgileri Windows Kimlik Bilgisi Yöneticisi'ne (`cmdkey`) kaydedilir; tam kaldırma bu kaydı siler.
- İmajlar Docker Hub'dan, iOS altyapıları GitHub sürümlerinden, bazı eski Windows ISO'ları archive.org'dan indirilir. Bunlar üçüncü taraf kaynaklardır; ZeroVM özgünlüklerini üreticiye karşı doğrulamaz. **İmajı güncelle**, topluluk imajının en yeni sürümünü çeker.
- Windows 10'dan eski sürümler artık güvenlik güncellemesi almaz. Yalnızca Localhost'ta tutun.

## Kaldırma

- **Sistemi sil** tek bir sistemi, anlık görüntülerini ve varsa Docker konteynerini siler; yerel çalıştırmanın çalışma dosyalarını (`qemu.pid`, `ws.pid`, `qmp.sock`, `native.args.json`, `qemu.log`, `ws.log`) da kaldırır.
- **Logoları sil** yalnızca `~/ZeroVM/icons` klasörünü siler.
- **Tamamen kaldır** (GUI kenar çubuğu ya da terminal menüsü [9]) tüm ZeroVM konteynerlerini ve Docker imajlarını, her sistem diskini (özel konumlar dahil) ve yerel çalıştırma dosyalarını, paylaşılan dosyaları, anlık görüntüleri, yedekleri, logoları, ayarları, kayıt dosyasını, saklanan RDP kimlik bilgisini ve eski sürümlerden kalan klasörleri siler. Terminal `EVET` yazmanızı, GUI onay vermenizi ister.
  - Docker çalışmıyorsa dosyalar yine silinir; konteyner ve imajlar atlanır.
  - Docker'ın root olarak oluşturduğu ve kullanıcınızın silemediği dosyalar geçici bir konteyner üzerinden silinir.
  - `~/ZeroVM` içinde ZeroVM'in oluşturmadığı dosyalar varsa onlara dokunulmaz ve klasör korunur.
- Docker, WSL2 ve Docker Desktop'ın kendileri **kaldırılmaz**. İsterseniz bunları sisteminizin normal araçlarıyla kaldırın.

## Sorun giderme

| Sorun | Ne yapmalı |
| --- | --- |
| *"Docker çalışıyor ama erişim izni yok"* | **Ayarlar → Bağımlılıkları Kontrol Et / Kur**'u bir kez çalıştırın, sonra kullanıcınızın `docker` grubuna girmesi için oturumu kapatıp açın. |
| *"Docker bulunamadı"* | **Ayarlar → Bağımlılıkları Kontrol Et / Kur**'a basın (GUI) ya da terminal sürümünü başlatın; ikisi de Docker'ı kurar. Desteklenmeyen Linux dağıtımlarında Docker'ı dağıtımınızın belgelerine göre kurun. |
| Windows: Docker Desktop kuruldu ama hiçbir şey çalışmıyor | Bilgisayarı yeniden başlatın, Docker Desktop'ı bir kez açın, çalıştığını yazana kadar bekleyin, sonra ZeroVM'i tekrar başlatın. |
| Her şey çok yavaş | KVM kapalı. Linux'ta `/dev/kvm` dosyasının var olduğundan ve kullanıcınızın `kvm` grubunda olduğundan emin olun (kurulumdan sonra oturumu kapatıp açın). Windows'ta BIOS'ta sanallaştırmayı ve WSL2 için iç içe sanallaştırmayı (`.wslconfig`) açın. macOS'ta Docker/TCG yavaş olması beklenir; Intel'de yerel HVF çok daha hızlıdır. |
| *"… portu kullanılamıyor, … kullanılacak"* | Bilgilendirme. O portu başka bir program ya da sistem kullanıyor; ZeroVM bir sonraki boş portu seçti. |
| Başlattıktan sonra sayfa açılmıyor | İlk açılışta işletim sistemi imajı iner ve birkaç dakika sürebilir. Günlük paneline, **Günlükleri göster**'e ya da `docker logs zerovm-<kimlik>` komutuna bakın. Yerel macOS veya WSL2 Android makinesi için sistem klasöründeki `qemu.log` ve `ws.log` dosyalarını açın. |
| Ayarları değiştirdikten sonra sistem açılmıyor | Sistemi tamamen kapatıp yeniden başlatın; yeni ayarlar makine yeniden oluşturulurken uygulanır. [Gelişmiş QEMU aygıtlarını](#gelişmiş-qemu-donanımı) değiştirdiyseniz hepsini `auto`'ya döndürüp tekrar deneyin. |
| RDP penceresi açılmıyor | Linux'ta `xfreerdp` (paket adı `freerdp`) veya `remmina` kurun ya da tarayıcı bağlantısını kullanın. |
| Tarayıcıda ses yok | Sekmede noVNC'nin *Settings → Advanced → Audio* seçeneğini açın. |
| Silme / kaldırma bazı dosyaların silinemediğini söylüyor | Klasörü kullanan programları kapatın, ZeroVM root'a ait dosyaları silebilsin diye Docker'ı başlatın ve tekrar deneyin ya da listelenen klasörleri elle silin. |
| **Logoları indir**'den sonra bir logo eksik | Her dağıtımın herkese açık simge setlerinde logosu yoktur. Kendi dosyanızı `~/ZeroVM/icons` klasörüne ekleyin (bkz. [İşletim sistemi logoları](#işletim-sistemi-logoları)). |
| Android ekranı siyah kalıyor / açılışta takılıyor | GRUB menüsünde **Advanced options → No Hardware Acceleration** seçin (ya da `e` tuşuna basıp `nomodeset` ekleyin). |
| Android ISO indirmesi başarısız | ZeroVM her indirmeyi doğrular ve yedek bağlantıları dener. Bağlantınızı kontrol edip sistemi tekrar başlatın; bozuk yarım dosya otomatik silinir. |
| iOS makinesi başlamıyor | Altyapının kurulduğundan (günlüğe bakın), kurulum sihirbazından sonra sistem klasöründe `Disk.img` olduğundan emin olun ve **Güvenli Mod**'u deneyin. `vphone` için Vulkan destekli bir GPU gerekir. |
| macOS yerel başlatma başarısız oluyor (Docker'a düşülüyor) | `sysctl -n kern.hv_support` çıktısının `1` olduğunu, `qemu-system-x86_64 -accel help` çıktısında `hvf` bulunduğunu ve `~/ZeroVM/vms/<id>/` içinde kurulu bir disk olduğunu kontrol edin. Günlükler için o klasördeki `qemu.log` ve `ws.log` dosyalarına bakın. Apple Silicon'da x86-64 için Docker/TCG beklenen yoldur. |
| noVNC sayfası açılmıyor ama VNC çalışıyor | Homebrew ile `brew install websockify novnc` çalıştırıp sistemi yeniden başlatın; aksi halde ZeroVM yerel VNC adresini açar. |
| macOS kurulumu yavaş | İlk kurulumda kurulu disk olmadığı için Docker/TCG kullanılır; kurulumdan sonra kapatıp yeniden başlatarak Intel'de yerel HVF'ye geçin. |
| İndirilmiş bir ISO'yu tekrar indirmeden kullanma | `.iso` dosyanızı VM klasörünün (`~/ZeroVM/vms/<vm_id>/`) içine **`custom.iso`** adıyla kopyalayıp başlatın. |

## Sınırlamalar

- Ana sistem olarak Linux, Windows ve macOS (x86-64 ve ARM64) desteklenir. Çapraz mimari emülasyonu TCG kullanır ve çok daha yavaştır; x86-64 ana sistemdeki 32-bit x86 sistemler KVM kullanır. `dockurr/windows-arm`, ARM64 ana sistem ya da Docker binfmt/QEMU emülasyonu gerektirir.
- macOS 10.13–10.15 KVM gerektirir, web konsolu ve paylaşımlı klasörü yoktur; disk boyutu ve sonradan yapılan donanım değişiklikleri uygulanmaz.
- ARM 32-bit sistemler deneyseldir: en fazla 2 GB RAM ve 4 çekirdek; web ekranı, paylaşımlı klasör, port yönlendirme ve duraklatma yoktur; **Kapat** işletim sistemini kapatmadan QEMU'yu sonlandırır.
- Yerel macOS için HVF, QEMU ve kurulu bir disk (512 MB'tan büyük) gerekir ve yalnızca Intel Mac'lerdeki macOS makineleri için kullanılır. Kurulum aşaması ve Apple Silicon dahil geri kalan her şey Docker kullanır. Docker konteynerleri `/dev/kvm` geçiremediğinden Docker ile çalışan macOS makineleri TCG ile yavaş çalışır.
- KVM hızlandırmalı gerçek Android için `/dev/kvm` sunan bir WSL2 dağıtımına sahip Windows gerekir.
- iOS makineleri yerel pencerede çalışır, üçüncü taraf emülatörlere bağlıdır ve deneyseldir. Paylaşımlı klasörleri yoktur.
- Anlık görüntü, klon ve yedekler tam çevrimdışı kopyalardır; anında ya da artımlı değildir ve sistemin kapalı olmasını gerektirir.
- Diskler yalnızca büyütülebilir, küçültülemez.
- BSD ve iOS sistemlerinde paylaşımlı klasör yoktur.
- BSD sistemlerinin ve özel ISO'ların kurulumu, ISO'daki kurucuyu açar; işletim sisteminin kurulumunu kendiniz tamamlarsınız. Kurulum medyası sonradan **ISO temizle** ile silinebilir, ancak yalnızca kurulum tamamen bittiyse.
- Aynı anda yalnızca bir uzun işlem (kurulum, klonlama, yedekleme, ...) çalışır.
- ZeroVM üçüncü taraf imajların davranışına bağlıdır; bunlardan biri seçeneklerini değiştirirse bir sistemin imaj güncellemesine ya da ZeroVM güncellemesine ihtiyacı olabilir.

## Proje yapısı ve geliştirme

```
zerovm_core.py  ortak çekirdek mantık (katalog, portlar, diskler, ayarlar,
                anlık görüntüler, yedekler, QEMU/Docker/WSL2/HVF/iOS başlatıcıları)
zerovm.py       terminal arayüzü (zerovm_core modülüne bağımlı)
zerovm_gui.py   web arayüzü: HTTP sunucusu ve PAGE olarak gömülü tek sayfalık UI
                (zerovm_core modülüne bağımlı)
```

Ortak davranışlar (`OS_CATALOG`, `QEMU_HW_FIELDS`, başlatıcılar vb.) tek yerde `zerovm_core.py` içinde tutulur; `zerovm.py` ve `zerovm_gui.py` bu modüle bağımlıdır.

**Web sunucusu API'si** (giriş oturum çereziyle yapılır; `POST` istekleri ayrıca `X-Token` başlığı ister)

| İstek | Amaç |
| --- | --- |
| `GET /` | Tek sayfalık arayüz |
| `GET /api/state` | Sistemler, katalog, yedekler, meşgul bayrağı, ilerleme, günlük, logo listesi, QEMU donanım seçenekleri |
| `GET /api/stats` | Konteyner başına CPU / bellek ve veri diski kullanımı |
| `GET /api/activity` | İşlem kaydınız ve otomatik yedek ayarınız |
| `POST /api/action` | `{action, id, data}`: create, web, rdp, stop, kill, pause, unpause, restart, delete, clone, snap_take, snap_restore, snap_delete, settings, save_app_settings, welcome_install, refresh_welcome, pick_home, reboot_pc, clear_log, backup, restore, logs, stats, update, cleanup, open_shared, open_storage, open_backups, open_home, open_icons, fetch_icons, delete_icons, set_lang, setup, uninstall, quit, auto_backup |
| `POST /upload?id=&name=` | Bir sistemin paylaşım klasörüne dosya yükler |
| `GET /download?id=&name=` | Bir sistemin paylaşım klasöründen dosya indirir |
| `GET /icon?key=` | Bir logoyu sunar |

**Çeviriler**

Kaynak kodda mesajlar Türkçe yazılır ve `tr("...")` ile sarılır; her dosyanın başındaki `EN` sözlüğü her Türkçe metni İngilizcesine eşler. Varsayılan olarak İngilizce gösterilir, Türkçe seçildiğinde Türkçe metinler olduğu gibi gösterilir ve `EN` içinde bulunmayan bir metin Türkçe görünür. Değer içeren mesajlar konumsal yer tutucular kullanır, örneğin `tr("[+] Geri yüklendi: {}").format(ad)`; çeviride yer tutucuları aynı sırada bırakın.

Web sayfasının HTML ve JavaScript metinleri için kendi küçük sözlüğü `EN_JS` vardır: sabit metinler ve öznitelikler her çizimden sonra `trDom()` ile, dinamik metinler `t()` ile çevrilir.

Yeni bir metin eklemek için: onu Türkçe olarak `tr()` ile yazın (ya da sayfa işaretlemesine ekleyin), sonra İngilizcesini `EN` (veya `EN_JS`) içine ekleyin. Yeni bir dil eklemek için `LANGS`'a bir kod, o dil için bir sözlük ve seçicilere bir seçenek ekleyin.

**Test ipuçları**

- Çekirdek fonksiyonlar yan etki olmadan içe aktarılabilir; güvenle denemek için `ZEROVM_HOME`'u geçici bir klasöre ayarlayın.
- `python3 -c "import ast,sys; ast.parse(open('zerovm_gui.py', encoding='utf-8').read())"` hızlı bir söz dizimi kontrolüdür; gömülü sayfa betiği çıkarılıp `node --check` ile denetlenebilir.

## Hukuki notlar

ZeroVM yalnızca bir yönetim aracıdır. Hiçbir işletim sistemini içermez, dağıtmaz veya lisanslamaz.

- **Windows**: imajlar Windows'u doğrudan Microsoft'un sunucularından indirir (genellikle bir değerlendirme sürümü). Sürekli kullanım için geçerli bir lisansa sahip olmaktan siz sorumlusunuz.
- **macOS**: Apple'ın lisans sözleşmesi, macOS'un yalnızca Apple markalı donanımda çalışmasına izin verir. macOS sistemlerini kullanmadan önce size uygulanan koşulları kontrol edin. Docker konteynerleri QEMU'ya `/dev/kvm` geçiremediğinden Docker ile çalışan macOS makineleri yazılım emülasyonu (TCG) ile yavaş çalışır; Intel Mac'lerdeki yerel makineler HVF kullanır ve çok daha hızlıdır.
- **Android ve iOS**: Android imajları Bliss OS ve Android-x86 projelerinden gelir. iOS makineleri kendi lisansları olan üçüncü taraf emülatör projelerine (`vphone-windows`, `vphone-linux`, `qemu-ios`) dayanır; kullandığınız iOS yazılımları için Apple'ın koşullarına uymaktan siz sorumlusunuz.
- **Linux ve BSD** dağıtımları, kendi lisansları altında resmi kaynaklarından indirilir.
- **archive.org'daki eski Windows ISO'ları** Microsoft tarafından dağıtılmaz. Kullanım lisansınız olduğundan emin olun.
- İşletim sistemi ve dağıtım adları ile logoları ilgili sahiplerine aittir. Logolar ZeroVM ile birlikte gelmez; isteğiniz üzerine herkese açık simge setlerinden indirilir ya da sizin tarafınızdan sağlanır ve yalnızca kendi sanal makinelerinizi etiketlemek için kullanılır.
- Kullanılan Docker imajları (`dockurr/macos`, `dockurr/windows`, `dockurr/windows-arm`, `qemux/qemu`, `qemux/qemu-arm`, `sickcodes/docker-osx`) kendi lisansları ve koşulları olan üçüncü taraf projelerdir.

**Lisans**: GPL-3.0

[↑ English version above](#zerovm)
