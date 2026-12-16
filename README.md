# ZeroVM

A universal virtual machine manager for Linux and Windows hosts. ZeroVM installs and runs **macOS, Windows, Linux, BSD, Android and iOS** virtual machines (via Docker/QEMU, WSL2 KVM + QEMU for Android on Windows, and native `vphone` / `qemu-ios` for iOS), and manages them from either a **local web interface** or an **interactive terminal menu**.

It is a thin management layer: the actual virtualization is done by [QEMU](https://www.qemu.org/) inside the community images [`dockurr/macos`](https://github.com/dockur/macos), [`dockurr/windows`](https://github.com/dockur/windows) and [`qemux/qemu`](https://github.com/qemus/qemu). ZeroVM takes care of Docker setup, ports, disks, snapshots, backups, shared folders and clean-up, so you never have to write a `docker run` command yourself.

> The interface is available in **English** (default) and **Turkish**. See [Language](#language).

**Languages:** English (this page) · [Türkçe](#türkçe)

---

## Table of contents

- [Features](#features)
- [Supported systems](#supported-systems)
- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Using the web interface](#using-the-web-interface)
- [Using the terminal menu](#using-the-terminal-menu)
- [How it works](#how-it-works)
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

- **One-click installs** of 45 operating systems (macOS, Windows, Linux, BSD, Android, iOS), plus any ISO you can link to.
- **First-launch Welcome & Setup Wizard**: detects OS, CPU, RAM, GPU, virtualization/KVM, checks dependencies (`✓` / `✗`), recommends which VMs will run smoothly, lets you pick the ZeroVM folder (with native file explorer picker), shows live download progress bars, and installs missing dependencies in one single-UAC flow (asks to reboot once at the end if needed, and never asks again afterward).
- **Windows 7 Legacy Compatibility**: Windows 7 Ultimate automatically uses `DISK_TYPE=ide`, `BOOT_MODE=windows_legacy`, and `VERSION=7u` to avoid missing CD/DVD/USB 3.0 driver errors during setup.
- **Two front ends** that share the same data: a browser-based GUI and a terminal menu.
- **Automatic environment setup**: installs and starts Docker, WSL2 + Ubuntu-22.04 KVM + QEMU/OVMF/noVNC (on Windows), and required Linux packages (Ubuntu/Debian/Arch/Fedora/openSUSE/Alpine/Gentoo/NixOS).
- **Android & iOS VM support**: Android (Bliss OS 16/15/14, Android-x86 9.0/8.1) runs with real WSL2 `/dev/kvm` + QEMU acceleration on Windows; iOS runs via native VM backends (`atomsprout/vphone-windows` / `YahiaAngelo/vphone-linux` for iOS 27 / iPadOS 27 and `mada-02/iOS-Emulator` `qemu-ios` for iPhone OS / iOS 1–7).
- **Power control**: start, safe shutdown, restart, pause, resume and force shutdown.
- **Hardware settings** per system: RAM, CPU cores, disk size (can be enlarged), ports, extra port forwarding, notes and display name.
- **Snapshots**, **clones** and **`.tar` backups** with restore.
- **Shared folder** between host and guest, with drag-and-drop upload and download in the GUI.
- **Connection choices**: noVNC in the browser, RDP for Windows guests, or a local VNC client.
- **Automatic port selection**: ports already in use are skipped, so several systems can run side by side.
- **OS logos** that can be downloaded with one button (or supplied by you).
- **Resource usage** (CPU and RAM per running system), container logs and image updates.
- **Full uninstall** that removes containers, images, disks and every ZeroVM file.
- **English and Turkish** interface, switchable at any time.
- No third-party Python packages: only the standard library.

## Supported systems

| Family | Versions |
| --- | --- |
| **macOS** | Sequoia (15), Sonoma (14), Ventura (13), Monterey (12), Big Sur (11) |
| **Windows** | Windows 11 Pro, Windows 10 Pro, Windows 10 LTSC, Windows 8.1 Pro, Windows 7 Ultimate |
| **Linux** | Ubuntu Desktop, Ubuntu Server, Kubuntu, Xubuntu, Linux Mint, Zorin OS, Debian, Fedora, Arch Linux, CachyOS, Manjaro, Gentoo, NixOS, Kali Linux, Tails, openSUSE, MX Linux, AlmaLinux, Rocky Linux, CentOS, Slackware, Alpine Linux, ZimaOS |
| **BSD** | FreeBSD 15.1, OpenBSD 8.0, NetBSD 11.1 (official AMD64 ISOs) |
| **Android** | Bliss OS 16 (Android 13), Bliss OS 15 (Android 12L), Bliss OS 14 (Android 11), Android-x86 9.0 (Pie), Android-x86 8.1 (Oreo) |
| **iOS** | iOS 27 (iPhone 16 · `vphone`), iOS 27.1 (iPhone Duo · `vphone`), iPadOS 27 (iPad mini · `vphone`), iPhone OS / iOS 1–7 (`qemu-ios`) |
| **Custom** | Any direct `.iso`, `.qcow2` or `.img` download link |

Default disk sizes range from 12 GB (Alpine) to 64 GB (macOS, Windows 10/11). You can set a different size when creating a system and enlarge it later.

Some systems print a login hint when started, for example Arch Linux (`arch` / `arch`) and Alpine, FreeBSD and NetBSD (`root`, no password).

## Requirements

**Host operating system**

- Linux (Ubuntu, Debian, Arch, Fedora, openSUSE and Alpine get automatic setup; Gentoo and NixOS get guided instructions), or
- Windows 10/11 with virtualization enabled in the BIOS/UEFI (ZeroVM sets up WSL2 and Docker Desktop for you).

macOS hosts are not supported.

**Software**

- Python 3.8 or newer (no extra packages needed).
- Docker. ZeroVM can install and start it for you (see [Quick start](#quick-start)).
- Optional on Linux: `xfreerdp` / `remmina` for full-screen RDP with sound, `vncviewer` or `remmina` for local VNC. The web interface works without them.

**Hardware**

- A CPU with hardware virtualization (Intel VT-x / AMD-V). With `/dev/kvm` available the systems run at near-native speed; without it ZeroVM falls back to slow software emulation and tells you so.
- Enough RAM and disk for the systems you want to run. By default ZeroVM gives a new system half of your RAM (2 to 8 GB, at least 4 GB for macOS and Windows) and half of your CPU cores (2 to 8).
- A broadband connection for the first start of each system: the OS image is downloaded then.

## Quick start

1. Download `zerovm.py` and `zerovm_gui.py` into the same folder.
2. Start the interface you prefer.

**Web interface**

```bash
python3 zerovm_gui.py
```

Your browser opens automatically on a private local address. On the first launch, the **Welcome & First-Time Setup** screen checks your hardware and dependencies, lets you choose your language and ZeroVM folder, and installs missing requirements with one click (later launches go straight to your VMs; you can re-check dependencies anytime under **Settings**).

**Terminal menu**

```bash
python3 zerovm.py
```

On Windows the terminal version asks for administrator permission by itself. On Linux it uses `sudo` where it needs to.

3. Choose **New system**, pick a platform and version, adjust RAM / CPU / disk if you like, and press **Create**. The image downloads, the machine boots, and its screen opens in your browser.

After a fresh Docker installation on Linux you must **log out and back in** (so your user is in the `docker` group), and on Windows you must **restart the computer** once and open Docker Desktop.

## Using the web interface

The window has three parts: a sidebar with your systems, the details of the selected system, and a log panel at the bottom that shows what ZeroVM is doing.

**Sidebar**

- **New system**: create a system from the catalog or from a custom ISO link.
- A search box and the list of installed systems, each with a status dot (running, paused, off).
- **Restore from backup**: pick a `.tar` backup from your backups folder and restore it.
- **ZeroVM folder**, **Download logos**, **Logo folder**, **Delete logos**, **Resource usage**, **Settings** (language, ZeroVM folder with native folder picker, default RAM/CPU/port, dependency check), **Uninstall completely**, **Exit**.

**System page**

- **Start** opens the system in the browser (installing and booting it first if needed). **RDP / VNC** connects with a native client instead.
- **Shut down** is a safe ACPI shutdown (up to two minutes). **Restart** recreates the container so changed settings take effect. **Pause** and **Resume** freeze and unfreeze it. **Force shut down** is the equivalent of pulling the plug.
- **Hardware** shows memory, CPU, disk usage and ports; **Settings** edits them.
- **Snapshots**: take, revert to and delete snapshots.
- **File sharing**: drag files onto the panel to send them to the guest; files placed in the shared folder from inside the guest can be downloaded.
- **Tools**: clone, back up, show logs, open the storage folder, update the image, clean up ISO files, delete the system.

Operations that take a long time (installs, clones, backups) run one at a time; the interface shows a spinner and refuses to start a second one until the first finishes.

## Using the terminal menu

Everything the GUI does is also available from the numbered menu:

| Menu | Contents |
| --- | --- |
| **[1] System** | Install new, settings, clone, info, delete |
| **[2] Power** | Start, shut down, restart, pause, resume, force shut down, shut down all |
| **[3] Files** | Send to or receive from the shared folder, open it, how to mount it in the guest |
| **[4] Backup** | Create a backup, restore from a backup |
| **[5] Tools** | Open in browser, logs, resource usage, open storage folder, update image, clean up installation files, delete UI logos |
| **[6] Completely uninstall ZeroVM** | Removes everything (asks you to type `YES`) |
| **[7] Snapshot** | Take, revert, delete |
| **[8] Language** | Switch between Türkçe and English |

Prompts show defaults in brackets; press Enter to accept them. Yes/no questions accept `y` or `n` (the Turkish `e` / `h` and `EVET` also work).

## How it works

For each system ZeroVM runs one container named `zerovm-<id>` (for example `zerovm-windows_11`, `zerovm-linux_ubuntu`). A start is essentially:

```bash
docker run -d --name zerovm-<id> \
  -p 127.0.0.1:<web>:8006 \
  -p 127.0.0.1:<rdp or vnc>:<3389 or 5900> \
  -e RAM_SIZE=<n>G -e CPU_CORES=<n> -e DISK_SIZE=<n>G -e DISK_FMT=qcow2 -e AUDIO=Y \
  -e VERSION=<version>        # macOS and Windows images
  -e BOOT=<version or ISO URL> # Linux, BSD and custom systems
  -v <system folder>:/storage -v <shared folder>:/shared \
  --cap-add NET_ADMIN --stop-timeout 120 \
  [--device /dev/kvm | -e KVM=N] \
  <image>
```

- Disks are stored as `qcow2` inside the system's own folder, so a system is just a directory on your drive.
- All published ports are bound to `127.0.0.1` only, so nothing is exposed to your network.
- Starting a system that is already running just reconnects to it; ZeroVM never force-removes a running container.
- ZeroVM waits until the web console actually answers over HTTP before opening your browser, instead of only checking that the port is open.
- On Windows, KVM is checked inside WSL2; if it is missing you are told and can choose to continue in slow mode.
- Linux hosts use `sudo docker` automatically when your user is not in the `docker` group.

## Data layout

Everything ZeroVM stores lives in one folder, `~/ZeroVM` by default:

```
~/ZeroVM/
├── vms/            one folder per system: disk images, config.json
├── shared/         one folder per system, shared with the guest
├── snapshots/      one folder per system, one subfolder per snapshot
├── backups/        .tar backups
├── icons/          OS logos (.svg / .png / .webp / .jpg)
├── tools/          local iOS VM backends (vphone, qemu-ios)
├── registry.json   which system lives where
├── settings.json   interface language & app defaults
├── .welcome_done   marker: welcome wizard completed
└── .env_ready      marker: environment setup finished
```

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
| iOS | — | Native GPU window (Vulkan / OpenGL) |
| Custom | 8011 | VNC 5901 |

When you create a system ZeroVM picks ports that are not used by any other installed system and are currently free on your computer. You can change every port in **Settings** (allowed range 1024–65535) and add extra forwards such as `2222:22,8080:80` (host port : guest port), for example to reach an SSH server in the guest at `127.0.0.1:2222`.

**Connection modes**

- **Web browser (noVNC)**: works for every system. To hear sound in a Linux, BSD or macOS guest, open the noVNC *Settings → Advanced → Audio* option in the browser tab.
- **Windows RDP**: the Windows images create the user `Docker` (password `admin`). ZeroVM opens `mstsc` on Windows or `xfreerdp` / `remmina` on Linux with sound and clipboard. If the RDP service is not ready yet, it falls back to the browser.
- **Local VNC** (non-Windows guests): opens `remmina` or `vncviewer` when installed, otherwise falls back to the browser.

## Shared folders and file transfer

Each system has a folder on your computer, `~/ZeroVM/shared/<system id>`, that is mounted into the guest as `/shared`. In the GUI you can open that folder, drag files into the panel, and download files the guest placed there. In the terminal menu use **Files**.

How to reach it from inside the guest:

| Guest | Command / location |
| --- | --- |
| Windows | Type `\\host.lan\Data` into File Explorer |
| Linux | `sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared` |
| macOS | Run `sudo -S mount_9p shared` in Terminal, then open it from Finder → Go → Computer |
| BSD | Not supported |
| Android | `su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"` |
| iOS | Not supported |

Systems that were started before sharing was enabled need one restart. Sharing can be switched off per system in **Settings**. Uploads never overwrite an existing file; a name like `file (1).txt` is used instead. Symbolic links are skipped when copying folders.

## Snapshots, clones and backups

All three work on the system's folder, so the system must be **shut down** first.

- **Snapshots** are full copies stored in `~/ZeroVM/snapshots/<id>/<name>`. Taking one is atomic (written to a temporary folder first). Reverting swaps the current folder for the snapshot copy and only deletes the old state after the swap succeeded.
- **Clones** create a new independent system (`<id>_klon1`, `_klon2`, ...) with your chosen name, its own free ports and no extra port forwards.
- **Backups** are uncompressed `.tar` archives (default folder `~/ZeroVM/backups`). Restoring validates the archive before extracting: only regular files and folders are accepted, path traversal is rejected, the settings must name a known ZeroVM image, and an existing system is never overwritten.

Because these are plain copies, each snapshot, clone and backup needs as much free disk space as the system currently uses.

## OS logos

The GUI shows a letter badge for each system by default. To show real logos instead:

1. Click **Download logos** in the sidebar. ZeroVM downloads SVGs for any missing logo from public icon sets ([Simple Icons](https://simpleicons.org/), [Devicon](https://devicon.dev/), [Font Awesome Free](https://fontawesome.com/)) through the jsDelivr / Simple Icons CDNs. Dark logos are lightened so they stay visible in dark mode. Anything that cannot be found keeps its letter badge, and the log lists what was missed.
2. Or put your own files in `~/ZeroVM/icons` (**Logo folder** opens it). File names are the logo key, with a `.svg`, `.png`, `.webp` or `.jpg` extension.

Logo keys: `macos`, `windows`, `ubuntu`, `ubuntus`, `kubuntu`, `xubuntu`, `mint`, `zorin`, `debian`, `fedora`, `arch`, `cachy`, `manjaro`, `gentoo`, `nixos`, `kali`, `tails`, `suse`, `mx`, `alma`, `rocky`, `centos`, `slack`, `alpine`, `zima`, `freebsd`, `openbsd`, `netbsd`. Clones use the logo of the system they were cloned from.

Existing files are never replaced by the downloader. **Delete logos** (GUI) or **Delete UI logos** (terminal, Tools menu) removes them again. Logos are served to the page as sandboxed images with a restrictive content-security policy.

## Language

ZeroVM starts in **English**. Pick **Türkçe** in the sidebar selector (GUI) or in menu **[8] Dil / Language** (terminal) to switch. The choice is saved in `~/ZeroVM/settings.json` and used by both front ends from then on. The GUI reloads itself after switching.

Output produced by Docker, QEMU and the guest systems themselves is not translated.

## Configuration

| Setting | How |
| --- | --- |
| Data folder | Set the `ZEROVM_HOME` environment variable, e.g. `ZEROVM_HOME=/data/zerovm python3 zerovm_gui.py` |
| Per-system hardware, ports, notes, name | **Settings** in the GUI, or Systems → Settings in the terminal menu |
| Language | Sidebar selector / menu [8] |

Setting rules: RAM and CPU cannot exceed what your computer has; disks can only grow (up to 2048 GB); ports must be 1024–65535; port forwards use `host:guest` pairs. A system that is already running keeps its old settings until it is shut down and started again (**Restart** does both).

## Security notes

- The web interface listens on `127.0.0.1` on a random port and requires a one-time secret token that is part of the URL ZeroVM opens. Requests without the token or with a different `Host` header are rejected, so other websites in your browser cannot send commands to it.
- Do not share the URL: anyone with it, on your computer, can control your systems.
- Virtual machine consoles are published on `127.0.0.1` only. If you add port forwards they are also bound to `127.0.0.1`; expose them to your network yourself only if you understand the consequences.
- The default RDP account of the Windows images (`Docker` / `admin`) is meant for local use. Do not expose RDP to a network without changing it.
- ZeroVM stores the RDP credentials in the Windows Credential Manager (`cmdkey`) on Windows hosts so `mstsc` can connect without a prompt; the full uninstall removes that entry.
- Images are pulled from Docker Hub. Updating an image (**Update image**) pulls the newest version of that community image.

## Uninstalling

- **Delete system** removes one system, its snapshots and its container.
- **Delete logos** removes only `~/ZeroVM/icons`.
- **Uninstall completely** (GUI sidebar, or terminal menu [6]) removes **everything**: all ZeroVM containers, the three Docker images, every system disk (including custom locations), shared files, snapshots, backups, logos, settings, the registry, the stored RDP credential and leftover folders from older versions. The terminal asks you to type `YES`; the GUI asks for confirmation.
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
| Everything is very slow | KVM is off. On Linux make sure `/dev/kvm` exists and your user is in the `kvm` group (log out and in after setup). On Windows enable virtualization in the BIOS and nested virtualization for WSL2. |
| *"Port … is unavailable, … will be used"* | Informational. Another program or system uses that port; ZeroVM chose the next free one. |
| The page does not open after a start | The first start downloads the OS image and can take several minutes. Check the log panel, or **Show logs** / `docker logs zerovm-<id>`. |
| A system will not start after changing settings | Shut it down fully and start it again; the new settings are applied when the container is recreated. |
| RDP window does not open | Install `xfreerdp` (package `freerdp`) or `remmina` on Linux, or just use the browser connection. |
| No sound in the browser | Open noVNC's *Settings → Advanced → Audio* in the tab. |
| Delete / uninstall reports files that could not be removed | Close programs using the folder, start Docker so ZeroVM can remove root-owned files, then try again, or delete the listed folders manually. |
| A logo is missing after **Download logos** | Not every distribution has a logo in the public icon sets. Add your own file to `~/ZeroVM/icons` (see [OS logos](#os-logos)). |
| Android 13 (Bliss OS 16) freezes on boot | In the boot menu, select **No Hardware Acceleration** (or wait for software rendering fallback). |
| Reusing an already downloaded ISO | Copy your `.iso` into the VM's storage folder (`~/ZeroVM/vms/<vm_id>/`) as `custom.iso` before starting. |

## Limitations

- Host support is Linux and Windows only. The macOS, Windows and Linux guests run on x86-64 only; there is no ARM support.
- Snapshots, clones and backups are full offline copies, not instant or incremental, and require the system to be off.
- Disks can only be enlarged, never shrunk.
- Shared folders are not available for BSD guests.
- Installing the BSD systems and custom ISOs boots the installer from the ISO; you have to complete the operating system installation yourself. The installation media can be deleted afterwards with **Clean up ISO**, but only once the installation is fully finished.
- Only one long-running operation (install, clone, backup, ...) runs at a time.
- ZeroVM depends on the behaviour of third-party images; if one of them changes its options, a system may need an image update or a ZeroVM update.

## Project structure and development

```
zerovm.py       terminal interface and all shared logic
zerovm_gui.py   web interface (a self-contained copy of the same logic plus a
                small HTTP server and the single-page UI embedded as PAGE)
```

`zerovm_gui.py` is deliberately standalone so it can be run from a single file; the two files therefore contain the same core functions. Keep them in sync when you change shared behaviour.

**Web server API** (all requests need the token via the `X-Token` header or the `token` query parameter)

| Request | Purpose |
| --- | --- |
| `GET /` | The single-page interface |
| `GET /api/state` | Systems, catalog, backups, busy flag, log, logo list |
| `POST /api/action` | `{action, id, data}`: create, web, rdp, stop, kill, pause, unpause, restart, delete, clone, snap_take, snap_restore, snap_delete, settings, save_app_settings, welcome_install, refresh_welcome, pick_home, clear_log, backup, restore, logs, stats, update, cleanup, open_shared, open_storage, open_backups, open_home, open_icons, fetch_icons, delete_icons, set_lang, setup, uninstall, quit |
| `POST /upload?id=&name=` | Upload a file into a system's shared folder |
| `GET /download?id=&name=` | Download a file from a system's shared folder |
| `GET /icon?key=` | Serve a logo |

**Translations**

The source code is written with Turkish messages wrapped in `tr("...")`; the `EN` dictionary near the top of each file maps each Turkish text to its English version. English is shown by default, Turkish strings are shown when Turkish is selected, and any text missing from `EN` simply appears in Turkish. Messages with values use positional placeholders, for example `tr("[+] Restored: {}").format(name)`; keep the placeholders in the same order in the translation.

The web page has its own small dictionary, `EN_JS`, for the HTML and JavaScript texts: static text and attributes are translated by `trDom()` after every render, and dynamic strings go through `t()`.

To add a new text: write it in Turkish with `tr()` (or add it to the page markup), then add its English version to `EN` (or `EN_JS`). To add another language, add a code to `LANGS`, a dictionary for it, and an option to the selectors.

**Testing tips**

- The core functions can be imported without side effects; set `ZEROVM_HOME` to a temporary folder to experiment safely.
- `python3 -c "import ast,sys; ast.parse(open('zerovm_gui.py', encoding='utf-8').read())"` is a quick syntax check; the embedded page script can be checked by extracting it and running `node --check`.

## Legal notes

ZeroVM is only a management tool. It does not contain, distribute or license any operating system.

- **Windows**: the images download Windows directly from Microsoft's servers (typically an evaluation edition). You are responsible for holding a valid license for continued use.
- **macOS**: Apple's license agreement allows macOS to run only on Apple-branded hardware. Check the terms that apply to you before using the macOS systems.
- **Linux and BSD** distributions are downloaded from their official sources under their own licenses.
- The OS and distribution names and logos belong to their respective owners. Logos are not bundled with ZeroVM; they are downloaded on your request from public icon sets, or supplied by you, and are used only to label your own virtual machines.
- The Docker images used (`dockurr/macos`, `dockurr/windows`, `qemux/qemu`) are third-party projects with their own licenses and terms.

**License**: GPL-3.0

[↑ Türkçe sürüm aşağıda / Turkish version below](#türkçe)

---

# Türkçe

**Diller:** [English](#zerovm) · Türkçe (bu bölüm)

# ZeroVM (Türkçe)

Linux ve Windows bilgisayarlar için evrensel bir sanal makine yöneticisi. ZeroVM **macOS, Windows, Linux, BSD, Android ve iOS** sistemlerini (Docker/QEMU, Windows'ta Android için WSL2 KVM + QEMU ve iOS için yerel `vphone` / `qemu-ios` üzerinden) kurar ve çalıştırır; hepsini **yerel bir web arayüzünden** ya da **etkileşimli bir terminal menüsünden** yönetmenizi sağlar.

Sanallaştırmayı kendisi yapmaz: asıl işi [QEMU](https://www.qemu.org/) yapar ve topluluk imajları [`dockurr/macos`](https://github.com/dockur/macos), [`dockurr/windows`](https://github.com/dockur/windows) ve [`qemux/qemu`](https://github.com/qemus/qemu) içinde çalışır. ZeroVM; Docker kurulumunu, portları, diskleri, anlık görüntüleri, yedekleri, paylaşımlı klasörleri ve temizliği üstlenir, böylece tek bir `docker run` komutu yazmanız gerekmez.

> Arayüz **İngilizce** (varsayılan) ve **Türkçe** olarak kullanılabilir. Bkz. [Dil](#dil).

## İçindekiler

- [Özellikler](#özellikler)
- [Desteklenen sistemler](#desteklenen-sistemler)
- [Gereksinimler](#gereksinimler)
- [Hızlı başlangıç](#hızlı-başlangıç)
- [Web arayüzünü kullanma](#web-arayüzünü-kullanma)
- [Terminal menüsünü kullanma](#terminal-menüsünü-kullanma)
- [Nasıl çalışır](#nasıl-çalışır)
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

- 45 işletim sisteminin (macOS, Windows, Linux, BSD, Android, iOS) **tek tıkla kurulumu**; ayrıca bağlantısını verebildiğiniz her ISO.
- **İlk açılış Karşılama ve Kurulum Sihirbazı**: işletim sistemi, CPU, RAM, GPU ve sanallaştırma/KVM bilgilerini algılar, bağımlılıkları (`✓` / `✗`) kontrol eder, hangi VM'lerin akıcı çalışacağını gösterir, ZeroVM klasörünü dosya gezginiyle seçtirir, canlı indirme ilerleme çubukları gösterir ve yalnızca eksik bağımlılıkları tek UAC onaylı tek terminal akışında kurar (gerekirse en sonda bir kez yeniden başlatma ister, sonraki açılışlarda bir daha sormaz).
- **Windows 7 Legacy Uyumluluğu**: Windows 7 Ultimate kurulumda eksik CD/DVD/USB 3.0 sürücüsü hatasını önlemek için otomatik olarak `DISK_TYPE=ide`, `BOOT_MODE=windows_legacy` ve `VERSION=7u` kullanır.
- Aynı veriyi paylaşan **iki arayüz**: tarayıcıdaki GUI ve terminal menüsü.
- **Otomatik ortam kurulumu**: Docker'ı, Windows'ta WSL2 + Ubuntu-22.04 KVM + QEMU/OVMF/noVNC paketlerini ve Linux paketlerini (Ubuntu/Debian/Arch/Fedora/openSUSE/Alpine/Gentoo/NixOS) kurar ve başlatır.
- **Android ve iOS VM desteği**: Android (Bliss OS 16/15/14, Android-x86 9.0/8.1) Windows'ta gerçek WSL2 `/dev/kvm` + QEMU hızlandırmasıyla; iOS ise yerel VM altyapılarıyla (`atomsprout/vphone-windows` / `YahiaAngelo/vphone-linux` ve `mada-02/iOS-Emulator` `qemu-ios`) çalışır.
- **Güç kontrolü**: başlat, güvenli kapat, yeniden başlat, duraklat, devam ettir ve zorla kapat.
- Sistem başına **donanım ayarları**: RAM, CPU çekirdeği, disk boyutu (büyütülebilir), portlar, ek port yönlendirme, not ve görünen ad.
- **Anlık görüntüler**, **klonlar** ve geri yüklenebilen **`.tar` yedekleri**.
- Bilgisayar ile sanal sistem arasında **paylaşımlı klasör**; GUI'de sürükle-bırak ile yükleme ve indirme.
- **Bağlantı seçenekleri**: tarayıcıda noVNC, Windows için RDP ya da yerel VNC istemcisi.
- **Otomatik port seçimi**: kullanılan portlar atlanır, birden fazla sistem yan yana çalışabilir.
- Tek düğmeyle indirilebilen (ya da sizin ekleyebileceğiniz) **işletim sistemi logoları**.
- **Kaynak kullanımı** (çalışan sistem başına CPU ve RAM), konteyner günlükleri ve imaj güncelleme.
- Konteynerleri, imajları, diskleri ve tüm ZeroVM dosyalarını silen **tam kaldırma**.
- İstediğiniz an değiştirilebilen **İngilizce ve Türkçe** arayüz.
- Üçüncü taraf Python paketi yok: yalnızca standart kütüphane.

## Desteklenen sistemler

| Aile | Sürümler |
| --- | --- |
| **macOS** | Sequoia (15), Sonoma (14), Ventura (13), Monterey (12), Big Sur (11) |
| **Windows** | Windows 11 Pro, Windows 10 Pro, Windows 10 LTSC, Windows 8.1 Pro, Windows 7 Ultimate |
| **Linux** | Ubuntu Desktop, Ubuntu Server, Kubuntu, Xubuntu, Linux Mint, Zorin OS, Debian, Fedora, Arch Linux, CachyOS, Manjaro, Gentoo, NixOS, Kali Linux, Tails, openSUSE, MX Linux, AlmaLinux, Rocky Linux, CentOS, Slackware, Alpine Linux, ZimaOS |
| **BSD** | FreeBSD 15.1, OpenBSD 8.0, NetBSD 11.1 (resmi AMD64 ISO'ları) |
| **Android** | Bliss OS 16 (Android 13), Bliss OS 15 (Android 12L), Bliss OS 14 (Android 11), Android-x86 9.0 (Pie), Android-x86 8.1 (Oreo) |
| **iOS** | iOS 27 (iPhone 16 · `vphone`), iOS 27.1 (iPhone Duo · `vphone`), iPadOS 27 (iPad mini · `vphone`), iPhone OS / iOS 1–7 (`qemu-ios`) |
| **Özel** | Doğrudan indirilebilen herhangi bir `.iso`, `.qcow2` veya `.img` bağlantısı |

Varsayılan disk boyutları 12 GB (Alpine) ile 64 GB (macOS, Windows 10/11) arasındadır. Sistemi oluştururken farklı bir boyut seçebilir, sonradan büyütebilirsiniz.

Bazı sistemler başlatılırken giriş ipucu yazdırır; örneğin Arch Linux (`arch` / `arch`) ile Alpine, FreeBSD ve NetBSD (`root`, şifresiz).

## Gereksinimler

**Ana sistem (host)**

- Linux (Ubuntu, Debian, Arch, Fedora, openSUSE ve Alpine'da otomatik kurulum vardır; Gentoo ve NixOS'ta yönlendirmeli kurulum sunulur) veya
- BIOS/UEFI'de sanallaştırma açık Windows 10/11 (WSL2 ve Docker Desktop'ı ZeroVM sizin için kurar).

macOS ana sistem olarak desteklenmez.

**Yazılım**

- Python 3.8 veya üstü (ek paket gerekmez).
- Docker. ZeroVM sizin için kurup başlatabilir (bkz. [Hızlı başlangıç](#hızlı-başlangıç)).
- Linux'ta isteğe bağlı: sesli tam ekran RDP için `xfreerdp` / `remmina`, yerel VNC için `vncviewer` veya `remmina`. Web arayüzü bunlarsız da çalışır.

**Donanım**

- Donanım sanallaştırmalı bir işlemci (Intel VT-x / AMD-V). `/dev/kvm` varsa sistemler neredeyse yerel hızda çalışır; yoksa ZeroVM yavaş yazılım emülasyonuna geçer ve bunu size söyler.
- Çalıştırmak istediğiniz sistemler için yeterli RAM ve disk. Varsayılan olarak yeni bir sisteme RAM'inizin yarısı (2 ile 8 GB arası; macOS ve Windows için en az 4 GB) ve CPU çekirdeklerinizin yarısı (2 ile 8) verilir.
- Her sistemin ilk açılışı için internet bağlantısı: işletim sistemi imajı o sırada indirilir.

## Hızlı başlangıç

1. `zerovm.py` ve `zerovm_gui.py` dosyalarını aynı klasöre indirin.
2. Tercih ettiğiniz arayüzü başlatın.

**Web arayüzü**

```bash
python3 zerovm_gui.py
```

Tarayıcınız özel bir yerel adreste otomatik açılır. İlk açılışta **Karşılama ve İlk Kurulum** ekranı donanımınızı ve bağımlılıklarınızı kontrol eder, dil ve ZeroVM klasörünü seçtirip eksikleri tek tıkla kurar (sonraki açılışlarda doğrudan sanal makineler açılır; bağımlılıkları istediğiniz zaman **Ayarlar** içinden yeniden kontrol edebilirsiniz).

**Terminal menüsü**

```bash
python3 zerovm.py
```

Windows'ta terminal sürümü yönetici iznini kendisi ister. Linux'ta gerektiğinde `sudo` kullanır.

3. **Yeni sistem**'i seçin, platformu ve sürümü belirleyin, isterseniz RAM / CPU / disk değerlerini değiştirin ve **Oluştur**'a basın. İmaj iner, makine açılır ve ekranı tarayıcınızda görünür.

Linux'ta Docker'ı yeni kurduysanız **oturumu kapatıp açmanız** (kullanıcınızın `docker` grubuna girmesi için), Windows'ta ise bilgisayarı **bir kez yeniden başlatıp** Docker Desktop'ı açmanız gerekir.

## Web arayüzünü kullanma

Pencerenin üç bölümü vardır: sistemlerinizin listelendiği kenar çubuğu, seçili sistemin ayrıntıları ve altta ZeroVM'in ne yaptığını gösteren günlük paneli.

**Kenar çubuğu**

- **Yeni sistem**: katalogdan ya da özel bir ISO bağlantısından sistem oluşturur.
- Arama kutusu ve kurulu sistemlerin listesi; her birinin durum noktası vardır (çalışıyor, duraklatıldı, kapalı).
- **Yedekten geri yükle**: yedekler klasörünüzden bir `.tar` yedeği seçip geri yükler.
- **ZeroVM klasörü**, **Logoları indir**, **Logo klasörü**, **Logoları sil**, **Kaynak kullanımı**, **Ayarlar** (dil, dosya gezginiyle ZeroVM klasörü seçimi, varsayılan RAM/CPU/port, bağımlılık kontrolü), **Tamamen kaldır**, **Çıkış**.

**Sistem sayfası**

- **Başlat** sistemi tarayıcıda açar (gerekirse önce kurar ve açar). **RDP / VNC** bunun yerine yerel bir istemciyle bağlanır.
- **Kapat** güvenli (ACPI) kapatmadır, en fazla iki dakika sürebilir. **Yeniden başlat** konteyneri yeniden oluşturur; değişen ayarlar böylece uygulanır. **Duraklat** ve **Devam ettir** sistemi dondurur ve çözer. **Zorla kapat** fişi çekmekle aynıdır.
- **Donanım** bellek, işlemci, disk kullanımı ve portları gösterir; **Ayarlar** bunları düzenler.
- **Anlık görüntüler**: anlık görüntü alır, geri döner ve siler.
- **Dosya paylaşımı**: dosyaları panele sürükleyerek sanal sisteme gönderirsiniz; sistemin içinden paylaşım klasörüne koyduğunuz dosyaları indirebilirsiniz.
- **Araçlar**: klonla, yedek al, günlükleri göster, depolama klasörünü aç, imajı güncelle, ISO dosyalarını temizle, sistemi sil.

Uzun süren işlemler (kurulum, klonlama, yedekleme) tek tek çalışır; arayüz bir dönen simge gösterir ve ilki bitmeden ikincisine izin vermez.

## Terminal menüsünü kullanma

GUI'nin yaptığı her şey numaralı menüden de yapılabilir:

| Menü | İçerik |
| --- | --- |
| **[1] Sistem** | Yeni kur, ayarlar, klonla, bilgi, sil |
| **[2] Güç** | Başlat, kapat, yeniden başlat, duraklat, devam ettir, zorla kapat, tümünü kapat |
| **[3] Dosya** | Paylaşım klasörüne gönder veya oradan al, klasörü aç, sanal sistemde nasıl bağlanacağı |
| **[4] Yedek** | Yedek al, yedekten yükle |
| **[5] Araçlar** | Tarayıcıda aç, günlükler, kaynak kullanımı, depolama klasörünü aç, imajı güncelle, kurulum dosyalarını temizle, arayüz logolarını sil |
| **[6] ZeroVM'i Tamamen Kaldır** | Her şeyi siler (`EVET` yazmanızı ister) |
| **[7] Anlık Görüntü** | Al, geri dön, sil |
| **[8] Dil / Language** | Türkçe ile English arasında geçiş |

Sorularda varsayılan değerler köşeli parantez içinde gösterilir; kabul etmek için Enter'a basın. Evet/hayır sorularında hem `e` / `h` hem de `y` / `n` kabul edilir (`EVET` ve `YES` de çalışır).

## Nasıl çalışır

ZeroVM her sistem için `zerovm-<kimlik>` adında bir konteyner çalıştırır (örneğin `zerovm-windows_11`, `zerovm-linux_ubuntu`). Başlatma özünde şudur:

```bash
docker run -d --name zerovm-<kimlik> \
  -p 127.0.0.1:<web>:8006 \
  -p 127.0.0.1:<rdp veya vnc>:<3389 veya 5900> \
  -e RAM_SIZE=<n>G -e CPU_CORES=<n> -e DISK_SIZE=<n>G -e DISK_FMT=qcow2 -e AUDIO=Y \
  -e VERSION=<sürüm>              # macOS ve Windows imajları
  -e BOOT=<sürüm veya ISO adresi> # Linux, BSD ve özel sistemler
  -v <sistem klasörü>:/storage -v <paylaşım klasörü>:/shared \
  --cap-add NET_ADMIN --stop-timeout 120 \
  [--device /dev/kvm | -e KVM=N] \
  <imaj>
```

- Diskler, sistemin kendi klasöründe `qcow2` olarak saklanır; yani bir sistem, diskinizde sadece bir klasördür.
- Yayınlanan tüm portlar yalnızca `127.0.0.1`'e bağlanır; ağınıza hiçbir şey açılmaz.
- Zaten çalışan bir sistemi başlatmak yalnızca ona yeniden bağlanır; ZeroVM çalışan bir konteyneri asla zorla silmez.
- ZeroVM, tarayıcıyı açmadan önce yalnızca portun açık olmasına değil, web konsolunun HTTP üzerinden gerçekten yanıt vermesine bakar.
- Windows'ta KVM, WSL2 içinde denetlenir; yoksa size söylenir ve yavaş modda devam etmeyi seçebilirsiniz.
- Kullanıcınız `docker` grubunda değilse Linux'ta otomatik olarak `sudo docker` kullanılır.

## Veri düzeni

ZeroVM'in sakladığı her şey tek klasörde durur; varsayılan olarak `~/ZeroVM`:

```
~/ZeroVM/
├── vms/            her sistem için bir klasör: disk imajları, config.json
├── shared/         her sistem için bir klasör, sanal sistemle paylaşılır
├── snapshots/      her sistem için bir klasör, her anlık görüntü için bir alt klasör
├── backups/        .tar yedekleri
├── icons/          işletim sistemi logoları (.svg / .png / .webp / .jpg)
├── tools/          yerel iOS VM araçları (vphone, qemu-ios)
├── registry.json   hangi sistemin nerede olduğu
├── settings.json   arayüz dili ve uygulama varsayılanları
├── .welcome_done   işaret: karşılama sihirbazı tamamlandı
└── .env_ready      işaret: ortam kurulumu tamamlandı
```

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
| iOS | — | Yerel GPU penceresi (Vulkan / OpenGL) |
| Özel | 8011 | VNC 5901 |

Sistem oluştururken ZeroVM, kurulu diğer sistemlerin kullanmadığı ve bilgisayarınızda o an boş olan portları seçer. Tüm portları **Ayarlar**'dan değiştirebilirsiniz (izin verilen aralık 1024–65535). Ayrıca `2222:22,8080:80` gibi ek yönlendirmeler (ana sistem portu : sanal sistem portu) ekleyebilirsiniz; örneğin sanal sistemdeki bir SSH sunucusuna `127.0.0.1:2222` üzerinden ulaşmak için.

**Bağlantı yöntemleri**

- **Web tarayıcısı (noVNC)**: tüm sistemlerde çalışır. Linux, BSD veya macOS sistemlerinde ses için tarayıcı sekmesinde noVNC'nin *Settings → Advanced → Audio* seçeneğini açın.
- **Windows RDP**: Windows imajları `Docker` kullanıcısını (parola `admin`) oluşturur. ZeroVM Windows'ta `mstsc`, Linux'ta `xfreerdp` / `remmina` programını ses ve pano ile açar. RDP servisi henüz hazır değilse tarayıcıya döner.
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

Paylaşım özelliğinden önce başlatılmış sistemlerin bir kez yeniden başlatılması gerekir. Paylaşım, **Ayarlar**'dan sistem bazında kapatılabilir. Yüklemeler var olan bir dosyanın üzerine yazmaz; bunun yerine `dosya (1).txt` gibi bir ad kullanılır. Klasörler kopyalanırken sembolik bağlantılar atlanır.

## Anlık görüntü, klon ve yedek

Üçü de sistemin klasörü üzerinde çalışır, bu yüzden sistemin önce **kapatılmış** olması gerekir.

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

ZeroVM **İngilizce** açılır. **Türkçe**'yi kenar çubuğundaki seçiciden (GUI) ya da **[8] Dil / Language** menüsünden (terminal) seçebilirsiniz. Seçim `~/ZeroVM/settings.json` dosyasına kaydedilir ve bundan sonra iki arayüz de onu kullanır. GUI dili değiştirince kendini yeniler.

Docker, QEMU ve sanal sistemlerin kendi çıktıları çevrilmez.

## Yapılandırma

| Ayar | Nasıl |
| --- | --- |
| Veri klasörü | `ZEROVM_HOME` ortam değişkenini ayarlayın, örn. `ZEROVM_HOME=/data/zerovm python3 zerovm_gui.py` |
| Sistem başına donanım, port, not, ad | GUI'de **Ayarlar** ya da terminal menüsünde Sistem → Ayarlar |
| Dil | Kenar çubuğu seçicisi / menü [8] |

Ayar kuralları: RAM ve CPU bilgisayarınızdakini aşamaz; diskler yalnızca büyüyebilir (en fazla 2048 GB); portlar 1024–65535 arasında olmalı; port yönlendirmeleri `ana:konuk` çiftleridir. Çalışmakta olan bir sistem, kapatılıp yeniden başlatılana kadar eski ayarlarını korur (**Yeniden başlat** ikisini de yapar).

## Güvenlik notları

- Web arayüzü `127.0.0.1` üzerinde rastgele bir portta dinler ve ZeroVM'in açtığı adresin içindeki tek seferlik gizli bir anahtarı ister. Anahtarı olmayan veya farklı bir `Host` başlığı taşıyan istekler reddedilir; böylece tarayıcınızdaki diğer web siteleri ona komut gönderemez.
- Adresi paylaşmayın: bilgisayarınızdaki herkes onunla sistemlerinizi yönetebilir.
- Sanal makine konsolları yalnızca `127.0.0.1` üzerinde yayınlanır. Eklediğiniz port yönlendirmeleri de `127.0.0.1`'e bağlanır; bunları ağınıza açmayı yalnızca sonuçlarını biliyorsanız kendiniz yapın.
- Windows imajlarındaki varsayılan RDP hesabı (`Docker` / `admin`) yerel kullanım içindir. Değiştirmeden RDP'yi bir ağa açmayın.
- Windows ana sistemlerde `mstsc` soru sormadan bağlanabilsin diye RDP bilgileri Windows Kimlik Bilgisi Yöneticisi'ne (`cmdkey`) kaydedilir; tam kaldırma bu kaydı siler.
- İmajlar Docker Hub'dan çekilir. **İmajı güncelle**, o topluluk imajının en yeni sürümünü çeker.

## Kaldırma

- **Sistemi sil** tek bir sistemi, anlık görüntülerini ve konteynerini siler.
- **Logoları sil** yalnızca `~/ZeroVM/icons` klasörünü siler.
- **Tamamen kaldır** (GUI kenar çubuğu ya da terminal menüsü [6]) **her şeyi** siler: tüm ZeroVM konteynerleri, üç Docker imajı, her sistem diski (özel konumlar dahil), paylaşılan dosyalar, anlık görüntüler, yedekler, logolar, ayarlar, kayıt dosyası, saklanan RDP kimlik bilgisi ve eski sürümlerden kalan klasörler. Terminal `EVET` yazmanızı, GUI onay vermenizi ister.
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
| Her şey çok yavaş | KVM kapalı. Linux'ta `/dev/kvm` dosyasının var olduğundan ve kullanıcınızın `kvm` grubunda olduğundan emin olun (kurulumdan sonra oturumu kapatıp açın). Windows'ta BIOS'ta sanallaştırmayı ve WSL2 için iç içe sanallaştırmayı açın. |
| *"… portu kullanılamıyor, … kullanılacak"* | Bilgilendirme. O portu başka bir program ya da sistem kullanıyor; ZeroVM bir sonraki boş portu seçti. |
| Başlattıktan sonra sayfa açılmıyor | İlk açılışta işletim sistemi imajı iner ve birkaç dakika sürebilir. Günlük paneline, **Günlükleri göster**'e ya da `docker logs zerovm-<kimlik>` komutuna bakın. |
| Ayarları değiştirdikten sonra sistem açılmıyor | Sistemi tamamen kapatıp yeniden başlatın; yeni ayarlar konteyner yeniden oluşturulurken uygulanır. |
| RDP penceresi açılmıyor | Linux'ta `xfreerdp` (paket adı `freerdp`) veya `remmina` kurun ya da tarayıcı bağlantısını kullanın. |
| Tarayıcıda ses yok | Sekmede noVNC'nin *Settings → Advanced → Audio* seçeneğini açın. |
| Silme / kaldırma bazı dosyaların silinemediğini söylüyor | Klasörü kullanan programları kapatın, ZeroVM root'a ait dosyaları silebilsin diye Docker'ı başlatın ve tekrar deneyin ya da listelenen klasörleri elle silin. |
| **Logoları indir**'den sonra bir logo eksik | Her dağıtımın herkese açık simge setlerinde logosu yoktur. Kendi dosyanızı `~/ZeroVM/icons` klasörüne ekleyin (bkz. [İşletim sistemi logoları](#işletim-sistemi-logoları)). |
| Android 13 (Bliss OS 16) açılışta takılıyor | Açılış menüsünde **No Hardware Acceleration** seçeneğini seçin. |
| İndirilmiş bir ISO'yu tekrar indirmeden kullanma | `.iso` dosyanızı VM klasörünün (`~/ZeroVM/vms/<vm_id>/`) içine **`custom.iso`** adıyla kopyalayıp başlatın. |

## Sınırlamalar

- Ana sistem olarak yalnızca Linux ve Windows desteklenir. macOS, Windows ve Linux sanal sistemleri yalnızca x86-64'te çalışır; ARM desteği yoktur.
- Anlık görüntü, klon ve yedekler tam çevrimdışı kopyalardır; anında ya da artımlı değildir ve sistemin kapalı olmasını gerektirir.
- Diskler yalnızca büyütülebilir, küçültülemez.
- BSD sistemlerinde paylaşımlı klasör yoktur.
- BSD sistemlerinin ve özel ISO'ların kurulumu, ISO'daki kurucuyu açar; işletim sisteminin kurulumunu kendiniz tamamlamanız gerekir. Kurulum medyası sonradan **ISO temizle** ile silinebilir, ancak yalnızca kurulum tamamen bittiyse.
- Aynı anda yalnızca bir uzun işlem (kurulum, klonlama, yedekleme, ...) çalışır.
- ZeroVM üçüncü taraf imajların davranışına bağlıdır; bunlardan biri seçeneklerini değiştirirse bir sistemin imaj güncellemesine ya da ZeroVM güncellemesine ihtiyacı olabilir.

## Proje yapısı ve geliştirme

```
zerovm.py       terminal arayüzü ve ortak mantığın tamamı
zerovm_gui.py   web arayüzü (aynı mantığın bağımsız bir kopyası, küçük bir HTTP
                sunucusu ve PAGE olarak gömülü tek sayfalık arayüz)
```

`zerovm_gui.py` tek dosyadan çalışabilsin diye bilerek bağımsızdır; bu yüzden iki dosyada aynı çekirdek fonksiyonlar bulunur. Ortak bir davranışı değiştirdiğinizde ikisini de güncelleyin.

**Web sunucusu API'si** (tüm isteklerde anahtar, `X-Token` başlığıyla ya da `token` sorgu parametresiyle gönderilmelidir)

| İstek | Amaç |
| --- | --- |
| `GET /` | Tek sayfalık arayüz |
| `GET /api/state` | Sistemler, katalog, yedekler, meşgul bayrağı, günlük, logo listesi |
| `POST /api/action` | `{action, id, data}`: create, web, rdp, stop, kill, pause, unpause, restart, delete, clone, snap_take, snap_restore, snap_delete, settings, save_app_settings, welcome_install, refresh_welcome, pick_home, clear_log, backup, restore, logs, stats, update, cleanup, open_shared, open_storage, open_backups, open_home, open_icons, fetch_icons, delete_icons, set_lang, setup, uninstall, quit |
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
- **macOS**: Apple'ın lisans sözleşmesi, macOS'un yalnızca Apple markalı donanımda çalışmasına izin verir. macOS sistemlerini kullanmadan önce size uygulanan koşulları kontrol edin.
- **Linux ve BSD** dağıtımları, kendi lisansları altında resmi kaynaklarından indirilir.
- İşletim sistemi ve dağıtım adları ile logoları ilgili sahiplerine aittir. Logolar ZeroVM ile birlikte gelmez; isteğiniz üzerine herkese açık simge setlerinden indirilir ya da sizin tarafınızdan sağlanır ve yalnızca kendi sanal makinelerinizi etiketlemek için kullanılır.
- Kullanılan Docker imajları (`dockurr/macos`, `dockurr/windows`, `qemux/qemu`) kendi lisansları ve koşulları olan üçüncü taraf projelerdir.

**Lisans**: GPL-3.0

[↑ English version above](#zerovm)
