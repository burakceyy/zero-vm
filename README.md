<div align="center">

# ZeroVM

**Manage virtual machines from a browser or a terminal.**

**English** · [Türkçe](#turkce)

[Quick start](#start) · [Guest catalog](#catalog) · [Homelab](#server) · [CLI](#cli) · [Backups](#data) · [Troubleshooting](#help)

![ZeroVM desktop dashboard and mobile layout with a live monitor](docs/dashboard.webp)

<sub>Windows · Linux · macOS · Android / Termux &nbsp; | &nbsp; QEMU · Docker &nbsp; | &nbsp; GPL-3.0</sub>

</div>

Start an installer, watch it boot in the dashboard, then open the console in a new tab. Switch to the terminal later to inspect logs or take a backup. Both interfaces use the same accounts, settings and VM files when run as the same host user with the same data directory.

<a id="start"></a>
## Quick start

Download the [source archive](https://github.com/burakceyy/zero-vm/archive/refs/heads/main.zip) and extract it, or clone the repository. Keep the three Python files together. Run **one** of the following from the project directory.

| Host | Web dashboard | Terminal menu |
| :--- | :--- | :--- |
| Windows · PowerShell | `python zerovm_gui.py` | `python zerovm.py` |
| Linux · macOS · Termux | `python3 zerovm_gui.py` | `python3 zerovm.py` |

Use a maintained Python 3 release. ZeroVM itself uses the standard library; no `pip install` or frontend build is needed. The selected engine, guest tools and installation media are separate downloads. The browser viewer loads [noVNC](https://github.com/novnc/noVNC) 1.6.0 from jsDelivr.

1. **Sign in.** Open the URL printed in the terminal. Use the setup key for the first web account, or create it interactively in the CLI. The first user is the administrator. Save the recovery key.
2. **Choose an engine.** Review the detected hardware, acceleration, dependencies and storage location. Setup may request elevated privileges or a reboot.
3. **Create a VM.** Choose **New system** or **System → Install**, then family, architecture, release and optional sub-version. Check RAM, CPU, disk and network. Start with localhost.
4. **Finish installation.** Follow the log and the guest installer. A downloaded ISO is not an installed OS. Once it boots from disk, shut down the guest and [make a backup](#data).

### Which engine?

| Mode | What happens when you create a VM |
| :--- | :--- |
| `qemu` | Runs eligible guests directly on the host. Good for the integrated viewer, ISOs and retro hardware. Needs `qemu-img` and the emulator for the target architecture. |
| `docker` | Default when unset. Uses container images such as `dockurr/windows`, `dockurr/macos` and `qemux/qemu`. Some entries still require a native emulator. |
| `both` | Installs both sets of tools. Choose per compatible VM; Docker handles entries without a direct QEMU path. |

Changing the default **does not convert existing disks**. Keep the old engine until you have checked all installed VMs. Removing unused dependencies is a separate operation.

<details>
<summary><b>Host requirements and hardware acceleration</b></summary>

| Host | Setup and limits |
| :--- | :--- |
| Windows 10/11 | Native QEMU can use WHPX. Docker Desktop uses WSL2. Setup can modify `.wslconfig` and restart WSL; save work in other distributions first. Android has a separate WSL2/KVM path where available. |
| Linux | Package setup covers Debian/Ubuntu, Arch, Fedora, openSUSE and Alpine. Gentoo and NixOS may need manual steps. Check `/dev/kvm` access and sign in again after group changes. |
| macOS | Use Python directly, not `install.sh`. Homebrew supplies QEMU. Compatible native guests can use HVF. The installed macOS disk path that reuses Docker arguments is Intel-only. Apple Silicon emulates x86 guests. |
| Android / Termux | QEMU only. Run `bash install.sh --no-service` without `sudo`. Open the printed address in a browser. Expect software emulation unless the kernel and permissions allow KVM. |

Enable VT-x/AMD-V where applicable. Cross-architecture emulation generally uses TCG and can be much slower. Leave memory and disk space for the host, downloads and full copies. Guest-specific limits take precedence over defaults.

</details>

## Dashboard and console

| In the dashboard | In the QEMU viewer |
| :--- | :--- |
| Search VMs, see running counts and allocated resources, edit labels and notes. | Collapse the sidebar, scale the picture, toggle automatic resizing or view-only mode. |
| Watch the selected VM on a read-only monitor. Click it or **Open screen** for an interactive tab. | Check connection state and resolution, change quality, reconnect or take a screenshot. |
| Start, pause, resume, stop or restart. Inspect the live log, resource graphs and download progress. | Lock the pointer, type text, send Ctrl+Alt+Del, Win, Alt+Tab, Alt+F4 or Print Screen. |

**Fullscreen:** click the small tab at the bottom to reveal the toolbar. Click again to hide it. Prefer shutting down inside the guest or via ACPI. Reset and forced power-off can lose unsaved data.

The live monitor needs a running or paused VM with a compatible VNC endpoint (host QEMU, native macOS or WSL QEMU). Pointer tracking works between dashboard and viewer tabs on the same origin. Docker consoles, native iOS windows and ARM32 terminals are different paths. Power controls require backend support.

<details>
<summary><b>Gallery · viewer, fullscreen, scenes and shutdown</b></summary>

| [QEMU](docs/viewer.webp) | [Fullscreen](docs/fullscreen.webp) |
| :---: | :---: |
| ![QEMU](docs/viewer.webp) | ![Toolbar](docs/fullscreen.webp) |

<p align="center"><img src="docs/scenes.webp" alt="ZeroVM · OS scenes" width="640"></p>

![Dashboard shutdown](docs/shutdown.webp)

Screenshots use demo data and a simulated VNC stream, not a guest compatibility test.

</details>

<details>
<summary><b>Appearance, shortcuts and logos</b></summary>

- **Appearance:** Auto, Black, Synthwave, Forest, Sunset and Light. Move the sidebar, action bar and log, change the column count or reorder cards. Browser preferences use the `zvui` cookie. The English/Turkish language setting is shared with the CLI.
- **Scenes:** glass for Windows, waves for Apple systems, orbits for Linux, circuits for Android, phosphor for BSD/retro and aurora for custom systems. Motion follows VM state. Choose Vivid, Balanced, Off or switch back to the landscape.
- **Shortcuts:** <kbd>/</kbd> search · <kbd>N</kbd> new VM · <kbd>K</kbd> resources (admin) · <kbd>Esc</kbd> close mobile sidebar.
- **Logos:** download missing icons or add `ubuntu.svg`, `debian.png`, etc. to `icons/`. SVG, PNG, WebP and JPEG are recognized. Version-specific Windows graphics and generated badges cover missing or broken images. Back up custom icons before clearing the folder.

</details>

<a id="catalog"></a>
## Guest catalog

**222 catalog entries** before engine filtering. A record can represent an architecture or edition and offer several releases. This is not a count of unique or tested VMs. Use the release picker for the current list.

| Family | Entries | Examples |
| :--- | ---: | :--- |
| Windows | 74 | 1.01–3.11, 9x, NT, XP, Vista, 7–11, LTSC, Server, ARM64 |
| Linux | 68 | Ubuntu, Debian, Mint, Fedora, Arch, Alpine, ZimaOS, SystemRescue, Clonezilla |
| Apple | 40 | System 1, Mac OS Classic, PowerPC, Mac OS X, macOS Tahoe |
| Android | 15 | Android-x86 1.6–9.0, Bliss OS 14–16 |
| BSD | 13 | FreeBSD, OpenBSD, NetBSD, DragonFly BSD, GhostBSD, MidnightBSD, OPNsense |
| Other | 8 | Haiku, ReactOS, FreeDOS, MINIX, 9front, TempleOS |
| iOS / iPadOS | 4 | `vphone`, `qemu-ios` · experimental |

**Custom media:** give the VM a name, architecture and direct HTTP(S) download URL. Prefer a bootable ISO. The CLI also accepts `.img` and `.qcow2` URLs; disk-image handling depends on the engine. A download page is not an image.

<details>
<summary><b>Downloads, retro machines and guest-specific notes</b></summary>

| Topic | What to know |
| :--- | :--- |
| Downloads | Supported media downloads can use mirrors, retries and parallel segments. Resume interrupted transfers or remove partial files from **Downloads**. Resume depends on the source. Clean installation media only after the guest boots independently. |
| Windows | Some releases require manual installation. Windows Server 2012 and 2012 R2 share a base ID. Sub-versions can also share IDs; check the target before installing. Keep unsupported releases isolated. |
| Windows 1.x–3.x | Place `.img` or `.ima` floppies in the VM directory. Use **Change floppy** while running. QMP is required. |
| Classic Mac | PowerPC and 68k entries require the matching QEMU binaries. Quadra 800 emulation needs a legally obtained `q800.rom` in the VM directory. |
| macOS | Some entries use recovery media and OpenCore; others require your media. The `docker-osx` path for 10.13–10.15 keeps the disk inside the container. Do not remove it as a disposable container. |
| ARM32 | Experimental terminal path. Requires `qemu-system-arm` and `qemu-img`. No browser console or pause; default RAM cap is 2 GB. |
| iOS / iPadOS | Separate native window, not noVNC. For `vphone`, finish backend setup or import the device, check `Disk.img`, then start again. Windows offers Safe Mode. Third-party tools, firmware and GPU support vary. |

</details>

<a id="server"></a>
## Homelab and remote access

For a private server, keep the dashboard on loopback and use SSH. Run the first command on the server and the second on your computer, replacing `user@server`.

```bash
python3 zerovm_gui.py --headless --no-browser --host 127.0.0.1 --port 8090
```

```bash
ssh -N -L 8090:127.0.0.1:8090 user@server
```

Open `https://127.0.0.1:8090` using the scheme printed by the server. The GUI normally picks a free port, not necessarily 8090. OpenSSL creates a self-signed certificate. If that fails, automatic HTTP fallback is limited to localhost. Supply `--ssl-cert` and `--ssl-key` together for your own certificate.

> [!IMPORTANT]
> Dashboard access and VM access are separate. A LAN console, RDP port or standalone QEMU viewer can be reachable **without dashboard sign-in**. Never expose them directly to the internet. Restrict firewall rules, use a VPN or SSH and change guest defaults before enabling LAN.

<details>
<summary><b>Linux installer and systemd service</b></summary>

Review [install.sh](install.sh) first. Run from the source folder. Choose **one** installation mode:

| Goal | Command |
| :--- | :--- |
| CLI and manual web startup | `sudo bash install.sh --engine qemu --no-service` |
| Persistent LAN dashboard | `sudo bash install.sh --engine both --with-service --port 8090` |
| Check the service | `systemctl status zerovm-web.service` |
| Recent logs | `sudo journalctl -u zerovm-web.service -n 50` |

The script installs `zerovm` and `zerovm-web` wrappers. `--dir` sets the program directory (Linux: `/opt/zerovm`); `--home` sets data storage. Use a dedicated directory. Termux uses `$PREFIX` instead.

`--auto`, `-y` and `--yes` skip installer questions and can enable the service. The service binds `0.0.0.0`, may open the firewall and reads `/etc/zerovm/zerovm-web.env`. Protect that file and startup logs. Without running systemd, start `zerovm-web` manually. Do not start another server on the same port.

</details>

<details>
<summary><b>Ports, RDP, VNC and reverse proxies</b></summary>

- VM web port candidates: macOS `8006`, Windows `8007`, Linux `8008`, BSD `8009`, Android `8010`, other/custom `8011`. The base is configurable. Conflicts can change assignments; check the VM details.
- VNC starts at `5900` or `5901`. Windows Docker images can expose RDP at `3389`; native Windows guests do not automatically gain RDP. Clients include `mstsc`, FreeRDP, Remmina and Windows App. Some images use `Docker` / `admin`; change it immediately.
- VM port fields accept `1024–65535`; native VNC requires `5900` or higher. Docker forwards use `host:guest`, e.g. `2222:22,8080:80`. Do not assume these forwards apply to direct QEMU.
- A reverse proxy must forward WebSocket upgrades for `/screen-stream`. Use `--http` only on a protected connection behind TLS or SSH. The dashboard certificate does not secure a separate HTTP console.

</details>

<a id="cli"></a>
## CLI

Run `python3 zerovm.py` without options for the interactive menu. After installation, `zerovm` is the equivalent shortcut. Use one action per invocation and replace `VM_ID` with an ID from `--list`. Quote names containing spaces.

```bash
python3 zerovm.py --list
python3 zerovm.py --info VM_ID
python3 zerovm.py --start VM_ID --local
python3 zerovm.py --logs VM_ID
```

<details>
<summary><b>Command reference</b></summary>

| Options | Purpose |
| :--- | :--- |
| `-h`, `--help` | Show usage for either Python entry point. |
| `--engine qemu --setup` | Save `docker`, `qemu` or `both`, check/install dependencies and exit. `-y` / `--yes` skips setup questions, not authentication. |
| `--headless`, `--web --local --port 8090`, `--web-url` | Suppress browser launch, start the dashboard, or inspect its address/service. `--token` sets the setup token. |
| `--start VM --lan`, `--start VM --local` | Save the network choice. Restart a running VM to rebind ports. The two flags are mutually exclusive. |
| `--pause VM`, `--resume VM`, `--restart VM`, `--stop VM` | Power actions where supported. `--stop-all` targets the current account’s machines. |
| `--downloads`, `--check-links` | List transfers or test catalog URLs over the network. A reachable link does not verify the image. |
| `--floppy VM disk2.img`, `--floppy VM` | Change or eject a floppy in a compatible running VM. |
| `--clone VM NAME`, `--snapshot VM NAME`, `--snapshots VM` | Clone, take a snapshot or list snapshots. |
| `--snapshot-restore VM NAME`, `--snapshot-delete VM NAME` | Replace current VM state or delete a snapshot. Use the exact VM ID. |
| `--backup VM`, `--restore FILE`, `--auto-backup` | Create a TAR, restore by filename from `backups/`, or run due jobs once. |
| `--fetch-icons`, `--delete-icons` | Download missing logos or remove local icons. |
| `--delete VM` | **Deletes the VM.** Use its exact ID and verify your external backup first. |

For dashboard-only flags, run `python3 zerovm_gui.py --help`. For system-wide removal, read [Uninstall](#remove) first.

</details>

<a id="data"></a>
## Storage and backups

**Shut down first.** Pausing is not enough. Each operation copies the full VM directory, not live memory. Plan for disk usage. Disks stored inside `docker-osx` containers are excluded.

| Operation | Result |
| :--- | :--- |
| Snapshot | Local restore point. Reverting replaces the current VM directory. |
| Clone | Independent copy with its own ID and ports. Extra forwards are cleared. |
| Backup | Uncompressed `.tar`. Copy it off the host. Restore does not overwrite an existing VM directory. |
| Auto backup | Per account: `0` disables, `1–720` hours, retain `1–30` automatic copies per VM. Manual copies are not rotated. |

The web server checks scheduled backups every five minutes, even with the tab closed. Busy or running guests can be retried later. Without the web server, schedule `python3 zerovm.py --auto-backup` with cron or Task Scheduler. Back up `shared/`, account metadata and custom storage separately.

<details>
<summary><b>Data layout and file transfer</b></summary>

`ZEROVM_HOME` → `~/.zerovm_home` → `~/ZeroVM` (default). Changing the location is not a backup. Check `registry.json` for custom VM paths.

```text
ZeroVM/
├── vms/{qemu,docker}/<id>/    config.json, disks, media
├── shared/<id>/
├── snapshots/<id>/<name>/
├── backups/*.tar
├── activity/<user>.jsonl
├── icons/
├── tools/
├── registry.json
├── settings.json
├── web-cert.pem
└── web-key.pem
```

Use drag-and-drop or download links in the dashboard, or send and receive files/folders from the CLI. A file in `shared/` appears in the guest only if the backend attaches it and the guest mounts it. Standard Docker examples with sharing enabled:

| Guest | Location or command |
| :--- | :--- |
| Windows | `\\host.lan\Data` |
| Linux | `sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared` |
| macOS | `sudo mount_9p shared` |
| Android | `su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"` |

Direct host QEMU does not automatically mount this folder. Do not rely on sharing for BSD, iOS, ARM32 or `docker-osx`.

</details>

<details>
<summary><b>Accounts, recovery and environment variables</b></summary>

The initial setup token is not a user password. Use the account menu to switch profiles, edit your display name, username or password, or regenerate your recovery key. Administrators can manage users. Deleting a user transfers ownership to the administrator. Account filtering is not host isolation: use only with trusted users.

Usernames: 3–32 characters, `a-z`, digits, `.`, `_`, `-`. Use a unique password of at least 12 characters. Strength checks are advisory; empty passwords and passwords over 128 characters are rejected. Web sessions last 12 hours. Review sign-ins and actions in **Activity log**.

Use web recovery or enter `r` at CLI sign-in. Save the replacement recovery key; the old one stops working. `~/.zerovm_accounts.json` is outside the VM data folder. **Last resort:** `--reset-accounts` on the GUI deletes all accounts and ownership mappings, not just one password.

| Variable | Use |
| :--- | :--- |
| `ZEROVM_HOME`, `ZEROVM_ENGINE` | Data path and engine override. Termux always uses QEMU. |
| `ZEROVM_HEADLESS` | `1` for headless operation. |
| `ZEROVM_USER`, `ZEROVM_PASSWORD` | CLI automation after creating the account interactively. Inject securely, never commit values. |
| `ZEROVM_WEB_HOST`, `ZEROVM_WEB_PORT`, `ZEROVM_WEB_TOKEN` | Dashboard bind address, port and bootstrap token. |
| `ZEROVM_SSL_CERT`, `ZEROVM_SSL_KEY` | TLS certificate and private key paths. |

</details>

<details>
<summary><b>Advanced hardware, 3D and GPU passthrough</b></summary>

Start with automatic settings. Change one option at a time, then fully stop and start the VM. The available controls depend on the launcher and guest drivers. Disk settings can increase up to 2048 GB, not shrink. A larger setting does not guarantee automatic partition or filesystem growth.

| QEMU | Options |
| :--- | :--- |
| `disk_type` | `virtio`, `scsi`, `ide`, `sata`, `nvme`, `usb` |
| `vga` | `virtio`, `vmware`, `std`, `qxl`, `cirrus`, `none` |
| `net_type` | `virtio`, `e1000`, `e1000e`, `rtl8139`, `vmxnet3` |
| `boot_mode` | `uefi`, `legacy`, `windows`, `windows_legacy` |
| `machine_type` | `q35`, `pc`, `virt` |
| `cpu_type` | `host`, `qemu64`, `max`, `kvm64`, `cortex-a72`, `cortex-a57`, `neoverse-n1` |
| `usb_type` | `qemu-xhci`, `usb-ehci`, `piix3-usb-uhci` |
| `audio_type` | `intel-hda`, `ac97`, `es1370`, `none` |

Only add trusted extra QEMU arguments. They can change device and host file access.

- **VirGL / virtio-gpu:** Linux x86-64 host, compatible x86-64 Linux, Android or custom guest, accessible `/dev/dri/renderD*` and a suitable QEMU build.
- **VFIO:** Linux host, compatible x86-64 guest, IOMMU enabled, devices bound to `vfio-pci` and access to the VFIO group. Passing through the host’s only display adapter can leave it without video. Neither feature is offered on Termux.

</details>

<a id="help"></a>
## Troubleshooting

<details>
<summary><b>The screen is blank, outdated or reconnecting</b></summary>

1. Check the VM state and log. On first boot, wait for downloads. On Android, try **No Hardware Acceleration** or `nomodeset` if available.
2. Open the monitor from the updated dashboard instead of an old VM bookmark. Check that the browser can reach jsDelivr and WebSockets. A remote dashboard cannot open a local-only VM screen directly.
3. If QMP controls fail after an upgrade, save your work and shut down from the guest. Start again to recreate the proxy and control endpoint. Inspect `qemu.log` and `ws.log` in the VM directory.

</details>

<details>
<summary><b>Installation, performance or backup problems</b></summary>

- Check the selected engine and architecture. Docker users can run `docker info`; QEMU users should check `qemu-img --version` and the matching emulator. On Windows, complete any pending reboot.
- If boot fails after a hardware edit, revert to automatic devices. If an image URL expires, check alternative releases or supply trusted media. Updating the Docker image does not update the guest OS.
- Missing backups? Check the host user, ZeroVM account, data directory, free space and power state. A paused VM is still active. Inspect the activity log before retrying.

</details>

<a id="remove"></a>
## Exit and uninstall

**Sign out** ends all ZeroVM account sessions in this browser. **Exit** shuts down the management panel for everyone and shows a farewell screen. Neither deletes VMs. Stop guests separately before maintenance.

> [!WARNING]
> Full removal affects **all accounts**. Copy VM archives, shared files and recovery information outside the ZeroVM directory before proceeding. A lost connection is not proof of removal.

<details>
<summary><b>Compare removal options</b></summary>

- **Installer:** `sudo bash install.sh --uninstall` removes installed files, wrappers and service. Decline the data-removal prompt to keep VMs. `--purge` also targets data and Docker resources. Reuse any custom `--dir` and `--home`. Termux does not use `sudo`.
- **Administrator:** full removal in the dashboard or `python3 zerovm.py --uninstall` targets VMs, snapshots, backups, shared files, settings, accounts, recovery keys and associated containers/images. Docker cleanup may be skipped if its daemon is unavailable. Check the result and terminal for leftovers.
- **Dependencies:** removing Docker, WSL2 or QEMU can disrupt unrelated workloads. Interactive removal asks separately. `--yes` can skip confirmation; `--remove-deps` requests dependency removal in that mode.

</details>

## Project files

| File | Responsibility |
| :--- | :--- |
| [zerovm_core.py](zerovm_core.py) | Catalog, launchers, storage, accounts, QMP, VNC proxy and shared visuals. |
| [zerovm_gui.py](zerovm_gui.py) | HTTP(S) server, embedded HTML/CSS/JS, dashboard and background jobs. |
| [zerovm.py](zerovm.py) | Terminal menus, setup and CLI commands. |
| [install.sh](install.sh) | Linux and Termux installation, optional systemd service. |

<details>
<summary><b>Developer notes and internal routes</b></summary>

```bash
python3 -m py_compile zerovm_core.py zerovm_gui.py zerovm.py
python3 zerovm.py --help
python3 zerovm_gui.py --help
bash -n install.sh
```

Python compilation does not validate embedded JavaScript. Check both interfaces, viewer and reconnect paths in a browser. Test with disposable data; `ZEROVM_HOME` does not relocate the host account file.

The dashboard uses a session cookie and an `X-Token` header for authenticated changes. These are internal routes, not a versioned public API:

| Method | Path |
| :--- | :--- |
| GET | `/api/state`, `/api/stats`, `/api/activity`, `/icon`, `/download` |
| POST | `/api/action`, `/upload`, `/account`, `/switch`, `/users`, `/logout` |
| GET / WebSocket | `/viewer`, `/api/screen-state`, `/screen-stream` |
| POST | `/api/screen-power` (dashboard), `/api/qmp` (standalone viewer) |

Keep `tr()` / `EN` and `EN_JS` translations in sync. Catalog counts come from `OS_CATALOG`, not the expanded `menu_tree()` or `OS_VARIANTS`.

</details>

---

**[GPL-3.0](LICENSE)** · ZeroVM does not include or license guest operating systems. Verify third-party downloads, including community builds, mirrors and archived media. Only use software, ROMs and firmware you have rights to use. Follow Apple’s hardware restrictions and applicable Windows licensing. Third-party projects and logos belong to their respective owners.

[↑ ZeroVM](#zerovm) · [Türkçe ↓](#turkce)

---

<a id="turkce"></a>

<div align="center">

## Türkçe

**Sanal makinelerini tarayıcıdan veya terminalden yönet.**

[English](#zerovm) · **Türkçe**

[Hızlı başlangıç](#tr-start) · [Sistem kataloğu](#tr-catalog) · [Ev sunucusu](#tr-server) · [CLI](#tr-cli) · [Yedekler](#tr-data) · [Sorun giderme](#tr-help)

![ZeroVM masaüstü ve mobil panellerinde canlı monitör](docs/dashboard.webp)

<sub>Windows · Linux · macOS · Android / Termux &nbsp; | &nbsp; QEMU · Docker &nbsp; | &nbsp; GPL-3.0</sub>

</div>

Kurulumu başlat, açılışı paneldeki monitörden izle ve konsolu yeni sekmede aç. Daha sonra günlükleri okumak veya yedek almak için terminale geçebilirsin. İki arayüz de aynı işletim sistemi kullanıcısı ve veri diziniyle çalıştırıldığında aynı hesapları, ayarları ve sanal diskleri kullanır.

<a id="tr-start"></a>
## Hızlı başlangıç

[Kaynak arşivini](https://github.com/burakceyy/zero-vm/archive/refs/heads/main.zip) indirip aç veya depoyu klonla. Üç Python dosyasını aynı klasörde tut. Proje dizininde aşağıdaki komutlardan **birini** çalıştır.

| Ana sistem | Web paneli | Terminal menüsü |
| :--- | :--- | :--- |
| Windows · PowerShell | `python zerovm_gui.py` | `python zerovm.py` |
| Linux · macOS · Termux | `python3 zerovm_gui.py` | `python3 zerovm.py` |

Güncel ve desteklenen bir Python 3 sürümü kullan. ZeroVM için `pip install` veya arayüz derlemesi gerekmez. Seçilen motor, yardımcı araçlar ve kurulum medyası ayrıca indirilir. Tarayıcıdaki görüntüleyici [noVNC](https://github.com/novnc/noVNC) 1.6.0 modülünü jsDelivr üzerinden yükler.

1. **Oturum aç.** Terminalde yazan adresi aç. İlk web hesabı için kurulum anahtarını kullan veya hesabı terminalde oluştur. İlk kullanıcı yöneticidir. Kurtarma anahtarını sakla.
2. **Motor seç.** Algılanan donanımı, hızlandırmayı, bağımlılıkları ve depolama konumunu kontrol et. Kurulum yönetici izni veya yeniden başlatma isteyebilir.
3. **Makine oluştur.** **Yeni sistem** veya **Sistem → Yeni Kur** üzerinden aileyi, mimariyi, sürümü ve varsa alt sürümü seç. RAM, işlemci, disk ve ağı kontrol et. İlk denemede yerel erişimi seç.
4. **Kurulumu tamamla.** Günlüğü ve misafir sistemin kurulum ekranını takip et. ISO’nun inmesi, işletim sisteminin kurulduğu anlamına gelmez. Diskten açıldığını doğruladıktan sonra makineyi kapatıp [yedek al](#tr-data).

### Hangi motor?

| Mod | Yeni makine oluştururken ne olur? |
| :--- | :--- |
| `qemu` | Uygun sistemleri doğrudan ana makinede çalıştırır. Entegre görüntüleyici, ISO ve retro donanım için uygundur. `qemu-img` ve hedef mimarinin emülatörü gerekir. |
| `docker` | Seçim yapılmadığında varsayılandır. `dockurr/windows`, `dockurr/macos` ve `qemux/qemu` gibi imajları kullanır. Bazı kayıtlar yine yerel emülatör gerektirir. |
| `both` | İki motorun araçlarını da kurar. Uygun makinelerde motoru ayrı ayrı seçebilirsin. Doğrudan QEMU yolu olmayan kayıtlar için Docker kullanılır. |

Varsayılan motoru değiştirmek **mevcut diskleri dönüştürmez**. Kurulu makineleri kontrol etmeden eski motoru kaldırma. Kullanılmayan bağımlılıkları temizleme ayrı bir işlemdir.

<details>
<summary><b>Ana sistem gereksinimleri ve donanım hızlandırması</b></summary>

| Ana sistem | Kurulum ve sınırlar |
| :--- | :--- |
| Windows 10/11 | Yerel QEMU, WHPX kullanabilir. Docker Desktop, WSL2 kullanır. Kurulum `.wslconfig` dosyasını değiştirip WSL’yi yeniden başlatabilir. Önce diğer dağıtımlardaki işini kaydet. Uygun sistemlerde Android için ayrı bir WSL2/KVM yolu vardır. |
| Linux | Debian/Ubuntu, Arch, Fedora, openSUSE ve Alpine için paket kurulumu bulunur. Gentoo ve NixOS elle yapılandırma gerektirebilir. `/dev/kvm` erişimini kontrol et ve grup değişikliklerinden sonra yeniden oturum aç. |
| macOS | `install.sh` yerine Python kullan. QEMU, Homebrew üzerinden kurulabilir. Uyumlu yerel sistemler HVF kullanır. Docker parametrelerini kullanan kurulu macOS diski yolu Intel Mac’lere özeldir. Apple Silicon, x86 sistemleri emüle eder. |
| Android / Termux | Yalnızca QEMU. `bash install.sh --no-service` komutunu `sudo` olmadan çalıştır. Yazdırılan adresi tarayıcıda aç. Çekirdek ve izinler KVM’ye uygun değilse yazılım emülasyonu kullanılır. |

Uygun donanımda VT-x/AMD-V’yi etkinleştir. Farklı mimariler arasında genellikle TCG kullanılır ve hız belirgin biçimde düşebilir. Ana sistem, indirmeler ve tam kopyalar için yeterli bellek ve disk alanı bırak. Sisteme özel sınırlar varsayılanlardan önceliklidir.

</details>

## Panel ve konsol

| Yönetim panelinde | QEMU görüntüleyicisinde |
| :--- | :--- |
| Makine ara, çalışanları ve ayrılan kaynakları gör, etiketleri ve notları düzenle. | Paneli daralt, görüntüyü ölçekle, otomatik boyutlandırmayı veya izleme modunu aç. |
| Seçili makineyi salt okunur monitörde izle. Etkileşimli sekme için monitöre veya **Ekranı aç** düğmesine tıkla. | Bağlantı durumunu ve çözünürlüğü gör, kaliteyi değiştir, yeniden bağlan veya ekran görüntüsü al. |
| Başlat, duraklat, sürdür, kapat veya yeniden başlat. Canlı günlüğü, kaynak grafiklerini ve indirme ilerlemesini izle. | Fareyi kilitle, metin gönder, Ctrl+Alt+Del, Win, Alt+Tab, Alt+F4 veya Print Screen kullan. |

**Tam ekran:** altta görünen küçük tutamaca tıklayarak araç çubuğunu aç, tekrar tıklayarak gizle. Önce misafir sistem içinden veya ACPI ile kapatmayı dene. Sıfırlama ve zorla kapatma kaydedilmemiş verileri kaybettirebilir.

Canlı monitör için uyumlu VNC bağlantısı olan çalışan veya duraklatılmış bir makine gerekir (yerel QEMU, yerel macOS veya WSL QEMU). Fare takibi aynı protokol, adres ve porttaki panel ve görüntüleyici sekmeleri arasında çalışır. Docker konsolları, yerel iOS pencereleri ve ARM32 terminalleri farklıdır. Güç denetimleri arka uç desteği gerektirir.

<details>
<summary><b>Galeri · görüntüleyici, tam ekran, sahneler ve kapanış</b></summary>

| [QEMU](docs/viewer.webp) | [Tam ekran](docs/fullscreen.webp) |
| :---: | :---: |
| ![QEMU](docs/viewer.webp) | ![Araç çubuğu](docs/fullscreen.webp) |

<p align="center"><img src="docs/scenes.webp" alt="ZeroVM · OS scenes" width="640"></p>

![Panel kapanış ekranı](docs/shutdown.webp)

Görseller örnek veriler ve simüle edilmiş VNC akışıyla hazırlanmıştır. Sistemlerin çalıştığını gösteren uyumluluk testleri değildir.

</details>

<details>
<summary><b>Görünüm, kısayollar ve logolar</b></summary>

- **Görünüm:** Otomatik, Siyah, Synthwave, Orman, Gün batımı ve Açık. Kenar çubuğunu, düğmeleri ve günlüğü taşı; sütun sayısını veya kart sırasını değiştir. Tarayıcı tercihleri `zvui` çerezinde tutulur. Türkçe/İngilizce tercihi terminalle ortaktır.
- **Sahneler:** Windows için cam, Apple sistemleri için dalgalar, Linux için yörüngeler, Android için devreler, BSD/retro için fosfor ve özel sistemler için kutup ışıkları. Hareket makinenin durumuna göre değişir. Gösterişli, Dengeli veya Kapalı modunu seçebilir ya da manzaraya dönebilirsin.
- **Kısayollar:** <kbd>/</kbd> arama · <kbd>N</kbd> yeni sistem · <kbd>K</kbd> kaynaklar (yönetici) · <kbd>Esc</kbd> mobil menüyü kapat.
- **Logolar:** eksikleri indir veya `icons/` klasörüne `ubuntu.svg`, `debian.png` gibi dosyalar ekle. SVG, PNG, WebP ve JPEG desteklenir. Eksik ya da bozuk görseller yerine sürüme özel Windows simgeleri veya harf rozetleri gösterilir. Temizlemeden önce özel logolarını yedekle.

</details>

<a id="tr-catalog"></a>
## Sistem kataloğu

Motor filtresinden önce **222 katalog kaydı** bulunur. Bir kayıt, bir mimariyi veya edisyonu temsil edebilir ve birden fazla alt sürüm sunabilir. Bu sayı benzersiz veya test edilmiş makine sayısı değildir. Güncel seçenekler için sürüm menüsünü kullan.

| Aile | Kayıt | Örnekler |
| :--- | ---: | :--- |
| Windows | 74 | 1.01–3.11, 9x, NT, XP, Vista, 7–11, LTSC, Server, ARM64 |
| Linux | 68 | Ubuntu, Debian, Mint, Fedora, Arch, Alpine, ZimaOS, SystemRescue, Clonezilla |
| Apple | 40 | System 1, Mac OS Classic, PowerPC, Mac OS X, macOS Tahoe |
| Android | 15 | Android-x86 1.6–9.0, Bliss OS 14–16 |
| BSD | 13 | FreeBSD, OpenBSD, NetBSD, DragonFly BSD, GhostBSD, MidnightBSD, OPNsense |
| Diğer | 8 | Haiku, ReactOS, FreeDOS, MINIX, 9front, TempleOS |
| iOS / iPadOS | 4 | `vphone`, `qemu-ios` · deneysel |

**Özel medya:** makineye ad ver, mimariyi seç ve doğrudan indirilebilir HTTP(S) adresini gir. Önyüklenebilir ISO tercih et. CLI, `.img` ve `.qcow2` adreslerini de kabul eder; disk imajının kullanımı motora bağlıdır. İndirme sayfasının bağlantısı imaj değildir.

<details>
<summary><b>İndirmeler, retro makineler ve sisteme özel notlar</b></summary>

| Konu | Bilmen gerekenler |
| :--- | :--- |
| İndirmeler | Uygun kaynaklarda alternatif sunucular, yeniden deneme ve paralel indirme kullanılır. **İndirme Paneli** üzerinden yarım kalanları sürdür veya kısmi dosyaları sil. Devam desteği kaynağa bağlıdır. Kurulum medyasını ancak sistem tek başına açılınca temizle. |
| Windows | Bazı sürümler elle kurulur. Windows Server 2012 ve 2012 R2 aynı temel kimliği kullanır. Alt sürümler de aynı kimliği paylaşabilir. Kurulumdan önce hedefi kontrol et. Güncelleme almayan sistemleri ağdan yalıt. |
| Windows 1.x–3.x | `.img` veya `.ima` disketlerini makinenin dizinine koy. Çalışırken **Disket Değiştir** seçeneğini kullan. QMP gerekir. |
| Klasik Mac | PowerPC ve 68k için ilgili QEMU programları gerekir. Quadra 800 emülasyonu için yasal olarak edindiğin `q800.rom` dosyasını makinenin dizinine koy. |
| macOS | Bazı kayıtlar kurtarma medyası ve OpenCore kullanır, bazıları kendi medyanı gerektirir. 10.13–10.15 için `docker-osx` yolunda disk konteynerin içindedir. Geçici konteyner gibi silme. |
| ARM32 | Deneysel terminal yolu. `qemu-system-arm` ve `qemu-img` gerektirir. Tarayıcı konsolu ve duraklatma yoktur. Varsayılan RAM üst sınırı 2 GB’tır. |
| iOS / iPadOS | noVNC yerine yerel pencere açılır. `vphone` kurulumunu tamamla veya cihazı içe aktar, `Disk.img` dosyasını kontrol edip tekrar başlat. Windows’ta Güvenli Mod seçeneği vardır. Araç, aygıt yazılımı ve GPU desteği değişebilir. |

</details>

<a id="tr-server"></a>
## Ev sunucusu ve uzaktan erişim

Özel bir sunucu için paneli yerel adreste tutup SSH tüneli kullan. İlk komutu sunucuda, ikincisini kendi bilgisayarında çalıştır. `user@server` yerine kendi kullanıcı ve sunucu bilgilerini yaz.

```bash
python3 zerovm_gui.py --headless --no-browser --host 127.0.0.1 --port 8090
```

```bash
ssh -N -L 8090:127.0.0.1:8090 user@server
```

Sunucunun yazdırdığı protokole göre `https://127.0.0.1:8090` adresini aç. Port belirtmezsen panel boş bir port seçer; bu her zaman 8090 değildir. OpenSSL kendinden imzalı sertifika oluşturur. Başarısız olursa yalnızca yerel erişimde otomatik olarak HTTP’ye geçilir. Kendi sertifikan için `--ssl-cert` ve `--ssl-key` seçeneklerini birlikte ver.

> [!IMPORTANT]
> Panel erişimi ve makine erişimi ayrıdır. LAN’a açılan konsola, RDP portuna veya bağımsız QEMU görüntüleyicisine **panel oturumu olmadan** erişilebilir. Bunları doğrudan internete açma. Güvenlik duvarını sınırla, VPN veya SSH kullan ve LAN erişiminden önce misafir sistemin varsayılan parolasını değiştir.

<details>
<summary><b>Linux kurulum betiği ve systemd servisi</b></summary>

Önce [install.sh](install.sh) betiğini incele. Kaynak klasöründe **tek bir** kurulum yöntemi seç:

| Amaç | Komut |
| :--- | :--- |
| CLI ve paneli elle başlatma | `sudo bash install.sh --engine qemu --no-service` |
| Kalıcı LAN paneli | `sudo bash install.sh --engine both --with-service --port 8090` |
| Servis durumunu görme | `systemctl status zerovm-web.service` |
| Son günlükler | `sudo journalctl -u zerovm-web.service -n 50` |

Betik `zerovm` ve `zerovm-web` komutlarını kurar. `--dir` program dizinini (Linux: `/opt/zerovm`), `--home` veri dizinini belirler. Yalnızca ZeroVM’e ayrılmış bir klasör kullan. Termux’ta program `$PREFIX` altına kurulur.

`--auto`, `-y` ve `--yes` kurulum sorularını atlar ve servisi etkinleştirebilir. Servis `0.0.0.0` adresini dinler, güvenlik duvarında port açabilir ve `/etc/zerovm/zerovm-web.env` dosyasını okur. Bu dosyayı ve başlangıç günlüklerini koru. systemd çalışmıyorsa `zerovm-web` komutunu elle başlat. Aynı portta ikinci bir sunucu açma.

</details>

<details>
<summary><b>Portlar, RDP, VNC ve ters vekil sunucular</b></summary>

- Makine için başlangıç web portları: macOS `8006`, Windows `8007`, Linux `8008`, BSD `8009`, Android `8010`, diğer/özel `8011`. Taban port değiştirilebilir. Çakışma durumunda gerçek portu makine bilgilerinden kontrol et.
- VNC `5900` veya `5901` ile başlar. Windows Docker imajları `3389` üzerinden RDP sunabilir. Yerel QEMU’daki Windows için RDP otomatik sağlanmaz. `mstsc`, FreeRDP, Remmina veya Windows App kullanılabilir. Bazı imajlardaki `Docker` / `admin` bilgilerini hemen değiştir.
- Makine port alanları `1024–65535` aralığındadır. Yerel VNC için en az `5900` gerekir. Docker yönlendirmeleri `ana:misafir` biçimindedir: `2222:22,8080:80`. Bunlar doğrudan QEMU’da aynı şekilde uygulanmayabilir.
- Ters vekil sunucu `/screen-stream` için WebSocket geçişini desteklemelidir. `--http` yalnızca TLS veya SSH arkasındaki korumalı bağlantıda kullanılmalıdır. Panel sertifikası bağımsız HTTP konsolunu korumaz.

</details>

<a id="tr-cli"></a>
## CLI

Etkileşimli menü için `python3 zerovm.py` komutunu parametresiz çalıştır. Betikle kurduysan `zerovm` kısayolunu kullanabilirsin. Her çağrıda bir işlem seç. `VM_ID` yerine `--list` çıktısındaki kimliği yaz. Boşluk içeren adları tırnak içine al.

```bash
python3 zerovm.py --list
python3 zerovm.py --info VM_ID
python3 zerovm.py --start VM_ID --local
python3 zerovm.py --logs VM_ID
```

<details>
<summary><b>Komut rehberi</b></summary>

| Seçenekler | İşlev |
| :--- | :--- |
| `-h`, `--help` | İki Python arayüzü için kullanım bilgisi. |
| `--engine qemu --setup` | `docker`, `qemu` veya `both` seçimini kaydet, bağımlılıkları kontrol edip kur ve çık. `-y` / `--yes` kurulum sorularını atlar, oturum açmayı atlamaz. |
| `--headless`, `--web --local --port 8090`, `--web-url` | Tarayıcı açmayı engelle, paneli başlat veya adresi ve servisi kontrol et. `--token` kurulum anahtarını belirler. |
| `--start VM --lan`, `--start VM --local` | Ağ tercihini kaydet. Çalışan makinede portların değişmesi için yeniden başlat. İki seçenek aynı anda kullanılmaz. |
| `--pause VM`, `--resume VM`, `--restart VM`, `--stop VM` | Desteklenen güç işlemleri. `--stop-all` mevcut hesabın makinelerini hedefler. |
| `--downloads`, `--check-links` | İndirmeleri listele veya katalog adreslerini ağ üzerinden denetle. Adresin açılması imajı doğrulamaz. |
| `--floppy VM disk2.img`, `--floppy VM` | Uyumlu çalışan makinede disket değiştir veya çıkar. |
| `--clone VM NAME`, `--snapshot VM NAME`, `--snapshots VM` | Klonla, anlık görüntü al veya görüntüleri listele. |
| `--snapshot-restore VM NAME`, `--snapshot-delete VM NAME` | Mevcut durumu eski kopyayla değiştir veya görüntüyü sil. Tam makine kimliğini kullan. |
| `--backup VM`, `--restore FILE`, `--auto-backup` | TAR oluştur, `backups/` içinden dosya adıyla geri yükle veya zamanı gelen işleri bir kez çalıştır. |
| `--fetch-icons`, `--delete-icons` | Eksik logoları indir veya yerel simgeleri sil. |
| `--delete VM` | **Makineyi siler.** Önce harici yedeğini doğrula ve tam kimliği kullan. |

Panele özgü parametreler için `python3 zerovm_gui.py --help` çalıştır. Tüm sistemi silmeden önce [Kaldırma](#tr-remove) bölümünü oku.

</details>

<a id="tr-data"></a>
## Depolama ve yedekleme

**Önce makineyi kapat.** Duraklatmak yeterli değildir. İşlemler canlı belleği değil, makinenin tüm dizinini kopyalar. Disk alanını buna göre ayır. `docker-osx` konteynerinin içindeki diskler bu işlemlere dahil değildir.

| İşlem | Sonuç |
| :--- | :--- |
| Anlık görüntü | Yerel geri dönüş noktası. Geri dönmek mevcut makine dizinini değiştirir. |
| Klon | Ayrı kimlik ve portlarla bağımsız kopya. Ek port yönlendirmeleri sıfırlanır. |
| Yedek | Sıkıştırılmamış `.tar` arşivi. Ana sistem dışında da sakla. Geri yükleme mevcut makine dizininin üzerine yazmaz. |
| Otomatik yedek | Hesap başına `0` kapalı, `1–720` saat aralık, makine başına `1–30` otomatik kopya. Elle alınan yedekler bu sınırdan etkilenmez. |

Web sunucusu açıkken tarayıcı sekmesi kapalı olsa bile beş dakikada bir yedekleri kontrol eder. Meşgul hesaplar ve çalışan makineler sonraki kontrolde tekrar değerlendirilebilir. Sunucu kapalıyken cron veya Görev Zamanlayıcı ile `python3 zerovm.py --auto-backup` çalıştır. `shared/` dizinini, hesap bilgilerini ve özel depolama alanlarını ayrıca yedekle.

<details>
<summary><b>Veri dizini ve dosya aktarımı</b></summary>

Öncelik sırası: `ZEROVM_HOME` → `~/.zerovm_home` → `~/ZeroVM` (varsayılan). Konumu değiştirmek yedek almak değildir. Özel makine dizinleri için `registry.json` dosyasına bak.

```text
ZeroVM/
├── vms/{qemu,docker}/<id>/    config.json, disks, media
├── shared/<id>/
├── snapshots/<id>/<name>/
├── backups/*.tar
├── activity/<user>.jsonl
├── icons/
├── tools/
├── registry.json
├── settings.json
├── web-cert.pem
└── web-key.pem
```

Panelde sürükle-bırak veya indirme bağlantılarını, terminalde dosya ve klasör gönderme/alma seçeneklerini kullan. `shared/` içindeki dosya ancak motor paylaşımı bağlıyorsa ve misafir sistem onu açabiliyorsa görünür. Paylaşım açıkken standart Docker örnekleri:

| Misafir sistem | Konum veya komut |
| :--- | :--- |
| Windows | `\\host.lan\Data` |
| Linux | `sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared` |
| macOS | `sudo mount_9p shared` |
| Android | `su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"` |

Doğrudan yerel QEMU bu dizini otomatik bağlamaz. BSD, iOS, ARM32 veya `docker-osx` için bu paylaşıma güvenme.

</details>

<details>
<summary><b>Hesaplar, kurtarma ve ortam değişkenleri</b></summary>

İlk kurulum anahtarı kullanıcı parolası değildir. Hesap menüsünden hesap değiştir, görünen adı, kullanıcı adını veya parolanı düzenle ya da kurtarma anahtarını yenile. Kullanıcıları yönetici yönetir. Silinen hesabın sahipliği yöneticiye aktarılır. Hesap filtreleri ana sistemi yalıtmaz; yalnızca güvendiğin kullanıcılarla paylaş.

Kullanıcı adı 3–32 karakterdir: `a-z`, rakamlar, `.`, `_`, `-`. En az 12 karakterli benzersiz parola kullan. Güç denetimleri öneri niteliğindedir; boş veya 128 karakteri aşan parolalar reddedilir. Web oturumu 12 saat sürer. Girişleri ve işlemleri **İşlem Kaydı** üzerinden incele.

Web kurtarma sayfasını kullan veya terminal girişinde `r` yaz. Yeni kurtarma anahtarını kaydet; eskisi geçersiz olur. `~/.zerovm_accounts.json` makine veri klasörünün dışındadır. **Son çare:** GUI’de `--reset-accounts` tek bir parolayı değil tüm hesapları ve sahiplik eşlemelerini siler.

| Değişken | Kullanım |
| :--- | :--- |
| `ZEROVM_HOME`, `ZEROVM_ENGINE` | Veri yolu ve motor tercihi. Termux her zaman QEMU kullanır. |
| `ZEROVM_HEADLESS` | Ekransız kullanım için `1`. |
| `ZEROVM_USER`, `ZEROVM_PASSWORD` | İlk hesabı etkileşimli oluşturduktan sonra CLI otomasyonu. Gizli değerleri güvenli biçimde sağla, depoya ekleme. |
| `ZEROVM_WEB_HOST`, `ZEROVM_WEB_PORT`, `ZEROVM_WEB_TOKEN` | Panelin dinleme adresi, portu ve ilk kurulum anahtarı. |
| `ZEROVM_SSL_CERT`, `ZEROVM_SSL_KEY` | TLS sertifikası ve özel anahtar yolları. |

</details>

<details>
<summary><b>Gelişmiş donanım, 3B ve GPU aktarımı</b></summary>

Önce otomatik ayarları kullan. Her seferinde tek seçeneği değiştir, sonra makineyi tamamen kapatıp aç. Kullanılabilen seçenekler motora ve misafir sürücülerine bağlıdır. Disk ayarı 2048 GB’a kadar büyütülebilir, küçültülemez. Ayarın artması bölümün veya dosya sisteminin otomatik büyüyeceği anlamına gelmez.

| QEMU | Seçenekler |
| :--- | :--- |
| `disk_type` | `virtio`, `scsi`, `ide`, `sata`, `nvme`, `usb` |
| `vga` | `virtio`, `vmware`, `std`, `qxl`, `cirrus`, `none` |
| `net_type` | `virtio`, `e1000`, `e1000e`, `rtl8139`, `vmxnet3` |
| `boot_mode` | `uefi`, `legacy`, `windows`, `windows_legacy` |
| `machine_type` | `q35`, `pc`, `virt` |
| `cpu_type` | `host`, `qemu64`, `max`, `kvm64`, `cortex-a72`, `cortex-a57`, `neoverse-n1` |
| `usb_type` | `qemu-xhci`, `usb-ehci`, `piix3-usb-uhci` |
| `audio_type` | `intel-hda`, `ac97`, `es1370`, `none` |

Ek QEMU parametrelerini yalnızca ne yaptıklarını biliyorsan kullan. Aygıtlara ve ana sistemdeki dosyalara erişimi değiştirebilirler.

- **VirGL / virtio-gpu:** x86-64 Linux ana sistem, uyumlu x86-64 Linux, Android veya özel misafir, erişilebilir `/dev/dri/renderD*` ve uygun QEMU derlemesi gerekir.
- **VFIO:** Linux ana sistem, uyumlu x86-64 misafir, etkin IOMMU, `vfio-pci` sürücüsüne bağlı aygıtlar ve VFIO grubuna erişim gerekir. Ana sistemin tek ekran kartını aktarmak görüntüyü kesebilir. Termux’ta iki özellik de sunulmaz.

</details>

<a id="tr-help"></a>
## Sorun giderme

<details>
<summary><b>Ekran boş, eski panel açılıyor veya bağlantı yenileniyor</b></summary>

1. Durumu ve günlüğü kontrol et. İlk açılışta indirmeleri bekle. Android’de varsa **No Hardware Acceleration** veya `nomodeset` dene.
2. Eski yer imi yerine güncel paneldeki monitörü aç. Tarayıcının jsDelivr ve WebSocket bağlantılarını kontrol et. Uzak panel, yalnızca yerel erişime açık bir ekranı doğrudan açamaz.
3. Güncelleme sonrası QMP çalışmıyorsa işini kaydedip misafir sistem içinden kapat. Görüntüleyici ve kontrol bağlantısının yenilenmesi için tekrar başlat. Makine dizinindeki `qemu.log` ve `ws.log` dosyalarını incele.

</details>

<details>
<summary><b>Kurulum, performans veya yedek sorunları</b></summary>

- Motoru ve mimariyi doğrula. Docker için `docker info`, QEMU için `qemu-img --version` ve ilgili emülatörü kontrol et. Windows’ta bekleyen yeniden başlatmayı tamamla.
- Donanım değişikliğinden sonra sistem açılmazsa otomatik aygıtlara dön. İndirme adresinin süresi dolduysa farklı sürüm veya güvenilir medya kullan. Docker imajını güncellemek misafir işletim sistemini güncellemez.
- Yedek görünmüyorsa ana sistem kullanıcısını, ZeroVM hesabını, veri yolunu, boş alanı ve güç durumunu kontrol et. Duraklatılmış makine hâlâ aktiftir. Yeniden denemeden önce işlem kaydına bak.

</details>

<a id="tr-remove"></a>
## Çıkış ve kaldırma

**Hesaptan çıkış** bu tarayıcıdaki tüm ZeroVM oturumlarını sonlandırır. **Çıkış** yönetim panelini tüm kullanıcılar için kapatır ve kapanış ekranını gösterir. İkisi de makineleri silmez. Bakımdan önce makineleri ayrıca kapat.

> [!WARNING]
> Tam kaldırma **tüm hesapları** etkiler. Önce makine arşivlerini, paylaşılan dosyaları ve kurtarma bilgilerini ZeroVM dizini dışında sakla. Bağlantının kesilmesi kaldırmanın tamamlandığını göstermez.

<details>
<summary><b>Kaldırma seçeneklerini karşılaştır</b></summary>

- **Kurulum betiği:** `sudo bash install.sh --uninstall` kurulu programı, komutları ve servisi kaldırır. Makineleri korumak için veri silme sorusuna hayır de. `--purge` verileri ve Docker kaynaklarını da hedefler. Özel `--dir` ve `--home` kullandıysan aynı yolları ver. Termux’ta `sudo` kullanma.
- **Yönetici:** panelde tam kaldırma veya `python3 zerovm.py --uninstall` makineleri, anlık görüntüleri, yedekleri, paylaşımları, ayarları, hesapları, kurtarma anahtarlarını ve ilgili konteyner/imajları hedefler. Docker çalışmıyorsa Docker temizliği atlanabilir. Sonuç ekranını ve terminaldeki kalan dosyaları kontrol et.
- **Bağımlılıklar:** Docker, WSL2 veya QEMU’yu kaldırmak başka uygulamaları etkileyebilir. Etkileşimli kaldırma bunu ayrıca sorar. `--yes` onayı atlayabilir; bu modda `--remove-deps` bağımlılıkların da kaldırılmasını ister.

</details>

## Proje dosyaları

| Dosya | Görev |
| :--- | :--- |
| [zerovm_core.py](zerovm_core.py) | Katalog, başlatıcılar, depolama, hesaplar, QMP, VNC köprüsü ve ortak görseller. |
| [zerovm_gui.py](zerovm_gui.py) | HTTP(S) sunucusu, gömülü HTML/CSS/JS, panel ve arka plan işleri. |
| [zerovm.py](zerovm.py) | Terminal menüleri, kurulum ve komutlar. |
| [install.sh](install.sh) | Linux ve Termux kurulumu, isteğe bağlı systemd servisi. |

<details>
<summary><b>Geliştirici notları ve dahili uçlar</b></summary>

```bash
python3 -m py_compile zerovm_core.py zerovm_gui.py zerovm.py
python3 zerovm.py --help
python3 zerovm_gui.py --help
bash -n install.sh
```

Python derlemesi gömülü JavaScript’i doğrulamaz. Paneli, görüntüleyiciyi ve yeniden bağlanmayı tarayıcıda ayrıca dene. Geçici test verileri kullan; `ZEROVM_HOME` hesap dosyasını taşımaz.

Panel oturum çerezi kullanır; kimlik doğrulamalı değişikliklerde `X-Token` başlığı gerekir. Bunlar sürümlendirilmiş genel API değil, dahili uçlardır:

| Yöntem | Adres |
| :--- | :--- |
| GET | `/api/state`, `/api/stats`, `/api/activity`, `/icon`, `/download` |
| POST | `/api/action`, `/upload`, `/account`, `/switch`, `/users`, `/logout` |
| GET / WebSocket | `/viewer`, `/api/screen-state`, `/screen-stream` |
| POST | `/api/screen-power` (panel), `/api/qmp` (bağımsız görüntüleyici) |

`tr()` / `EN` ve `EN_JS` çevirilerini birlikte güncelle. Katalog sayıları genişletilmiş `menu_tree()` veya `OS_VARIANTS` yerine `OS_CATALOG` üzerinden hesaplanır.

</details>

---

**[GPL-3.0](LICENSE)** · ZeroVM misafir işletim sistemlerini içermez ve lisanslamaz. Topluluk sürümleri, aynalar ve arşiv medyası dahil üçüncü taraf indirmelerini doğrula. Yalnızca kullanım hakkına sahip olduğun yazılım, ROM ve aygıt yazılımlarını kullan. Apple’ın donanım kısıtlarına ve geçerli Windows lisans koşullarına uy. Üçüncü taraf projeler ve logolar ilgili sahiplerine aittir.

[↑ Türkçe](#turkce) · [English](#zerovm)
