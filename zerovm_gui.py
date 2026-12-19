"""ZeroVM web arayüzü (tek başına çalışır, tarayıcıda açılır)."""
import contextlib
import ctypes
import getpass
import http.client
import hashlib
import http.server
import json
import os
import platform
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

OS_CATALOG = {
    # macOS Sürümleri
    "m1": {"family": "macos", "name": "macOS Sequoia (15)", "version": "15", "image": "dockurr/macos:latest", "default_disk": 64},
    "m2": {"family": "macos", "name": "macOS Sonoma (14)", "version": "14", "image": "dockurr/macos:latest", "default_disk": 64},
    "m3": {"family": "macos", "name": "macOS Ventura (13)", "version": "13", "image": "dockurr/macos:latest", "default_disk": 64},
    "m4": {"family": "macos", "name": "macOS Monterey (12)", "version": "12", "image": "dockurr/macos:latest", "default_disk": 64},
    "m5": {"family": "macos", "name": "macOS Big Sur (11)", "version": "11", "image": "dockurr/macos:latest", "default_disk": 64},
    # Windows Sürümleri
    "w1": {"family": "windows", "name": "Windows 11 Pro", "version": "11", "image": "dockurr/windows:latest", "default_disk": 64},
    "w2": {"family": "windows", "name": "Windows 10 Pro", "version": "10", "image": "dockurr/windows:latest", "default_disk": 64},
    "w3": {"family": "windows", "name": "Windows 10 LTSC", "version": "10l", "image": "dockurr/windows:latest", "default_disk": 40},
    "w4": {"family": "windows", "name": "Windows 8.1 Pro", "version": "8", "image": "dockurr/windows:latest", "default_disk": 40},
    "w5": {"family": "windows", "name": "Windows 7 Ultimate", "version": "7u", "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy"},
    # Linux Dağıtımları (qemux/qemu tam listesi)
    "l1": {"family": "linux", "name": "Ubuntu Desktop", "version": "ubuntu", "image": "qemux/qemu:latest", "default_disk": 32},
    "l2": {"family": "linux", "name": "Ubuntu Server", "version": "ubuntus", "image": "qemux/qemu:latest", "default_disk": 24},
    "l3": {"family": "linux", "name": "Kubuntu", "version": "kubuntu", "image": "qemux/qemu:latest", "default_disk": 32},
    "l4": {"family": "linux", "name": "Xubuntu", "version": "xubuntu", "image": "qemux/qemu:latest", "default_disk": 32},
    "l5": {"family": "linux", "name": "Linux Mint", "version": "mint", "image": "qemux/qemu:latest", "default_disk": 32},
    "l6": {"family": "linux", "name": "Zorin OS", "version": "zorin", "image": "qemux/qemu:latest", "default_disk": 32},
    "l7": {"family": "linux", "name": "Debian", "version": "debian", "image": "qemux/qemu:latest", "default_disk": 32},
    "l8": {"family": "linux", "name": "Fedora", "version": "fedora", "image": "qemux/qemu:latest", "default_disk": 32},
    "l9": {"family": "linux", "name": "Arch Linux", "version": "arch", "image": "qemux/qemu:latest", "default_disk": 32, "hint": "Kullanıcı: arch | Şifre: arch"},
    "l10": {"family": "linux", "name": "CachyOS", "version": "cachy", "image": "qemux/qemu:latest", "default_disk": 32},
    "l11": {"family": "linux", "name": "Manjaro", "version": "manjaro", "image": "qemux/qemu:latest", "default_disk": 32},
    "l12": {"family": "linux", "name": "Gentoo", "version": "gentoo", "image": "qemux/qemu:latest", "default_disk": 40},
    "l13": {"family": "linux", "name": "NixOS", "version": "nixos", "image": "qemux/qemu:latest", "default_disk": 32},
    "l14": {"family": "linux", "name": "Kali Linux", "version": "kali", "image": "qemux/qemu:latest", "default_disk": 40},
    "l15": {"family": "linux", "name": "Tails", "version": "tails", "image": "qemux/qemu:latest", "default_disk": 16},
    "l16": {"family": "linux", "name": "OpenSUSE", "version": "suse", "image": "qemux/qemu:latest", "default_disk": 32},
    "l17": {"family": "linux", "name": "MX Linux", "version": "mx", "image": "qemux/qemu:latest", "default_disk": 24},
    "l18": {"family": "linux", "name": "AlmaLinux", "version": "alma", "image": "qemux/qemu:latest", "default_disk": 24},
    "l19": {"family": "linux", "name": "Rocky Linux", "version": "rocky", "image": "qemux/qemu:latest", "default_disk": 24},
    "l20": {"family": "linux", "name": "CentOS", "version": "centos", "image": "qemux/qemu:latest", "default_disk": 32},
    "l21": {"family": "linux", "name": "Slackware", "version": "slack", "image": "qemux/qemu:latest", "default_disk": 32},
    "l22": {"family": "linux", "name": "Alpine Linux", "version": "alpine", "image": "qemux/qemu:latest", "default_disk": 12, "hint": "Kullanıcı: root (Şifre yok)"},
    "l23": {"family": "linux", "name": "ZimaOS", "version": "zima", "image": "qemux/qemu:latest", "default_disk": 20},
    # BSD Sürümleri (Resmi ISO Bağlantıları)
    "b1": {
        "family": "bsd",
        "id_slug": "freebsd",
        "name": "FreeBSD 15.1 (AMD64)",
        "version": "https://download.freebsd.org/releases/amd64/amd64/ISO-IMAGES/15.1/FreeBSD-15.1-RELEASE-amd64-disc1.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    "b2": {
        "family": "bsd",
        "id_slug": "openbsd",
        "name": "OpenBSD 8.0 (AMD64)",
        "version": "https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/install80.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "hint": "Kurulum için (I)nstall veya kabuk için (S)hell seçin"
    },
    "b3": {
        "family": "bsd",
        "id_slug": "netbsd",
        "name": "NetBSD 11.1 (AMD64)",
        "version": "https://cdn.netbsd.org/pub/NetBSD/images/11.1/NetBSD-11.1-amd64.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    # Android Sürümleri (x86_64 Resmi ISO Bağlantıları)
    "a1": {
        "family": "android",
        "id_slug": "bliss16",
        "name": "Bliss OS 16 (Android 13)",
        "version": "https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS16/Gapps/Generic/Bliss-v16.9.7-x86_64-OFFICIAL-gapps-20241011.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)"
    },
    "a2": {
        "family": "android",
        "id_slug": "bliss15",
        "name": "Bliss OS 15 (Android 12L)",
        "version": "https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS15/Gapps/Generic/Bliss-v15.9.2-x86_64-OFFICIAL-gapps-20241012.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)"
    },
    "a3": {
        "family": "android",
        "id_slug": "bliss14",
        "name": "Bliss OS 14 (Android 11)",
        "version": "https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS14/OpenGApps/Generic/Bliss-v14.10.3-x86_64-OFFICIAL-opengapps-20241012.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)"
    },
    "a4": {
        "family": "android",
        "id_slug": "androidx86_9",
        "name": "Android-x86 9.0 (Pie)",
        "version": "https://downloads.sourceforge.net/project/android-x86/Release%209.0/android-x86_64-9.0-r2.iso",
        "mirrors": ["https://archive.org/download/android-x86_64-9.0-r2/android-x86_64-9.0-r2.iso"],
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)"
    },
    "a5": {
        "family": "android",
        "id_slug": "androidx86_8",
        "name": "Android-x86 8.1 (Oreo)",
        "version": "https://downloads.sourceforge.net/project/android-x86/Release%208.1/android-x86_64-8.1-r6.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)"
    },
    # iOS Sürümleri (Yerel QEMU VM: vphone-windows / vphone-linux ve qemu-ios)
    "i1": {
        "family": "ios",
        "id_slug": "ios27_iphone16",
        "name": "iOS 27 (iPhone 16 · vphone)",
        "version": "iphone16",
        "image": "vphone",
        "default_disk": 64,
        "hint": "vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone). İlk kurulumda WSL2 ile iOS imajı oluşturulur."
    },
    "i2": {
        "family": "ios",
        "id_slug": "ios27_duo",
        "name": "iOS 27.1 (iPhone Duo · vphone)",
        "version": "duo",
        "image": "vphone",
        "default_disk": 64,
        "hint": "Katlanabilir iPhone Duo sanal cihazı (Ctrl+F ile katla/aç)."
    },
    "i3": {
        "family": "ios",
        "id_slug": "ipados27_mini",
        "name": "iPadOS 27 (iPad mini · vphone)",
        "version": "ipadmini",
        "image": "vphone",
        "default_disk": 64,
        "hint": "vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone) ile iPadOS sanal makinesi."
    },
    "i4": {
        "family": "ios",
        "id_slug": "ios_legacy",
        "name": "iPhone OS / iOS 1–7 (qemu-ios)",
        "version": "legacy",
        "image": "qemu-ios",
        "default_disk": 16,
        "hint": "mada-02/iOS-Emulator (qemu-ios, OpenGL). Klasik iPhone/iPod touch sanal makinesi."
    },
}
DEFAULT_PORT = 8006
DEFAULT_RDP_PORT = 3389
DEFAULT_VNC_PORT = 5900
# Tüm ZeroVM verisi tek klasörde durur; alt klasörler gerektiğinde açılır.
# Başka bir yer için ZEROVM_HOME ortam değişkenini ayarlayın.
_HOME_PTR = os.path.join(os.path.expanduser("~"), ".zerovm_home")


def _clean_dir_path(p):
    p = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", str(p or ""))
    p = "".join(ch for ch in p if ord(ch) >= 32).strip().strip('"').strip("'")
    if not p:
        return ""
    if os.name == "nt":
        drive, rest = os.path.splitdrive(p)
        if any(c in rest for c in '<>"|?*'):
            return ""
    return os.path.abspath(os.path.expanduser(p))


def _resolve_home_dir():
    env_home = _clean_dir_path(os.environ.get("ZEROVM_HOME"))
    if env_home:
        return env_home
    if os.path.isfile(_HOME_PTR):
        try:
            with open(_HOME_PTR, "r", encoding="utf-8") as f:
                p = _clean_dir_path(f.read())
            if p:
                return p
        except OSError:
            pass
    return os.path.abspath(os.path.expanduser(os.path.join("~", "ZeroVM")))


HOME_DIR = _resolve_home_dir()
DEFAULT_STORAGE_ROOT = os.path.join(HOME_DIR, "vms")        # sistemler ve diskleri
SHARED_ROOT = os.path.join(HOME_DIR, "shared")              # sistemle paylaşılan dosyalar
SNAPSHOT_ROOT = os.path.join(HOME_DIR, "snapshots")         # anlık görüntüler
BACKUP_ROOT = os.path.join(HOME_DIR, "backups")             # yedekler
ICON_ROOT = os.path.join(HOME_DIR, "icons")                 # işletim sistemi logoları (kullanıcı ekler)
TOOLS_ROOT = os.path.join(HOME_DIR, "tools")                # yerel emülatör araçları (vphone, qemu-ios)
ICON_EXTS = (".svg", ".png", ".webp", ".jpg", ".jpeg")
REGISTRY_FILE = os.path.join(HOME_DIR, "registry.json")
ENV_READY_FLAG = os.path.join(HOME_DIR, ".env_ready")
WELCOME_DONE_FLAG = os.path.join(HOME_DIR, ".welcome_done")


def set_home_dir(new_dir):
    global HOME_DIR, DEFAULT_STORAGE_ROOT, SHARED_ROOT, SNAPSHOT_ROOT, BACKUP_ROOT, ICON_ROOT, TOOLS_ROOT, REGISTRY_FILE, ENV_READY_FLAG, WELCOME_DONE_FLAG, SETTINGS_FILE
    cleaned = _clean_dir_path(new_dir)
    if not cleaned:
        return
    HOME_DIR = cleaned
    DEFAULT_STORAGE_ROOT = os.path.join(HOME_DIR, "vms")
    SHARED_ROOT = os.path.join(HOME_DIR, "shared")
    SNAPSHOT_ROOT = os.path.join(HOME_DIR, "snapshots")
    BACKUP_ROOT = os.path.join(HOME_DIR, "backups")
    ICON_ROOT = os.path.join(HOME_DIR, "icons")
    TOOLS_ROOT = os.path.join(HOME_DIR, "tools")
    REGISTRY_FILE = os.path.join(HOME_DIR, "registry.json")
    ENV_READY_FLAG = os.path.join(HOME_DIR, ".env_ready")
    WELCOME_DONE_FLAG = os.path.join(HOME_DIR, ".welcome_done")
    SETTINGS_FILE = os.path.join(HOME_DIR, "settings.json")
    with open(_HOME_PTR, "w", encoding="utf-8") as f:
        f.write(HOME_DIR)

# Eski sürümlerin dağınık konumları (ilk açılışta HOME_DIR altına taşınır, kaldırırken temizlenir).
_USER = os.path.expanduser("~")
OLD_DIRS = [
    (os.path.join(_USER, "web_os_storage"), DEFAULT_STORAGE_ROOT),
    (os.path.join(_USER, "zerovm_storage"), DEFAULT_STORAGE_ROOT),
    (os.path.join(_USER, "zerovm_shared"), SHARED_ROOT),
    (os.path.join(_USER, "zerovm_snapshots"), SNAPSHOT_ROOT),
    (os.path.join(_USER, "zerovm_backups"), BACKUP_ROOT),
]
OLD_FILES = [
    (os.path.join(_USER, ".zerovm_registry.json"), REGISTRY_FILE),
    (os.path.join(_USER, ".web_os_registry.json"), REGISTRY_FILE),
    (os.path.join(_USER, ".zerovm_env_ready"), ENV_READY_FLAG),
]


SETTINGS_FILE = os.path.join(HOME_DIR, "settings.json")     # dil gibi kullanıcı ayarları
LANGS = ("tr", "en")
_LANG = []


def get_lang():
    if not _LANG:
        lang = ""
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                lang = json.load(f).get("lang", "")
        except (OSError, ValueError, AttributeError):
            pass
        _LANG.append(lang if lang in LANGS else "en")
    return _LANG[0]


def set_lang(lang):
    if lang not in LANGS:
        raise ValueError("Unsupported language")
    settings = {}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            settings = json.load(f)
        if not isinstance(settings, dict):
            settings = {}
    except (OSError, ValueError):
        pass
    settings["lang"] = lang
    os.makedirs(HOME_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4)
    _LANG[:] = [lang]


def tr(text):
    """Metinler Türkçe yazılır; İngilizce seçiliyse EN sözlüğünden çevrilir (yoksa olduğu gibi kalır)."""
    return EN.get(text, text) if get_lang() == "en" else text


# İngilizce çeviriler: anahtar, koddaki Türkçe metindir.
EN = {
    '\n--- Bağlantı Yöntemi Seçin ---': '\n--- Select Connection Method ---',
    '\n--- Başlatılacak Kurulu Sistemi Seçin ---': '\n--- Select the Installed System to Start ---',
    '\n--- Hangi Platformu Kurmak İstersiniz? ---': '\n--- Which Platform Do You Want to Install? ---',
    '\n--- Kurulacak Yeni {} Sürümünü Seçin ---': '\n--- Select the New {} Version to Install ---',
    '\n--- Kurulum Dosyalarını Temizle ---': '\n--- Clean Up Installation Files ---',
    '\n--- Silmek İstediğiniz Kurulu Sistemi Seçin ---': '\n--- Select the Installed System to Delete ---',
    '\n--- {} | Kurulum & Donanım Ayarları (Sistem: {} CPU, {} GB RAM) ---': '\n--- {} | Installation & Hardware Settings (Host: {} CPU, {} GB RAM) ---',
    "\n--- Özel ISO URL'si ile Sistem Kurulumu ---": '\n--- System Installation from a Custom ISO URL ---',
    '\n================ ZEROVM ANA MENÜ ================': '\n================ ZEROVM MAIN MENU ================',
    '\nPlatform Seçiminiz (0-5): ': '\nPlatform choice (0-5): ',
    '\nSeçiminiz: ': '\nYour choice: ',
    '\nSistem seçin: ': '\nSelect a system: ',
    '\n[!!!] DİKKAT: ZEROVM TAM KALDIRMA İŞLEMİ [!!!]': '\n[!!!] WARNING: ZEROVM FULL UNINSTALL [!!!]',
    '\n[!] Docker çalışmıyor: konteyner ve imajlar atlanıyor, dosyalar yine de silinecek.': '\n[!] Docker is not running: containers and images will be skipped, files will still be deleted.',
    '\n[!] Gentoo üzerinde paket kurulumu USE flag onayı nedeniyle tamamlanamadı.': '\n[!] Package installation on Gentoo could not be completed because USE flags need approval.',
    "\n[!] HATA: 'docker' komutu bulunamadı.": "\n[!] ERROR: 'docker' command not found.",
    '\n[!] Konteyner başlatılırken hata oluştu.': '\n[!] An error occurred while starting the container.',
    '\n[!] Kurulum tamamlanamadı.': '\n[!] Installation could not be completed.',
    '\n[!] UYARI: Windows WSL2 içinde KVM donanım hızlandırması aktif değil!': '\n[!] WARNING: KVM hardware acceleration is not active inside Windows WSL2!',
    '\n[!] Web sunucusu zamanında yanıt vermedi. Kontrol için: docker logs {}': '\n[!] The web server did not respond in time. To check: docker logs {}',
    '\n[!] İşlem kullanıcı tarafından iptal edildi.': '\n[!] Operation cancelled by the user.',
    '\n[!] Şunlar silinemedi (başka bir program kullanıyor veya izin yok):': '\n[!] The following could not be deleted (in use by another program or no permission):',
    "\n[*] Sesli Tam Ekran RDP için 'freerdp' istemcisi eksik. Kuruluyor...": "\n[*] The 'freerdp' client for full-screen RDP with sound is missing. Installing...",
    '\n[+] Başarılı! {} tarayıcınızda açılıyor: {}': '\n[+] Success! Opening {} in your browser: {}',
    "\n[+] Kuruldu. BİLGİSAYARI YENİDEN BAŞLATIN, Docker Desktop'ı bir kez açın, sonra ZeroVM'i çalıştırın.": '\n[+] Installed. RESTART YOUR COMPUTER, open Docker Desktop once, then run ZeroVM.',
    "\n[+] Kurulum tamam. Grup izinleri için OTURUMU KAPATIP AÇIN, sonra ZeroVM'i yeniden başlatın.": '\n[+] Setup complete. LOG OUT AND BACK IN for group permissions to apply, then restart ZeroVM.',
    '\n[+] ZeroVM ve kurulan tüm sistemler, dosyalar ve yedekler bilgisayarınızdan tamamen kaldırıldı!': '\n[+] ZeroVM and all installed systems, files and backups have been completely removed from your computer!',
    '\n[+] {} Yerel VNC Bağlantısı -> 127.0.0.1:{}': '\n[+] {} Local VNC connection -> 127.0.0.1:{}',
    '\n[+] Şifresiz & Sesli RDP Bağlantısı Açılıyor -> 127.0.0.1:{} (Kullanıcı: Docker)': '\n[+] Opening passwordless RDP connection with sound -> 127.0.0.1:{} (User: Docker)',
    '\n[i] Desteklenen tüm {} sürümleri zaten kurulu!': '\n[i] All supported {} versions are already installed!',
    "\n[i] Henüz kurulu bir işletim sistemi yok. Önce 'Yeni İşletim Sistemi Kur' seçeneğini kullanın.": "\n[i] No operating system is installed yet. Use 'Install New Operating System' first.",
    '\n[i] Sistemde kurulu herhangi bir sanal işletim sistemi bulunamadı.': '\n[i] No installed virtual operating system was found on this machine.',
    '\n[i] Temizlenecek kurulum dosyası bulunamadı.': '\n[i] No installation files found to clean up.',
    '\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.': '\n[i] {} is already running, only connecting. New settings take effect after stopping and starting it again.',
    '      Dizin: {}': '      Directory: {}',
    '      ZeroVM - Evrensel Sanal Sistem Yöneticisi   ': '      ZeroVM - Universal Virtual System Manager   ',
    '     Lütfen 1 ile {} arasında bir sayı girin.': '     Please enter a number between 1 and {}.',
    '     Lütfen 1024 ile 65535 arasında geçerli bir port girin.': '     Please enter a valid port between 1024 and 65535.',
    '     Lütfen Web portundan farklı, 1024-65535 arasında bir port girin.': '     Please enter a port between 1024 and 65535 that differs from the web port.',
    '     Lütfen en az 8 GB olacak şekilde bir sayı girin.': '     Please enter a number of at least 8 GB.',
    "    Docker'ı açıp tekrar deneyin ya da klasörleri elle silin.": '    Open Docker and try again, or delete the folders manually.',
    '  -> CPU Çekirdek Sayısı [Mevcut: {}]: ': '  -> CPU Core Count [Current: {}]: ',
    '  -> Disk Boyutu (GB) [Varsayılan: {}]: ': '  -> Disk Size (GB) [Default: {}]: ',
    '  -> Dosyalar şuraya kaydedilecek: {}': '  -> Files will be saved to: {}',
    '  -> ISO / İmaj İndirme Bağlantısı (URL): ': '  -> ISO / Image Download Link (URL): ',
    '  -> RAM Miktarı (GB) [Mevcut: {}]: ': '  -> RAM Amount (GB) [Current: {}]: ',
    '  -> Sesli RDP Port Numarası [Mevcut: {}]: ': '  -> RDP Port Number (with sound) [Current: {}]: ',
    '  -> Sistem Adı (Örn: EndeavourOS, Haiku, ReactOS): ': '  -> System Name (e.g. EndeavourOS, Haiku, ReactOS): ',
    '  -> Web Port Numarası [Mevcut: {}]: ': '  -> Web Port Number [Current: {}]: ',
    '  -> Yerel VNC Port Numarası [Mevcut: {}]: ': '  -> Local VNC Port Number [Current: {}]: ',
    '  1. Çalışan veya durdurulmuş tüm ZeroVM konteynerleri': '  1. All running or stopped ZeroVM containers',
    "  2. İndirilen 'dockurr/macos', 'dockurr/windows' ve 'qemux/qemu' Docker imajları": "  2. The downloaded 'dockurr/macos', 'dockurr/windows' and 'qemux/qemu' Docker images",
    '  3. Kurulu olan tüm işletim sistemleri ve sanal diskler:': '  3. All installed operating systems and virtual disks:',
    '  4. Paylaşılan dosyalar, anlık görüntüler, yedekler ve logolar: {}': '  4. Shared files, snapshots, backups and logos: {}',
    '  5. Eski sürümlerden kalan dağınık ZeroVM klasörleri': '  5. Scattered ZeroVM folders left over from older versions',
    '  Dizin             : {}': '  Directory         : {}',
    '  Donanım           : {} GB RAM | {} CPU | {} GB Disk': '  Hardware          : {} GB RAM | {} CPU | {} GB Disk',
    '  Erişim            : Web http://127.0.0.1:{} | RDP 127.0.0.1:{}': '  Access            : Web http://127.0.0.1:{} | RDP 127.0.0.1:{}',
    '  Erişim            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}': '  Access            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}',
    '  Giriş İpucu       : {}': '  Login hint        : {}',
    '  KVM Hızı          : {}': '  KVM Speed         : {}',
    '  ZeroVM Başlatıyor : {} ({})': '  Starting ZeroVM   : {} ({})',
    '  [0] Geri Dön': '  [0] Back',
    '  [1] Sistem\n  [2] Güç\n  [3] Dosya\n  [4] Yedek\n  [5] Araçlar\n  [7] Anlık Görüntü\n  [8] Dil / Language': '  [1] System\n  [2] Power\n  [3] Files\n  [4] Backup\n  [5] Tools\n  [7] Snapshot\n  [8] Dil / Language',
    '  [1] Web Tarayıcısı (noVNC - Tarayıcıda {})': '  [1] Web Browser (noVNC - {} in the browser)',
    '  [1] Web Tarayıcısı (noVNC - Tüm Windows Sürümleri)': '  [1] Web Browser (noVNC - All Windows versions)',
    '  [2] Uzak Masaüstü (RDP - Windows 10/11 Tam Ekran & Sesli)': '  [2] Remote Desktop (RDP - Windows 10/11 full screen & sound)',
    '  [2] Yerel VNC İstemcisi (Port {} - Tam Ekran)': '  [2] Local VNC Client (Port {} - Full screen)',
    '  [3] Linux (23 Dağıtım: Ubuntu, Arch, Gentoo, NixOS, Debian, Fedora, Kali...)': '  [3] Linux (23 distributions: Ubuntu, Arch, Gentoo, NixOS, Debian, Fedora, Kali...)',
    "  [5] Özel ISO URL'si ile Kur": '  [5] Install from a Custom ISO URL',
    "  [6] ZeroVM'i Tamamen Kaldır\n  [0] Çıkış": '  [6] Completely Uninstall ZeroVM\n  [0] Exit',
    ' -> HAZIR!': ' -> READY!',
    ' -> YANIT YOK!': ' -> NO RESPONSE!',
    ' Bulunamayanlar (harf rozeti kalır): {}': ' Not found (letter badge stays): {}',
    "'{}' için emin misiniz? (e/h): ": "Are you sure about '{}'? (y/n): ",
    '(günlük boş)': '(log is empty)',
    'Ad': 'Name',
    'Al': 'Receive',
    'Alınacak numara (0: vazgeç): ': 'Number to receive (0: cancel): ',
    'Anlık Görüntü': 'Snapshot',
    'Anlık görüntü adı: ': 'Snapshot name: ',
    'Arayüz Logolarını Sil': 'Delete UI Logos',
    'Araçlar': 'Tools',
    'Ayarlar': 'Settings',
    'BSD sistemlerde paylaşımlı klasör bu programda desteklenmiyor.': 'Shared folders are not supported for BSD systems in this program.',
    'Başka bir işlem sürüyor.': 'Another operation is in progress.',
    'Başlat': 'Start',
    'Bilgi': 'Info',
    'Bilgisayarınızdaki klasör: {}\n{}\nSistem bu özellikten önce başlatıldıysa bir kez yeniden başlatın.': 'Folder on your computer: {}\n{}\nIf the system was started before this feature, restart it once.',
    'Bilinmeyen işlem.': 'Unknown action.',
    'Bu işlem aşağıdakilerin TAMAMINI sisteminizden kalıcı olarak silecektir:': 'This operation will permanently delete ALL of the following from your system:',
    'Bu sistem veya ad zaten kurulu.': 'This system or name is already installed.',
    'Depolama Klasörünü Aç': 'Open Storage Folder',
    'Devam Ettir': 'Resume',
    'Disk (GB, yalnızca büyür)': 'Disk (GB, can only grow)',
    'Disk yalnızca büyütülebilir (en fazla 2048 GB).': 'The disk can only be enlarged (up to 2048 GB).',
    'Dosya': 'Files',
    'Dosya yok.': 'File not found.',
    'Duraklat': 'Pause',
    'Geri Dön': 'Back',
    'Geçersiz port yönlendirme: {} (örnek: 2222:22)': 'Invalid port forwarding: {} (example: 2222:22)',
    'Geçersiz seçim.': 'Invalid choice.',
    'Gönderilecek dosya/klasör yolu: ': 'Path of the file/folder to send: ',
    'Günlükler': 'Logs',
    'Güç': 'Power',
    'Kapat': 'Shut Down',
    'Kaydedilecek klasör: ': 'Folder to save to: ',
    'Kaynak Kullanımı': 'Resource Usage',
    'Klonla': 'Clone',
    'Klonun adı: ': 'Name of the clone: ',
    'Kurulum Dosyalarını Temizle': 'Clean Up Installation Files',
    'Linux içinde: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared': 'Inside Linux: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared',
    'Logo yok.': 'No logo found.',
    'Not': 'Note',
    'Numara (0: vazgeç): ': 'Number (0: cancel): ',
    'Paylaşım Klasörünü Aç': 'Open Shared Folder',
    'Paylaşımlı klasör (e/h)': 'Shared folder (y/n)',
    'Port yönlendirme (2222:22,8080:80 | yok: -)': 'Port forwarding (2222:22,8080:80 | none: -)',
    'Portlar 1024-65535 arasında olmalı.': 'Ports must be between 1024 and 65535.',
    'RAM en fazla {} GB, CPU en fazla {} olabilir.': 'RAM can be at most {} GB, CPU at most {}.',
    'RDP portu': 'RDP port',
    'Seçiminiz [Varsayılan: 1]: ': 'Your choice [Default: 1]: ',
    'Sil': 'Delete',
    'Sistem': 'System',
    'Sistem bulunamadı.': 'System not found.',
    'Sistem İçinden Nasıl Erişilir?': 'How to Access from Inside the System?',
    'Sistemden Dosya/Klasör Al': 'Receive File/Folder from System',
    'Sisteme Dosya/Klasör Gönder': 'Send File/Folder to System',
    'Tarayıcıda Aç': 'Open in Browser',
    'Tümünü Kapat': 'Shut Down All',
    'VNC portu': 'VNC port',
    'Web portu': 'Web port',
    "Windows içinde Dosya Gezgini'ne \\\\host.lan\\Data yazın.": 'Inside Windows, type \\\\host.lan\\Data into File Explorer.',
    'Yedek': 'Backup',
    'Yedek Al': 'Back Up',
    'Yedek dosyasının yolu (.tar) [Enter: yedekler klasöründen seç]: ': 'Path of the backup file (.tar) [Enter: pick from the backups folder]: ',
    'Yedekten Yükle': 'Restore from Backup',
    'Yedeğin kaydedileceği klasör [Enter: {}]: ': 'Folder to save the backup to [Enter: {}]: ',
    'Yeni Kur': 'Install New',
    'Yeniden Başlat': 'Restart',
    'Yetkisiz. Programın açtığı adresi kullanın.': 'Unauthorized. Use the address the program opened.',
    'Yine de yavaş modda (KVM olmadan) devam etmek ister misiniz? (e/h): ': 'Continue anyway in slow mode (without KVM)? (y/n): ',
    'Yükleme yarım kaldı.': 'Upload was incomplete.',
    "ZeroVM arayüzü: {}\nVeri klasörü: {}\nKapatmak için Ctrl+C veya arayüzdeki 'Çıkış' düğmesi.": "ZeroVM interface: {}\nData folder: {}\nTo quit, press Ctrl+C or use the 'Exit' button in the interface.",
    "ZeroVM'i ve her şeyi tamamen kaldırmak istediğinize emin misiniz? (EVET yazın): ": 'Are you sure you want to completely remove ZeroVM and everything? (type YES): ',
    'Zorla Kapat (veri kaybı olabilir)': 'Force Shut Down (may lose data)',
    "[!] 'pkexec' bulunamadı. İlk kurulumu terminalde zerovm.py ile yapın.": "[!] 'pkexec' not found. Do the first setup in a terminal with zerovm.py.",
    "[!] '{}' ve TÜM VERİLERİ ({} GB) silinecek. Emin misiniz? (e/h): ": "[!] '{}' and ALL ITS DATA ({} GB) will be deleted. Are you sure? (y/n): ",
    '[!] Atlandı (bulunamadı veya kısayol): {}': '[!] Skipped (not found or a shortcut): {}',
    '[!] Atlandı (hedefi içeriyor): {}': '[!] Skipped (contains the destination): {}',
    '[!] Bazı dosyalar silinemedi (izin sorunu olabilir).': '[!] Some files could not be deleted (may be a permission issue).',
    '[!] Bu Windows sürümünde RDP kapalı veya henüz aktif değil. Otomatik Web Tarayıcısına geçiliyor...': '[!] RDP is off or not yet active on this Windows version. Switching to the web browser automatically...',
    '[!] Bu ad mevcut bir sistemle çakışıyor. Farklı bir ad girin.': '[!] This name conflicts with an existing system. Enter a different name.',
    '[!] Bu adda bir anlık görüntü var.': '[!] A snapshot with this name already exists.',
    '[!] Bu dosya geçerli bir ZeroVM yedeği değil.': '[!] This file is not a valid ZeroVM backup.',
    '[!] Bu işlem için önce sistemi kapatın.': '[!] Shut the system down first for this operation.',
    '[!] Bu sistem zaten mevcut. Geri yüklemek için önce silin.': '[!] This system already exists. Delete it first to restore.',
    '[!] Bu sistem çalışıyor. Önce durdurun.': '[!] This system is running. Stop it first.',
    '[!] Desteklenmeyen işletim sistemi.': '[!] Unsupported operating system.',
    "[!] Docker Desktop bulunamadı. 'Ortamı Kur' düğmesine basın.": "[!] Docker Desktop not found. Press the 'Set up environment' button.",
    '[!] Docker Desktop kurulamadı.': '[!] Docker Desktop could not be installed.',
    '[!] Docker Desktop zamanında yanıt vermedi.': '[!] Docker Desktop did not respond in time.',
    "[!] Docker bulunamadı. 'Ortamı Kur' düğmesine basın.": "[!] Docker not found. Press the 'Set up environment' button.",
    "[!] Docker kurulu değil. 'Ortamı Kur' düğmesine basın.": "[!] Docker is not installed. Press the 'Set up environment' button.",
    '[!] Docker servisi başlatılamadı.': '[!] The Docker service could not be started.',
    '[!] Docker servisi başlatılamadı: {}': '[!] The Docker service could not be started: {}',
    '[!] Docker zamanında yanıt vermedi. Docker Desktop penceresini kontrol edip tekrar deneyin.': '[!] Docker did not respond in time. Check the Docker Desktop window and try again.',
    "[!] Docker çalışıyor ama erişim izni yok. 'Ortamı Kur'a basın; kurduysanız oturumu kapatıp açın.": "[!] Docker is running but you lack access permission. Press 'Set up environment'; if already installed, log out and back in.",
    "[!] Gentoo'da 'net-misc/freerdp' USE flag onayı gerektiriyor olabilir.": "[!] On Gentoo, 'net-misc/freerdp' may require USE flag approval.",
    '[!] Geçerli bir HTTP/HTTPS bağlantısı girmelisiniz.': '[!] You must enter a valid HTTP/HTTPS link.',
    '[!] Güncellenemedi.': '[!] Could not be updated.',
    '[!] Kayıt dosyası bozuk ({}). Yedeklendi: {}': '[!] The registry file is corrupt ({}). Backed up to: {}',
    '[!] Klasör açılamadı: {}': '[!] Folder could not be opened: {}',
    '[!] Klasör bulunamadı.': '[!] Folder not found.',
    "[!] Linux sisteminizde 'xfreerdp' veya 'remmina' kurulu değil. Otomatik Web Tarayıcısına geçiliyor...": "[!] Neither 'xfreerdp' nor 'remmina' is installed on your Linux system. Switching to the web browser automatically...",
    '[!] Logo klasörü silinemedi.': '[!] The logo folder could not be deleted.',
    "[!] NixOS algılandı. configuration.nix içine 'virtualisation.docker.enable = true;' ve 'pkgs.freerdp' ekleyin.": "[!] NixOS detected. Add 'virtualisation.docker.enable = true;' and 'pkgs.freerdp' to configuration.nix.",
    "[!] Otomatik Docker kurulumu başarısız oldu. Lütfen Docker Desktop'ı manuel yükleyin.": '[!] Automatic Docker installation failed. Please install Docker Desktop manually.',
    '[!] Sistem çalışmıyor. Önce başlatın.': '[!] The system is not running. Start it first.',
    '[!] Taşınamadı ({}): {}': '[!] Could not be moved ({}): {}',
    '[!] Taşınmadı (hedefte aynı ad var): {}': '[!] Not moved (same name exists at the destination): {}',
    '[!] WSL2 etkinleştirilemedi.': '[!] WSL2 could not be enabled.',
    '[!] Yalnızca kurulum TAMAMEN bittiyse silin. Canlı (live) sistemler bu dosyalar olmadan açılmaz.': '[!] Only delete if the installation has COMPLETELY finished. Live systems will not boot without these files.',
    '[!] Yedek almadan önce sistemi kapatın.': '[!] Shut the system down before backing up.',
    '[!] Yedek, sistemin kendi klasörüne kaydedilemez.': "[!] The backup cannot be saved inside the system's own folder.",
    '[!] Yedekteki ayar dosyası kullanılamıyor: {}': '[!] The settings file in the backup is unusable: {}',
    "[!] Yönetici izni reddedildi. Lütfen sağ tıklayıp 'Yönetici olarak çalıştır' deyin.": "[!] Administrator permission was denied. Please right-click and choose 'Run as administrator'.",
    '[!] {} başlatılamadı ({}). Otomatik Web Tarayıcısına geçiliyor...': '[!] {} could not be started ({}). Switching to the web browser automatically...',
    "[!] {}: otomatik kurulum yok. Docker'ı dağıtımınızın belgelerine göre kurun.": "[!] {}: no automatic installation. Install Docker following your distribution's documentation.",
    "[*] '{}' durumuna dönülüyor...": "[*] Returning to the '{}' state...",
    '[*] Ana Sistem : {} ({}) | Donanım: {} CPU, {} GB RAM': '[*] Host system: {} ({}) | Hardware: {} CPU, {} GB RAM',
    '[*] Anlık görüntü alınıyor ({} GB)...': '[*] Taking snapshot ({} GB)...',
    '[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...': '[*] Starting Docker Desktop, waiting for it to be ready...',
    '[*] Docker Desktop başlatılıyor...': '[*] Starting Docker Desktop...',
    '[*] Docker bulunamadı. Winget üzerinden otomatik kuruluyor...': '[*] Docker not found. Installing automatically via Winget...',
    '[*] Docker servisi başlatılıyor...': '[*] Starting the Docker service...',
    '[*] Eski dosya düzeni tek klasöre taşınıyor: {}': '[*] Moving the old file layout into a single folder: {}',
    '[*] Kaldırma işlemi iptal edildi.': '[*] Uninstall cancelled.',
    '[*] Klonlanıyor ({} GB)...': '[*] Cloning ({} GB)...',
    '[*] Sanal makine başlatılıyor ({})': '[*] Starting virtual machine ({})',
    '[*] Veri Klasörü: {}': '[*] Data folder: {}',
    '[*] WSL2 etkinleştiriliyor (yönetici izni istenecek)...': '[*] Enabling WSL2 (administrator permission will be requested)...',
    '[*] WSL2 iç içe sanallaştırma (Nested Virtualization) yapılandırılıyor...': '[*] Configuring WSL2 nested virtualization...',
    '[*] Yedek alınıyor ({} GB, zaman alabilir): {}': '[*] Backing up ({} GB, may take a while): {}',
    '[*] Yedek açılıyor, bu işlem zaman alabilir...': '[*] Extracting the backup, this may take a while...',
    '[*] Yeni WSL2 ayarlarının aktif olması için WSL yeniden başlatılıyor...': '[*] Restarting WSL so the new WSL2 settings take effect...',
    '[*] ZeroVM kurulum ve yönetim işlemleri için Yönetici izni isteniyor...': '[*] Administrator permission is requested for ZeroVM setup and management operations...',
    '[*] {} üzerinde Docker kuruluyor...': '[*] Installing Docker on {}...',
    '[*] Çalışan tüm ZeroVM konteynerleri durduruluyor...': '[*] Stopping all running ZeroVM containers...',
    '[*] İmaj güncelleniyor: {}': '[*] Updating image: {}',
    '[+] Alındı: {}': '[+] Taken: {}',
    '[+] Anlık görüntü silindi: {}': '[+] Snapshot deleted: {}',
    '[+] Dil değiştirildi: Türkçe': '[+] Language changed: English',
    "[+] Docker Desktop kuruldu! Lütfen bilgisayarınızı yeniden başlatıp ZeroVM'i tekrar çalıştırın.": '[+] Docker Desktop installed! Please restart your computer and run ZeroVM again.',
    '[+] Docker hazır!': '[+] Docker is ready!',
    '[+] Docker servisi hazır!': '[+] Docker service is ready!',
    '[+] Geri dönüldü.': '[+] Reverted.',
    '[+] Geri yüklendi: {}': '[+] Restored: {}',
    '[+] Gönderildi: {}': '[+] Sent: {}',
    '[+] Güncel. Yeniden başlatınca kullanılır.': '[+] Up to date. It will be used after a restart.',
    '[+] Kaydedildi. Yeniden başlatınca uygulanır.': '[+] Saved. Applied after a restart.',
    '[+] Klon hazır: {}': '[+] Clone ready: {}',
    '[+] Kopyalandı: {}': '[+] Copied: {}',
    '[+] Taşıma tamamlandı.': '[+] Move completed.',
    '[+] Tüm sanal makineler güvenli şekilde durduruldu.': '[+] All virtual machines were shut down safely.',
    '[+] Windows WSL2 KVM Donanım Hızlandırması AKTİF!': '[+] Windows WSL2 KVM hardware acceleration is ACTIVE!',
    '[+] Yedek hazır.': '[+] Backup ready.',
    '[+] {} başarıyla silindi.': '[+] {} deleted successfully.',
    '[i] Anlık görüntü yok.': '[i] No snapshots.',
    "[i] Değiştirmek istemediğiniz alanda Enter'a basın.": '[i] Press Enter in any field you do not want to change.',
    '[i] Doğrudan indirilebilir .iso, .qcow2 veya .img bağlantısı girebilirsiniz.': '[i] You can enter a directly downloadable .iso, .qcow2 or .img link.',
    '[i] Hiç logo inmediyse internet bağlantısını kontrol edin.': '[i] If no logos downloaded, check your internet connection.',
    '[i] Klasör: {}': '[i] Folder: {}',
    '[i] NixOS için: environment.systemPackages = [ pkgs.freerdp ];': '[i] For NixOS: environment.systemPackages = [ pkgs.freerdp ];',
    '[i] Paylaşım klasörü boş. Önce sanal sistemin içinden dosyayı oraya kopyalayın.': '[i] The shared folder is empty. First copy the file into it from inside the virtual system.',
    '[i] Tarayıcıda ses almak için sağ üstteki: Settings -> Advanced -> Audio seçeneğini açın.': '[i] To get sound in the browser, enable: top right Settings -> Advanced -> Audio.',
    "[i] Varsayılan/mevcut değerleri kabul etmek için doğrudan Enter'a basın.\n": '[i] Press Enter to accept the default/current values.\n',
    '[i] Yerel VNC istemcisi bulunamadı. Otomatik Web Tarayıcısına geçiliyor...': '[i] No local VNC client found. Switching to the web browser automatically...',
    "[i] {} içinde ZeroVM'e ait olmayan dosyalar var; klasör korundu.": '[i] {} contains files that do not belong to ZeroVM; the folder was kept.',
    '[i] {} içinde yedek yok.': '[i] No backups in {}.',
    '[i] {} portu kullanılamıyor, {} kullanılacak.': '[i] Port {} is unavailable, {} will be used.',
    '[i] Çalışan ZeroVM sistemi yok.': '[i] No ZeroVM system is running.',
    'devam ettiriliyor': 'resuming',
    'duraklatılıyor': 'pausing',
    'güvenli şekilde kapatılıyor (2 dakikaya kadar sürebilir)': 'shutting down safely (can take up to 2 minutes)',
    'kapalı': 'off',
    'kayıt bir sözlük değil': 'the registry is not a dictionary',
    "macOS Terminal'de 'sudo -S mount_9p shared' çalıştırın, sonra Finder > Git > Bilgisayar.": 'macOS Terminal: run "sudo -S mount_9p shared", then Finder > Go > Computer.',
    'tanınmayan Docker imajı': 'unrecognized Docker image',
    'zorla kapatılıyor': 'forcing shutdown',
    '{} ({})\nDurum: {}\nDonanım: {} GB RAM, {} CPU, {} GB disk\nPortlar: web {}, RDP {}, VNC {}\nKullanılan alan: {} GB\nDizin: {}\n{}': '{} ({})\nStatus: {}\nHardware: {} GB RAM, {} CPU, {} GB disk\nPorts: web {}, RDP {}, VNC {}\nSpace used: {} GB\nDirectory: {}\n{}',
    '{} logo dosyası silinecek (arayüzde harf rozetine dönülür). Emin misiniz? (e/h): ': '{} logo files will be deleted (the UI returns to letter badges). Are you sure? (y/n): ',
    '{} ve sonrasında boş port bulunamadı.': 'No free port found from {} onward.',
    '{}: {} ile {} arasında olmalı.': '{}: must be between {} and {}.',
    'Önce sistemi kapatın.': 'Shut the system down first.',
    'Özel ISO': 'Custom ISO',
    'Özel kurulum için ad ve HTTP(S) bağlantısı gerekli.': 'A name and an HTTP(S) link are required for a custom installation.',
    'İmajı Güncelle': 'Update Image',
    'Kullanıcı: arch | Şifre: arch': 'User: arch | Password: arch',
    'Kullanıcı: root (Şifre yok)': 'User: root (no password)',
    'Kurulum için (I)nstall veya kabuk için (S)hell seçin': 'Choose (I)nstall to install or (S)hell for a shell',
    'vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone). İlk kurulumda WSL2 ile iOS imajı oluşturulur.': 'vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone). First setup creates the iOS image via WSL2.',
    'Katlanabilir iPhone Duo sanal cihazı (Ctrl+F ile katla/aç).': 'Foldable iPhone Duo virtual device (Ctrl+F to fold/unfold).',
    'vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone) ile iPadOS sanal makinesi.': 'iPadOS virtual machine via vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone).',
    'mada-02/iOS-Emulator (qemu-ios, OpenGL). Klasik iPhone/iPod touch sanal makinesi.': 'mada-02/iOS-Emulator (qemu-ios, OpenGL). Classic iPhone/iPod touch virtual machine.',
    '  Backend           : {} (Yerel GPU/QEMU Penceresi)': '  Backend           : {} (Native GPU/QEMU Window)',
    '  Güvenli Mod       : {}': '  Safe Mode         : {}',
    'AÇIK': 'ON',
    '[i] iOS sanal makineleri tarayıcı yerine yerel GPU penceresinde (Vulkan/OpenGL) açılır.': '[i] iOS virtual machines open in a native GPU window (Vulkan/OpenGL) instead of a browser.',
    '[i] Duraklatma/Devam Ettirme yerel iOS VM için desteklenmiyor.': '[i] Pause/Resume is not supported for native iOS VMs.',
    '[i] İmaj güncellemesi yalnızca Docker tabanlı sistemler içindir.': '[i] Image update is only for Docker-based systems.',
    '[*] {} indiriliyor: {}': '[*] Downloading {}: {}',
    '[+] {} kurulumu tamamlandı.': '[+] {} installation completed.',
    '[!] {} indirilemedi: {}': '[!] Failed to download {}: {}',
    '[i] {} içinde Disk.img bulunamadı. Kurulum sihirbazı açılıyor...': '[i] Disk.img not found in {}. Opening setup wizard...',
    '[i] Sihirbazda telefonu oluşturduktan (veya .zip içe aktardıktan) sonra ZeroVM üzerinden tekrar Başlatın.': '[i] After creating (or importing .zip) the phone in the wizard, click Start again in ZeroVM.',
    '[+] {} yerel pencerede başlatıldı (PID: {}).': '[+] {} started in native window (PID: {}).',
    "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)": "In GRUB, select 'Advanced options -> No Hardware Acceleration' (or press 'e' and append 'nomodeset HWACCEL=0' to the linux line)",
    "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)": "In GRUB, select 'Advanced options -> No Hardware Acceleration / VESA' (or press 'e' and append 'nomodeset' to the linux line)",
    'Android root terminalinde: su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"': 'Inside Android root terminal: su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"',
    '[*] {} ISO indiriliyor: {}': '[*] Downloading {} ISO: {}',
    '[i] /dev/kvm Docker içinde erişilemiyor, KVM=N ile yeniden deneniyor...': '[i] /dev/kvm is not accessible inside Docker, retrying with KVM=N...',
    '[*] İndiriliyor: {} / {} MB (%{})': '[*] Downloading: {} / {} MB ({}%)',
    '[*] İndiriliyor: {} MB': '[*] Downloading: {} MB',
    '[+] ISO hazır: {} ({} MB)': '[+] ISO ready: {} ({} MB)',
    '[!] İndirme başarısız ({}): {}': '[!] Download failed ({}): {}',
    '\n[!] Android ISO indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.': '\n[!] Could not download the Android ISO. Check your internet connection and try again.',
    'HTML sayfası döndü (doğrudan ISO değil)': 'Received an HTML page (not a direct ISO)',
    'Geçersiz veya eksik ISO dosyası': 'Invalid or incomplete ISO file',
    '[*] WSL2 ({}) KVM + QEMU başlatılıyor...': '[*] Starting WSL2 ({}) KVM + QEMU...',
    '[*] WSL2 içine QEMU / noVNC paketleri kuruluyor (ilk seferde bir kez)...': '[*] Installing QEMU / noVNC packages in WSL2 (one-time setup)...',
    '[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...': '[*] First-time setup: checking required programs and dependencies...',
    '[*] WSL2 Ubuntu-22.04 dağıtımı bulunamadı, kuruluyor...': '[*] WSL2 Ubuntu-22.04 distro not found, installing...',
    '[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.': '[+] First-time setup complete. You will not be asked again on future launches.',
    '[!] WSL2 etkinleştirildi. Lütfen bilgisayarı yeniden başlatıp ZeroVM\'i tekrar çalıştırın.': '[!] WSL2 enabled. Please restart your computer and run ZeroVM again.',
    'Akıcı': 'Smooth',
    'Yavaş (KVM kapalı / düşük kaynak)': 'Slow (KVM off / low resources)',
    'Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)': 'Limited (16 GB+ RAM & Vulkan GPU recommended)',
    '[i] Duraklatma/Devam Ettirme WSL2 KVM VM için desteklenmiyor.': '[i] Pause/Resume is not supported for WSL2 KVM VMs.',
    '[*] Docker Desktop indiriliyor: {}': '[*] Downloading Docker Desktop: {}',
    '[*] Tek yönetici onayı ile WSL2 / Docker kurulumu yapılıyor...': '[*] Running WSL2 / Docker setup with a single administrator prompt...',
    '[+] Tüm bileşenler kuruldu! Etkinleşmesi için bilgisayarı şimdi BİR KEZ yeniden başlatın.': '[+] All components installed! Please restart your computer ONCE now for changes to take effect.',
    '[*] Önceki kurulum devam ettiriliyor...': '[*] Resuming previous setup...',
    'QEMU Donanım Türleri': 'QEMU Hardware Types',
    'Varsayılan': 'Default',
    'Disk Denetleyici': 'Disk Controller',
    'Ekran Kartı (VGA)': 'Graphics (VGA)',
    'Ağ Kartı (NIC)': 'Network Adapter (NIC)',
    'Önyükleme (Boot)': 'Boot Mode',
    'Makine / Yonga Seti': 'Machine / Chipset',
    'CPU Türü': 'CPU Type',
    'USB Denetleyici': 'USB Controller',
    'Ses Kartı': 'Sound Card',
    'Ek QEMU Argümanları': 'Extra QEMU Arguments',
    'Geçersiz {} değeri: {} (izin verilen: {})': 'Invalid {} value: {} (allowed: {})',
    'QEMU Donanım': 'QEMU Hardware',
    "[!] macOS üzerinde Docker bulunamadı. Homebrew ile 'brew install --cask docker' çalıştırın veya Docker Desktop kurun.": "[!] Docker not found on macOS. Run 'brew install --cask docker' with Homebrew or install Docker Desktop.",
    '[*] Homebrew üzerinden Docker Desktop kuruluyor...': '[*] Installing Docker Desktop via Homebrew...',
    'macOS Ekran Paylaşımı (VNC)': 'macOS Screen Sharing (VNC)',
    'Windows App / RDP İstemcisi': 'Windows App / RDP Client',
    '[+] macOS Hypervisor.framework (HVF) AKTİF!': '[+] macOS Hypervisor.framework (HVF) ACTIVE!',
    '[*] Homebrew üzerinden QEMU kuruluyor...': '[*] Installing QEMU via Homebrew...',
    '[*] Docker Desktop (.dmg) indiriliyor: {}': '[*] Downloading Docker Desktop (.dmg): {}',
    '[*] Docker Desktop kuruluyor...': '[*] Installing Docker Desktop...',
    '[!] Docker Desktop .dmg kurulumu başarısız oldu.': '[!] Docker Desktop .dmg installation failed.',
    '[*] Homebrew kuruluyor...': '[*] Installing Homebrew...',
    '[i] Intel Mac üzerinde Homebrew kurulumu atlandı veya desteklenmiyor; doğrudan Docker.dmg ile devam ediliyor.': '[i] Homebrew installation skipped or unsupported on Intel Mac; continuing directly with Docker.dmg.',
    '[*] Tüm macOS bağımlılıkları kuruluyor (Homebrew, Docker, QEMU, FreeRDP)...': '[*] Installing all macOS dependencies (Homebrew, Docker, QEMU, FreeRDP)...',
}


QEMU_HW_FIELDS = (
    ("disk_type", "Disk Denetleyici", ("", "virtio", "scsi", "ide", "sata", "nvme", "usb")),
    ("vga", "Ekran Kartı (VGA)", ("", "virtio", "vmware", "std", "qxl", "cirrus", "none")),
    ("net_type", "Ağ Kartı (NIC)", ("", "virtio", "e1000", "e1000e", "rtl8139", "vmxnet3")),
    ("boot_mode", "Önyükleme (Boot)", ("", "uefi", "legacy", "windows", "windows_legacy")),
    ("machine_type", "Makine / Yonga Seti", ("", "q35", "pc")),
    ("cpu_type", "CPU Türü", ("", "host", "qemu64", "max", "kvm64")),
    ("usb_type", "USB Denetleyici", ("", "qemu-xhci", "usb-ehci", "piix3-usb-uhci")),
    ("audio_type", "Ses Kartı", ("", "intel-hda", "ac97", "es1370", "none")),
)
_QEMU_HW_MAP = {k: (lbl, opts) for k, lbl, opts in QEMU_HW_FIELDS}


def normalize_qemu_hw_value(key, val):
    v = ("" if val is None else str(val)).strip().lower()
    if v in ("auto", "default", "varsayılan", "-"):
        v = ""
    if key in _QEMU_HW_MAP:
        lbl, opts = _QEMU_HW_MAP[key]
        if v not in opts:
            raise ValueError(tr('Geçersiz {} değeri: {} (izin verilen: {})').format(
                tr(lbl), v, ", ".join(o or "auto" for o in opts)))
    return v


def format_qemu_hw_summary(cfg, item=None):
    parts = []
    for k, lbl, _ in QEMU_HW_FIELDS:
        val = cfg.get(k) or (item.get(k, "") if item else "")
        if val:
            parts.append(f"{tr(lbl)}: {val}")
    if cfg.get("qemu_args"):
        parts.append(f"Args: {cfg['qemu_args']}")
    return " | ".join(parts) if parts else tr('Varsayılan')


def build_wsl_qemu_hw_args(cfg, item, disk_wsl, iso_path, wsl_shared):
    disk_type = cfg.get("disk_type") or item.get("disk_type") or "virtio"
    vga = cfg.get("vga") or item.get("vga") or "vmware"
    net_type = cfg.get("net_type") or "virtio"
    boot_mode = cfg.get("boot_mode") or item.get("boot_mode") or ""
    machine_type = cfg.get("machine_type") or "q35"
    cpu_type = cfg.get("cpu_type") or "host"
    usb_type = cfg.get("usb_type") or "qemu-xhci"
    audio_type = cfg.get("audio_type") or ""
    extra_args = (cfg.get("qemu_args") or "").strip()

    if disk_type == "scsi":
        drive_arg = (f"-device virtio-scsi-pci,id=scsi0 "
                     f"-drive file='{disk_wsl}',if=none,id=hd0,format=qcow2 "
                     f"-device scsi-hd,drive=hd0,bus=scsi0.0")
    elif disk_type == "sata":
        drive_arg = (f"-device ahci,id=ahci0 "
                     f"-drive file='{disk_wsl}',if=none,id=hd0,format=qcow2 "
                     f"-device ide-hd,drive=hd0,bus=ahci0.0")
    elif disk_type == "nvme":
        drive_arg = (f"-drive file='{disk_wsl}',if=none,id=hd0,format=qcow2 "
                     f"-device nvme,serial=zerovm0,drive=hd0")
    elif disk_type == "usb":
        drive_arg = (f"-drive file='{disk_wsl}',if=none,id=hd0,format=qcow2 "
                     f"-device usb-storage,drive=hd0")
    elif disk_type == "ide":
        drive_arg = f"-drive file='{disk_wsl}',if=ide,format=qcow2"
    else:
        drive_arg = f"-drive file='{disk_wsl}',if=virtio,format=qcow2"

    nic_dev = "virtio-net-pci" if net_type == "virtio" else net_type
    cdrom_arg = f"-cdrom '{_win_to_wsl_path(iso_path)}'" if iso_path else ""
    shared_arg = (f"-fsdev local,id=fsdev0,path='{wsl_shared}',security_model=none "
                  f"-device virtio-9p-pci,fsdev=fsdev0,mount_tag=shared") if cfg.get("shared", True) else ""
    audio_arg = ""
    if audio_type == "intel-hda":
        audio_arg = "-device ich9-intel-hda -device hda-duplex"
    elif audio_type == "ac97":
        audio_arg = "-device AC97"
    elif audio_type == "es1370":
        audio_arg = "-device ES1370"
    boot_arg = ""
    if boot_mode == "uefi":
        boot_arg = "$(test -f /usr/share/OVMF/OVMF_CODE.fd && echo '-bios /usr/share/OVMF/OVMF_CODE.fd')"

    return (
        f"-cpu {cpu_type} -machine {machine_type} "
        f"-smp {int(cfg['cpu_cores'])} -m {int(cfg['ram_gb'])}G -vga {vga} "
        f"{boot_arg} {drive_arg} {cdrom_arg} "
        f"-device {usb_type} -device usb-tablet "
        f"-netdev user,id=net0 -device {nic_dev},netdev=net0 "
        f"{audio_arg} {shared_arg} {extra_args}"
    ).strip()


def build_docker_qemu_args(cfg, item):
    args = []
    machine_type = cfg.get("machine_type") or ""
    if machine_type:
        args.extend(["-machine", machine_type])
    cpu_type = cfg.get("cpu_type") or ""
    if cpu_type:
        args.extend(["-cpu", cpu_type])
    net_type = cfg.get("net_type") or ""
    if net_type:
        nic_dev = "virtio-net-pci" if net_type == "virtio" else net_type
        args.extend(["-nic", f"user,model={nic_dev}"])
    usb_type = cfg.get("usb_type") or ""
    if usb_type:
        args.extend(["-device", usb_type])
    audio_type = cfg.get("audio_type") or ""
    if audio_type == "intel-hda":
        args.extend(["-device", "ich9-intel-hda", "-device", "hda-duplex"])
    elif audio_type == "ac97":
        args.extend(["-device", "AC97"])
    elif audio_type == "es1370":
        args.extend(["-device", "ES1370"])
    extra_args = (cfg.get("qemu_args") or "").strip()
    joined = " ".join(args)
    if extra_args:
        joined = f"{joined} {extra_args}".strip()
    return joined


def is_admin():
    if platform.system().lower() == "windows":
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    return os.geteuid() == 0


def get_docker_cmd():
    if platform.system().lower() in ("windows", "darwin") or is_admin():
        return ["docker"]
    try:
        groups = subprocess.check_output(["id", "-nG"], text=True).split()
        if "docker" in groups:
            return ["docker"]
    except Exception:
        pass
    return ["sudo", "docker"]


def get_os_info():
    system = platform.system().lower()
    distro = "unknown"
    if system == "linux" and os.path.exists("/etc/os-release"):
        with open("/etc/os-release", encoding="utf-8", errors="ignore") as f:
            content = f.read().lower()
            for d in ["gentoo", "nixos", "opensuse", "alpine", "ubuntu", "debian", "arch", "fedora"]:
                if d in content:
                    distro = d
                    break
    elif system == "windows":
        distro = "windows"
    elif system == "darwin":
        distro = "macos"
    return system, distro


def get_host_specs():
    total_cpu = os.cpu_count() or 4
    total_ram_gb = 8
    try:
        if platform.system().lower() == "linux":
            with open("/proc/meminfo", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        total_ram_gb = max(4, round(kb / (1024 * 1024)))
                        break
        elif platform.system().lower() == "windows":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            total_ram_gb = max(4, round(stat.ullTotalPhys / (1024 ** 3)))
        elif platform.system().lower() == "darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=5).strip()
            total_ram_gb = max(4, round(int(out) / (1024 ** 3)))
    except Exception:
        pass
    return total_cpu, total_ram_gb


def get_vm_id(item):
    if "id" in item:
        return item["id"]
    if "id_slug" in item:
        return f"{item['family']}_{item['id_slug']}"
    if item["family"] == "custom":
        slug = re.sub(r"[^a-zA-Z0-9_-]", "_", item["name"].lower())
        return f"custom_{slug}"
    return f"{item['family']}_{item['version']}"


def get_container_name(item):
    return f"zerovm-{get_vm_id(item)}"


def find_install_media(storage_dir):
    try:
        files = os.listdir(storage_dir)
    except OSError:
        return []
    paths = [os.path.join(storage_dir, f) for f in files if f.lower().endswith((".iso", ".dmg", ".recovery"))]
    return [p for p in paths if os.path.isfile(p)]


def is_container_running(docker, name):
    res = subprocess.run(docker + ["inspect", "-f", "{{.State.Running}}", name], capture_output=True, text=True)
    return res.returncode == 0 and res.stdout.strip() == "true"


def get_published_port(docker, name, internal_port):
    res = subprocess.run(docker + ["port", name, f"{internal_port}/tcp"], capture_output=True, text=True)
    if res.returncode != 0 or not res.stdout.strip():
        return None
    port = res.stdout.strip().splitlines()[0].rsplit(":", 1)[-1]
    return int(port) if port.isdigit() else None


def read_registry_file(path):
    """Bozuk kayıt dosyasını üzerine yazmadan önce yedekler."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError(tr('kayıt bir sözlük değil'))
        return data
    except ValueError as e:
        backup = f"{path}.bozuk-{time.time_ns()}"
        os.replace(path, backup)
        print(tr('[!] Kayıt dosyası bozuk ({}). Yedeklendi: {}').format(e, backup))
        return {}


_MIGRATED = []


def move_into(src, dst):
    """src içindekileri dst altına taşır; aynı adlı olanlara dokunmaz."""
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        target = os.path.join(dst, name)
        if os.path.lexists(target):
            print(tr('[!] Taşınmadı (hedefte aynı ad var): {}').format(os.path.join(src, name)))
            continue
        shutil.move(os.path.join(src, name), target)
    try:
        os.rmdir(src)
    except OSError:
        pass


def migrate_old_layout():
    """Eski dağınık klasörleri (zerovm_storage, zerovm_shared...) tek ZeroVM klasörüne taşır."""
    if _MIGRATED:
        return
    _MIGRATED.append(True)
    dirs = [(o, n) for o, n in OLD_DIRS if os.path.isdir(o) and os.path.abspath(o) != os.path.abspath(n)]
    files = [(o, n) for o, n in OLD_FILES if os.path.isfile(o)]
    if not dirs and not files:
        return
    print(tr('[*] Eski dosya düzeni tek klasöre taşınıyor: {}').format(HOME_DIR))
    for old, new in dirs:
        try:
            move_into(old, new)
        except OSError as e:
            print(tr('[!] Taşınamadı ({}): {}').format(old, e))
    for old, new in files:
        try:
            os.makedirs(os.path.dirname(new), exist_ok=True)
            if not os.path.exists(new):
                shutil.move(old, new)
        except OSError as e:
            print(tr('[!] Taşınamadı ({}): {}').format(old, e))
    if os.path.exists(REGISTRY_FILE):
        reg = read_registry_file(REGISTRY_FILE)
        fixed = {}
        for vm_id, path in reg.items():
            for old, new in OLD_DIRS:
                if path == old or path.startswith(old + os.sep):
                    path = new + path[len(old):]
                    break
            fixed[vm_id] = path
        if fixed != reg:
            save_registry(fixed)
    print(tr('[+] Taşıma tamamlandı.'))


def load_registry():
    migrate_old_layout()
    reg = read_registry_file(REGISTRY_FILE) if os.path.exists(REGISTRY_FILE) else {}
    before = dict(reg)
    for item in OS_CATALOG.values():
        vm_id = get_vm_id(item)
        check_dir = os.path.join(DEFAULT_STORAGE_ROOT, vm_id)
        if vm_id not in reg and os.path.isdir(check_dir) and any(f != "config.json" for f in os.listdir(check_dir)):
            reg[vm_id] = check_dir
    if reg != before:  # değişmediyse yazma: kaldırdıktan sonra boş kayıt dosyası geri gelmesin
        save_registry(reg)
    return reg


def save_registry(reg):
    os.makedirs(os.path.dirname(REGISTRY_FILE), exist_ok=True)
    # Önce geçici dosyaya yaz, sonra tek adımda değiştir: yarım kayıt kalmaz.
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(REGISTRY_FILE), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(reg, f, indent=4)
        os.replace(tmp, REGISTRY_FILE)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def get_dir_size_gb(path):
    total = 0
    if not os.path.exists(path):
        return 0.0
    for dirpath, _, filenames in os.walk(path):
        for f in filenames:
            if f == "config.json":
                continue
            fp = os.path.join(dirpath, f)
            if not os.path.islink(fp):
                total += os.path.getsize(fp)
    return round(total / (1024 ** 3), 2)


def get_vm_storage_dir(item):
    reg = load_registry()
    return reg.get(get_vm_id(item))


def is_vm_installed(item):
    v_dir = get_vm_storage_dir(item)
    if not v_dir or not os.path.exists(v_dir):
        return False
    files = [f for f in os.listdir(v_dir) if f != "config.json"]
    return len(files) > 0


def get_default_web_port(family):
    if family == "macos":
        return DEFAULT_PORT
    elif family == "windows":
        return DEFAULT_PORT + 1
    elif family == "linux":
        return DEFAULT_PORT + 2
    elif family == "bsd":
        return DEFAULT_PORT + 3
    elif family == "android":
        return DEFAULT_PORT + 4
    return DEFAULT_PORT + 5


def load_vm_config(item, total_cpu, total_ram, custom_dir=None):
    vm_id = get_vm_id(item)
    v_dir = custom_dir or get_vm_storage_dir(item) or os.path.join(DEFAULT_STORAGE_ROOT, vm_id)
    cfg_path = os.path.join(v_dir, "config.json")
    default_cfg = {
        "ram_gb": max(2 if item["family"] in ["linux", "bsd", "custom"] else 4, min(8, total_ram // 2)),
        "cpu_cores": max(2, min(8, total_cpu // 2)),
        "disk_gb": item["default_disk"],
        "web_port": get_default_web_port(item["family"]),
        "rdp_port": DEFAULT_RDP_PORT,
        "vnc_port": DEFAULT_VNC_PORT if item["family"] == "macos" else DEFAULT_VNC_PORT + 1,
        "storage_dir": v_dir,
        "name": item["name"],
        "family": item["family"],
        "version": item["version"],
        "image": item["image"],
        "hint": item.get("hint", "")
    }
    for k, _, _ in QEMU_HW_FIELDS:
        default_cfg[k] = item.get(k, "")
    default_cfg["qemu_args"] = ""
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            default_cfg.update(saved)
        except Exception:
            pass
    default_cfg["storage_dir"] = v_dir
    return default_cfg


def save_vm_config(item, cfg):
    vm_id = get_vm_id(item)
    v_dir = cfg["storage_dir"]
    os.makedirs(v_dir, exist_ok=True)
    cfg["name"] = item["name"]
    cfg["family"] = item["family"]
    cfg["version"] = item["version"]
    cfg["image"] = item["image"]
    for k in ("hint", "vga", "disk_type", "boot_mode"):
        if k in item and not cfg.get(k):
            cfg[k] = item[k]
    for k, _, _ in QEMU_HW_FIELDS:
        cfg.setdefault(k, "")
    cfg.setdefault("qemu_args", "")
    cfg_path = os.path.join(v_dir, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4)
    reg = load_registry()
    reg[vm_id] = v_dir
    save_registry(reg)


def scan_vms(total_cpu, total_ram):
    installed = []
    reg = load_registry()
    known_ids = set()
    for key, item in OS_CATALOG.items():
        vm_id = get_vm_id(item)
        known_ids.add(vm_id)
        if is_vm_installed(item):
            v_dir = get_vm_storage_dir(item)
            entry = dict(item)
            entry["key"] = key
            entry["path"] = v_dir
            entry["size_gb"] = get_dir_size_gb(v_dir)
            entry["config"] = load_vm_config(item, total_cpu, total_ram, v_dir)
            installed.append(entry)

    for vm_id, v_dir in list(reg.items()):
        if vm_id not in known_ids and os.path.exists(v_dir):
            files = [f for f in os.listdir(v_dir) if f != "config.json"]
            cfg_path = os.path.join(v_dir, "config.json")
            if files and os.path.exists(cfg_path):
                try:
                    with open(cfg_path, "r", encoding="utf-8") as f:
                        saved = json.load(f)
                    entry = {
                        "key": vm_id,
                        "family": saved.get("family", "custom"),
                        "name": saved.get("name", vm_id),
                        "version": saved.get("version", ""),
                        "image": saved.get("image", "qemux/qemu:latest"),
                        "default_disk": saved.get("disk_gb", 32),
                        "hint": saved.get("hint", ""),
                        "path": v_dir,
                        "size_gb": get_dir_size_gb(v_dir),
                        "config": dict(saved, storage_dir=v_dir)
                    }
                    if saved.get("vga"):
                        entry["vga"] = saved["vga"]
                    installed.append(entry)
                except Exception:
                    pass
    return installed


def check_windows_kvm():
    try:
        res = subprocess.run(["wsl", "-d", "docker-desktop", "test", "-e", "/dev/kvm"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res.returncode == 0:
            return True
        chk = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True)
        if "docker-desktop" in (chk.stdout or "").replace("\x00", ""):
            return False
        res2 = subprocess.run(["wsl", "test", "-e", "/dev/kvm"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res2.returncode == 0
    except Exception:
        return False


def find_rdp_bin():
    for candidate in ["xfreerdp3", "xfreerdp", "wlfreerdp", "remmina"]:
        if shutil.which(candidate):
            return candidate
    return None


def wait_for_rdp_ready(rdp_port, timeout=25):
    print(f"[*] Windows RDP servisi (127.0.0.1:{rdp_port}) kontrol ediliyor (Maks {timeout} sn)", end="", flush=True)
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection(("127.0.0.1", rdp_port), timeout=2) as s:
                s.sendall(b"\x03\x00\x00\x13\x0e\xe0\x00\x00\x00\x00\x00\x01\x00\x08\x00\x03\x00\x00\x00")
                resp = s.recv(16)
                if resp and len(resp) >= 4 and resp[0] == 0x03:
                    print(tr(' -> HAZIR!'))
                    time.sleep(2)
                    return True
        except Exception:
            pass
        print(".", end="", flush=True)
        time.sleep(2)
    print(tr(' -> YANIT YOK!'))
    return False


def open_windows_rdp(rdp_port):
    host_os = platform.system().lower()
    if host_os == "linux":
        rdp_bin = find_rdp_bin()
        if not rdp_bin:
            print(tr("[!] Linux sisteminizde 'xfreerdp' veya 'remmina' kurulu değil. Otomatik Web Tarayıcısına geçiliyor..."))
            return False
    elif host_os == "darwin":
        has_ms_rdp = os.path.exists("/Applications/Windows App.app") or os.path.exists("/Applications/Microsoft Remote Desktop.app")
        if not has_ms_rdp and not find_rdp_bin():
            return False
    if not wait_for_rdp_ready(rdp_port, timeout=25):
        print(tr('[!] Bu Windows sürümünde RDP kapalı veya henüz aktif değil. Otomatik Web Tarayıcısına geçiliyor...'))
        return False

    print(tr('\n[+] Şifresiz & Sesli RDP Bağlantısı Açılıyor -> 127.0.0.1:{} (Kullanıcı: Docker)').format(rdp_port))
    if host_os == "windows":
        subprocess.run(
            ["cmdkey", "/generic:TERMSRV/127.0.0.1", "/user:Docker", "/pass:admin"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        subprocess.Popen(["mstsc", f"/v:127.0.0.1:{rdp_port}"])
        return True
    elif host_os == "linux":
        rdp_bin = find_rdp_bin()
        if rdp_bin in ["xfreerdp3", "xfreerdp", "wlfreerdp"]:
            cmd = [
                rdp_bin, f"/v:127.0.0.1:{rdp_port}",
                "/u:Docker", "/p:admin",
                "/sound", "/dynamic-resolution", "+clipboard", "/cert:ignore"
            ]
            proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True)
            time.sleep(2)
            if proc.poll() is not None:
                err = proc.stderr.read().strip() if proc.stderr else ""
                print(tr('[!] {} başlatılamadı ({}). Otomatik Web Tarayıcısına geçiliyor...').format(rdp_bin, err))
                return False
            return True
        elif rdp_bin == "remmina":
            subprocess.Popen(["remmina", "-c", f"rdp://Docker:admin@127.0.0.1:{rdp_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    elif host_os == "darwin":
        if os.path.exists("/Applications/Windows App.app") or os.path.exists("/Applications/Microsoft Remote Desktop.app"):
            subprocess.Popen(["open", f"rdp://full%20address=s:127.0.0.1:{rdp_port}&username=s:Docker"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        rdp_bin = find_rdp_bin()
        if rdp_bin:
            subprocess.Popen([rdp_bin, f"/v:127.0.0.1:{rdp_port}", "/u:Docker", "/p:admin",
                              "/sound", "/dynamic-resolution", "+clipboard", "/cert:ignore"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    return False


def open_local_vnc(vnc_port, os_name):
    host_os = platform.system().lower()
    print(tr('\n[+] {} Yerel VNC Bağlantısı -> 127.0.0.1:{}').format(os_name, vnc_port))
    if host_os == "darwin":
        subprocess.Popen(["open", f"vnc://127.0.0.1:{vnc_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    if host_os == "linux":
        if shutil.which("remmina"):
            subprocess.Popen(["remmina", "-c", f"vnc://127.0.0.1:{vnc_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        elif shutil.which("vncviewer"):
            subprocess.Popen(["vncviewer", f"127.0.0.1:{vnc_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    print(tr('[i] Yerel VNC istemcisi bulunamadı. Otomatik Web Tarayıcısına geçiliyor...'))
    return False


def port_is_free(port):
    with socket.socket() as s:
        if os.name != "nt":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def free_port(start, taken):
    for port in range(start, 65536):
        if port not in taken and port_is_free(port):
            return port
    raise RuntimeError(tr('{} ve sonrasında boş port bulunamadı.').format(start))


def assign_free_ports(cfg, installed):
    """Yeni kurulum için diğer sistemlerin kullanmadığı portları seçer."""
    keys = ("web_port", "rdp_port", "vnc_port")
    taken = {vm["config"].get(k) for vm in installed for k in keys}
    for key in keys:
        cfg[key] = free_port(cfg[key], taken)
        taken.add(cfg[key])
    return cfg


def is_name_taken(item):
    """Aynı kimliğe sahip, diski olan bir sistem var mı?"""
    vm_id = get_vm_id(item)
    for v_dir in (get_vm_storage_dir(item), os.path.join(DEFAULT_STORAGE_ROOT, vm_id)):
        if v_dir and os.path.isdir(v_dir) and any(f != "config.json" for f in os.listdir(v_dir)):
            return True
    return False


# ---------------- Güç, dosya, yedek ve araçlar ----------------

KNOWN_IMAGES = ("dockurr/macos:latest", "dockurr/windows:latest", "qemux/qemu:latest")


def is_ios_vm(vm):
    return vm.get("family") == "ios"


def _win_to_wsl_path(path):
    p = os.path.abspath(path).replace("\\", "/")
    if len(p) >= 2 and p[1] == ":":
        return f"/mnt/{p[0].lower()}{p[2:]}"
    return p


def find_wsl_distro():
    if os.name != "nt" or not shutil.which("wsl"):
        return ""
    try:
        res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True, timeout=10)
        raw = (res.stdout or "").replace("\x00", "")
        distros = [line.strip() for line in raw.splitlines() if line.strip() and "docker-desktop" not in line.lower()]
        for d in distros:
            if "ubuntu" in d.lower():
                return d
        return distros[0] if distros else ""
    except Exception:
        return ""


def find_wsl_kvm_distro():
    if os.name != "nt" or not shutil.which("wsl"):
        return ""
    try:
        res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True, timeout=10)
        raw = (res.stdout or "").replace("\x00", "")
        distros = [line.strip() for line in raw.splitlines() if line.strip() and "docker-desktop" not in line.lower()]
        for d in distros:
            chk = subprocess.run(["wsl", "-d", d, "test", "-e", "/dev/kvm"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if chk.returncode == 0:
                return d
    except Exception:
        pass
    return ""


def is_wsl_qemu_vm(vm):
    if os.name != "nt" or not vm:
        return False
    v_dir = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    if v_dir and os.path.isfile(os.path.join(v_dir, "qemu.pid")):
        return True
    if vm.get("family") == "android" and bool(find_wsl_kvm_distro()):
        return True
    return False


def wsl_qemu_state(vm):
    v_dir = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    pid_file = os.path.join(v_dir, "qemu.pid")
    if not os.path.isfile(pid_file):
        return ""
    distro = vm.get("config", {}).get("wsl_distro") or find_wsl_kvm_distro()
    if not distro:
        return ""
    try:
        with open(pid_file, "r", encoding="utf-8") as f:
            pid = f.read().strip()
        if pid.isdigit():
            res = subprocess.run(["wsl", "-d", distro, "-u", "root", "kill", "-0", pid],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if res.returncode == 0:
                return "running"
    except Exception:
        pass
    for fn in ("qemu.pid", "ws.pid"):
        p = os.path.join(v_dir, fn)
        if os.path.isfile(p):
            try:
                os.remove(p)
            except OSError:
                pass
    return ""


def ensure_wsl_qemu(distro):
    chk = subprocess.run(
        ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c",
         "command -v qemu-system-x86_64 >/dev/null && command -v qemu-img >/dev/null && command -v websockify >/dev/null && test -d /usr/share/novnc"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15
    )
    if chk.returncode == 0:
        return True
    print(tr('[*] WSL2 içine QEMU / noVNC paketleri kuruluyor (ilk seferde bir kez)...'))
    return stream([
        "wsl", "-d", distro, "-u", "root", "--", "bash", "-c",
        "DEBIAN_FRONTEND=noninteractive apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq qemu-system-x86 qemu-utils ovmf novnc websockify"
    ]) == 0


def get_ios_backend(vm):
    return vm.get("image") or vm.get("config", {}).get("image") or "vphone"


def _ios_pid_path(vm):
    v_dir = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    return os.path.join(v_dir, "vm.pid")


def _pid_alive(pid):
    if not pid or pid <= 0:
        return False
    if os.name == "nt":
        try:
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(h)
            return bool(ok and code.value == STILL_ACTIVE)
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def ios_vm_state(vm):
    pid_file = _ios_pid_path(vm)
    if os.path.isfile(pid_file):
        try:
            with open(pid_file, "r", encoding="utf-8") as f:
                pid = int(f.read().strip())
            if _pid_alive(pid):
                return "running"
        except (OSError, ValueError):
            pass
        try:
            os.remove(pid_file)
        except OSError:
            pass
    return ""


def vm_state(docker, vm):
    if native_vm_state(vm) == "running":
        return "running"
    if is_ios_vm(vm):
        return ios_vm_state(vm)
    if is_wsl_qemu_vm(vm):
        return wsl_qemu_state(vm)
    return container_state(docker, get_container_name(vm))


_SSL_CTX = []


def _export_macos_keychain_certs():
    pem = os.path.join(HOME_DIR, ".macos_certs.pem")
    os.makedirs(HOME_DIR, exist_ok=True)
    res = subprocess.run(
        ["security", "find-certificate", "-a", "-p",
         "/System/Library/Keychains/SystemRootCertificates.keychain",
         "/Library/Keychains/System.keychain"],
        capture_output=True, text=True, timeout=15
    )
    if res.returncode == 0 and "BEGIN CERTIFICATE" in res.stdout:
        with open(pem, "w", encoding="utf-8") as f:
            f.write(res.stdout)
        return ssl.create_default_context(cafile=pem)
    return None


def _get_ssl_context():
    if _SSL_CTX:
        return _SSL_CTX[0]
    ctx = None
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        pass
    if ctx is None and sys.platform == "darwin":
        for ca in ("/etc/ssl/cert.pem", "/opt/homebrew/etc/openssl@3/cert.pem", "/usr/local/etc/openssl/cert.pem"):
            if os.path.isfile(ca):
                try:
                    ctx = ssl.create_default_context(cafile=ca)
                    break
                except Exception:
                    ctx = None
        if ctx is None:
            try:
                ctx = _export_macos_keychain_certs()
            except Exception:
                ctx = None
    if ctx is None:
        ctx = ssl.create_default_context()
    _SSL_CTX.append(ctx)
    return ctx


def _urlopen(req, timeout=20):
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=_get_ssl_context())
    except Exception as e:
        if sys.platform == "darwin" and ("CERTIFICATE_VERIFY_FAILED" in str(e) or isinstance(e, ssl.SSLError)):
            try:
                kc_ctx = _export_macos_keychain_certs()
                if kc_ctx is not None:
                    _SSL_CTX[:] = [kc_ctx]
                    return urllib.request.urlopen(req, timeout=timeout, context=kc_ctx)
            except Exception:
                pass
        raise


def _github_latest_asset(repo, suffix):
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": "ZeroVM"})
    with _urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for asset in data.get("assets", []):
        name = asset.get("name", "")
        if name.endswith(suffix):
            return name, asset.get("browser_download_url", "")
    return "", ""


def _fmt_bar(pct, width=20):
    filled = max(0, min(width, int(width * pct / 100)))
    return "█" * filled + "░" * (width - filled)


def _download_with_curl(url, dest, progress=False, headers=None, check_html=False, label=""):
    curl = shutil.which("curl")
    if not curl:
        return False
    part = dest + ".part"
    cmd = [curl, "-fsSL", "--connect-timeout", "20"]
    for k, v in (headers or {}).items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.extend(["-o", part, url])
    stop_evt = threading.Event()
    if progress:
        PROGRESS.update({"active": True, "label": label or os.path.basename(dest), "pct": 0, "done_mb": 0, "total_mb": 0})
        def _poll():
            while not stop_evt.wait(0.5):
                try:
                    mb = os.path.getsize(part) // (1024 * 1024)
                    PROGRESS.update({"active": True, "done_mb": mb})
                except OSError:
                    pass
        threading.Thread(target=_poll, daemon=True).start()
    try:
        rc = subprocess.run(cmd, check=False).returncode
    finally:
        stop_evt.set()
        if progress:
            PROGRESS["active"] = False
    if rc != 0 or not os.path.isfile(part):
        try:
            if os.path.exists(part):
                os.remove(part)
        except OSError:
            pass
        return False
    if check_html:
        try:
            with open(part, "rb") as f:
                head = f.read(512).lstrip().lower()
            if head.startswith((b"<!doctype", b"<html")):
                os.remove(part)
                raise ValueError(tr('HTML sayfası döndü (doğrudan ISO değil)'))
        except OSError:
            pass
    os.replace(part, dest)
    return True


def _download_file(url, dest, progress=False, headers=None, check_html=False, label="", timeout=120):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req_headers = {"User-Agent": "ZeroVM"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    part = dest + ".part"
    try:
        try:
            r_ctx = _urlopen(req, timeout=timeout)
        except Exception as e:
            if ("CERTIFICATE_VERIFY_FAILED" in str(e) or isinstance(e, ssl.SSLError)) and _download_with_curl(
                url, dest, progress=progress, headers=req_headers, check_html=check_html, label=label
            ):
                return
            raise
        with r_ctx as r, open(part, "wb") as f:
            if check_html and "text/html" in (r.headers.get("Content-Type") or "").lower():
                raise ValueError(tr('HTML sayfası döndü (doğrudan ISO değil)'))
            if not progress:
                shutil.copyfileobj(r, f)
            else:
                total = int(r.headers.get("Content-Length") or 0)
                done, next_log = 0, 25 * 1024 * 1024
                PROGRESS.update({"active": True, "label": label or os.path.basename(dest),
                                 "pct": 0, "done_mb": 0, "total_mb": total // (1024 * 1024)})
                while True:
                    chunk = r.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    done_mb = done // (1024 * 1024)
                    total_mb = total // (1024 * 1024)
                    pct = min(99, int(done * 100 / total)) if total > 0 else 0
                    PROGRESS.update({"active": True, "pct": pct, "done_mb": done_mb, "total_mb": total_mb})
                    if done >= next_log:
                        if total > 0:
                            print(f"[*] [{_fmt_bar(pct)}] {pct:3d}% ({done_mb} / {total_mb} MB)")
                        else:
                            print(tr('[*] İndiriliyor: {} MB').format(done_mb))
                        next_log += 25 * 1024 * 1024
                done_mb = done // (1024 * 1024)
                total_mb = total // (1024 * 1024) if total > 0 else done_mb
                PROGRESS.update({"active": True, "pct": 100, "done_mb": done_mb, "total_mb": total_mb})
                print(f"[*] [{_fmt_bar(100)}] 100% ({done_mb} / {total_mb} MB)")
        os.replace(part, dest)
    except Exception:
        try:
            if os.path.exists(part):
                os.remove(part)
        except OSError:
            pass
        raise
    finally:
        PROGRESS["active"] = False


def find_vphone_cmd():
    if os.name == "nt":
        candidates = [
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "vphone-windows", "vphone.cmd"),
            os.path.join(TOOLS_ROOT, "vphone-windows", "app", "vphone.cmd"),
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return shutil.which("vphone.cmd") or ""
    for c in (os.path.join(TOOLS_ROOT, "vphone-linux"), shutil.which("qemu-vphone") or ""):
        if c and os.path.exists(c):
            return c
    return ""


def install_vphone_windows():
    try:
        name, url = _github_latest_asset("atomsprout/vphone-windows", "-setup.exe")
        if not url:
            print(tr('[!] {} indirilemedi: {}').format("vphone-windows", "release asset not found"))
            return ""
        print(tr('[*] {} indiriliyor: {}').format("vphone-windows", url))
        setup_exe = os.path.join(TOOLS_ROOT, "downloads", name)
        _download_file(url, setup_exe, progress=True, label="vphone-windows")
        subprocess.run([setup_exe, "/SILENT"], check=False)
        cmd = find_vphone_cmd()
        if cmd:
            print(tr('[+] {} kurulumu tamamlandı.').format("vphone-windows"))
        return cmd
    except Exception as e:
        print(tr('[!] {} indirilemedi: {}').format("vphone-windows", e))
        return ""


def find_qemu_ios_exe():
    base = os.path.join(TOOLS_ROOT, "qemu-ios")
    if os.path.isdir(base):
        for root, _, files in os.walk(base):
            for fn in ("iOS-Emulator.exe", "qemu-system-arm.exe", "qemu-system-arm"):
                if fn in files:
                    return os.path.join(root, fn)
    return shutil.which("qemu-system-arm") or ""


def install_qemu_ios():
    try:
        name, url = _github_latest_asset("mada-02/iOS-Emulator", ".zip")
        if not url:
            print(tr('[!] {} indirilemedi: {}').format("qemu-ios", "release asset not found"))
            return ""
        print(tr('[*] {} indiriliyor: {}').format("qemu-ios", url))
        zip_path = os.path.join(TOOLS_ROOT, "downloads", name)
        _download_file(url, zip_path, progress=True, label="qemu-ios")
        dest = os.path.join(TOOLS_ROOT, "qemu-ios")
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(dest)
        exe = find_qemu_ios_exe()
        if exe:
            print(tr('[+] {} kurulumu tamamlandı.').format("qemu-ios"))
        return exe
    except Exception as e:
        print(tr('[!] {} indirilemedi: {}').format("qemu-ios", e))
        return ""


def container_state(docker, name):
    """running, paused, exited ... ; konteyner yoksa boş metin."""
    try:
        res = subprocess.run(docker + ["inspect", "-f", "{{.State.Status}}", name], capture_output=True, text=True)
    except OSError:
        return ""
    return res.stdout.strip() if res.returncode == 0 else ""


def power_action(docker, vm, action):
    """action: stop, kill, pause, unpause"""
    messages = {"stop": tr('güvenli şekilde kapatılıyor (2 dakikaya kadar sürebilir)'), "kill": tr('zorla kapatılıyor'),
                "pause": tr('duraklatılıyor'), "unpause": tr('devam ettiriliyor')}
    if native_backend(vm, docker) == "native":
        print(f"[*] {vm['name']} {messages[action]}...")
        ok = native_power_action(vm, action)
        print("[+] Tamam." if ok else "[!] İşlem başarısız.")
        return ok
    if is_wsl_qemu_vm(vm):
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme WSL2 KVM VM için desteklenmiyor.'))
            return False
        print(f"[*] {vm['name']} {messages[action]}...")
        distro = vm.get("config", {}).get("wsl_distro") or find_wsl_kvm_distro()
        sig = "-9" if action == "kill" else "-15"
        if distro:
            for fn in ("qemu.pid", "ws.pid", "wsl.pid"):
                pf = os.path.join(vm["path"], fn)
                if os.path.isfile(pf):
                    try:
                        with open(pf, "r", encoding="utf-8") as f:
                            pid = f.read().strip()
                        if pid.isdigit():
                            subprocess.run(["wsl", "-d", distro, "-u", "root", "kill", sig, pid],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except Exception:
                        pass
                    try:
                        os.remove(pf)
                    except OSError:
                        pass
        print("[+] Tamam.")
        return True
    if is_ios_vm(vm):
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme yerel iOS VM için desteklenmiyor.'))
            return False
        print(f"[*] {vm['name']} {messages[action]}...")
        backend = get_ios_backend(vm)
        pid_file = _ios_pid_path(vm)
        pid = 0
        if os.path.isfile(pid_file):
            try:
                with open(pid_file, "r", encoding="utf-8") as f:
                    pid = int(f.read().strip())
            except (OSError, ValueError):
                pid = 0
        if action == "stop" and backend == "vphone" and os.name == "nt":
            vcmd = find_vphone_cmd()
            if vcmd:
                subprocess.run(["cmd", "/c", vcmd, "-Stop"], capture_output=True, text=True)
        if pid and _pid_alive(pid):
            if os.name == "nt":
                args = ["taskkill", "/T", "/PID", str(pid)]
                if action == "kill":
                    args.insert(1, "/F")
                subprocess.run(args, capture_output=True, text=True)
            else:
                import signal
                os.kill(pid, signal.SIGKILL if action == "kill" else signal.SIGTERM)
        if os.path.isfile(pid_file):
            try:
                os.remove(pid_file)
            except OSError:
                pass
        print("[+] Tamam.")
        return True
    if is_wsl_qemu_vm(vm):
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme WSL2 KVM VM için desteklenmiyor.'))
            return False
        print(f"[*] {vm['name']} {messages[action]}...")
        distro = vm.get("config", {}).get("wsl_distro") or find_wsl_kvm_distro()
        sig = "-9" if action == "kill" else "-15"
        if distro:
            for fn in ("qemu.pid", "ws.pid", "wsl.pid"):
                pf = os.path.join(vm["path"], fn)
                if os.path.isfile(pf):
                    try:
                        with open(pf, "r", encoding="utf-8") as f:
                            pid = f.read().strip()
                        if pid.isdigit():
                            subprocess.run(["wsl", "-d", distro, "-u", "root", "kill", sig, pid],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except Exception:
                        pass
                    try:
                        os.remove(pf)
                    except OSError:
                        pass
        print("[+] Tamam.")
        return True
    print(f"[*] {vm['name']} {messages[action]}...")
    res = subprocess.run(docker + [action, get_container_name(vm)], capture_output=True, text=True)
    print("[+] Tamam." if res.returncode == 0 else f"[!] {res.stderr.strip()}")
    return res.returncode == 0


def restart_vm(docker, kvm, vm):
    """Kapatıp yeniden oluşturur; değişen ayarlar da uygulanır."""
    if native_backend(vm, docker) == "native":
        native_power_action(vm, "stop")
        launch_native_vm(vm, vm["config"], "1")
        return
    state = vm_state(docker, vm)
    if state == "paused":
        power_action(docker, vm, "unpause")
    if state in ("running", "paused", "restarting") and not power_action(docker, vm, "stop"):
        return
    launch_container(kvm, vm, vm["config"], capture_errors=True)


def get_shared_dir(vm):
    path = os.path.join(SHARED_ROOT, get_vm_id(vm))
    os.makedirs(path, exist_ok=True)
    return path


def unique_path(folder, name):
    """Var olan dosyanın üzerine yazmamak için 'ad (1)' biçiminde yeni yol üretir."""
    stem, ext = os.path.splitext(name)
    path, n = os.path.join(folder, name), 1
    while os.path.lexists(path):
        path = os.path.join(folder, f"{stem} ({n}){ext}")
        n += 1
    return path


def skip_links(folder, names):
    return [n for n in names if os.path.islink(os.path.join(folder, n))]


def copy_items(paths, folder):
    for src in paths:
        src = os.path.abspath(src)
        if os.path.islink(src) or not os.path.exists(src):
            print(tr('[!] Atlandı (bulunamadı veya kısayol): {}').format(src))
            continue
        dest = unique_path(folder, os.path.basename(src))
        if os.path.isdir(src):
            if os.path.commonpath([src, os.path.abspath(folder)]) == src:
                print(tr('[!] Atlandı (hedefi içeriyor): {}').format(src))
                continue
            shutil.copytree(src, dest, ignore=skip_links)
        else:
            shutil.copy2(src, dest)
        print(tr('[+] Kopyalandı: {}').format(dest))


def shared_help(vm):
    family = vm["family"]
    if family == "windows":
        how = tr("Windows içinde Dosya Gezgini'ne \\\\host.lan\\Data yazın.")
    elif family == "macos":
        how = tr("macOS Terminal'de 'sudo -S mount_9p shared' çalıştırın, sonra Finder > Git > Bilgisayar.")
    elif family == "bsd":
        how = tr('BSD sistemlerde paylaşımlı klasör bu programda desteklenmiyor.')
    elif family == "android":
        how = tr('Android root terminalinde: su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"')
    else:
        how = tr('Linux içinde: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared')
    return (tr('Bilgisayarınızdaki klasör: {}\n{}\nSistem bu özellikten önce başlatıldıysa bir kez yeniden başlatın.').format(get_shared_dir(vm), how))


def open_folder(path):
    print(tr('[i] Klasör: {}').format(path))
    try:
        if os.name == "nt":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print(tr('[!] Klasör açılamadı: {}').format(e))


def backup_vm(docker, vm, dest):
    if container_state(docker, get_container_name(vm)) in ("running", "paused", "restarting"):
        print(tr('[!] Yedek almadan önce sistemi kapatın.'))
        return False
    src, dest = os.path.abspath(vm["path"]), os.path.abspath(dest)
    if os.path.commonpath([src, dest]) == src:
        print(tr('[!] Yedek, sistemin kendi klasörüne kaydedilemez.'))
        return False
    print(tr('[*] Yedek alınıyor ({} GB, zaman alabilir): {}').format(vm['size_gb'], dest))
    part = dest + ".part"
    try:
        with tarfile.open(part, "w") as tar:
            tar.add(src, arcname=get_vm_id(vm))
        os.replace(part, dest)
    finally:
        if os.path.exists(part):
            os.remove(part)
    print(tr('[+] Yedek hazır.'))
    return True


def restore_vm(archive):
    os.makedirs(DEFAULT_STORAGE_ROOT, exist_ok=True)
    with tarfile.open(archive) as tar:
        members = tar.getmembers()
        tops = {m.name.split("/")[0] for m in members}
        vm_id = tops.pop() if len(tops) == 1 else ""
        safe = re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", vm_id) and all(
            (m.isfile() or m.isdir()) and ".." not in m.name.split("/") for m in members)
        if not safe:
            print(tr('[!] Bu dosya geçerli bir ZeroVM yedeği değil.'))
            return False
        target = os.path.join(DEFAULT_STORAGE_ROOT, vm_id)
        reg = load_registry()
        if os.path.exists(target) or os.path.exists(reg.get(vm_id, target)):
            print(tr('[!] Bu sistem zaten mevcut. Geri yüklemek için önce silin.'))
            return False
        print(tr('[*] Yedek açılıyor, bu işlem zaman alabilir...'))
        with tempfile.TemporaryDirectory(dir=DEFAULT_STORAGE_ROOT) as tmp:
            if hasattr(tarfile, "data_filter"):
                tar.extractall(tmp, filter="data")
            else:
                tar.extractall(tmp)
            extracted = os.path.join(tmp, vm_id)
            cfg_path = os.path.join(extracted, "config.json")
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if cfg["image"] not in KNOWN_IMAGES:
                    raise ValueError(tr('tanınmayan Docker imajı'))
            except (OSError, ValueError, KeyError, TypeError) as e:
                print(tr('[!] Yedekteki ayar dosyası kullanılamıyor: {}').format(e))
                return False
            cfg["storage_dir"] = target
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=4)
            os.rename(extracted, target)
    reg[vm_id] = target
    save_registry(reg)
    print(tr('[+] Geri yüklendi: {}').format(cfg.get('name', vm_id)))
    return True


def show_logs(docker, vm):
    if native_vm_state(vm) == "running":
        native_logs(vm)
        return
    if is_ios_vm(vm):
        chunks = []
        for log_name in ("qemu.err.log", "serial.log"):
            p = os.path.join(vm["path"], log_name)
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8", errors="replace") as f:
                        tail = f.readlines()[-60:]
                    if tail:
                        chunks.append(f"--- {log_name} ---\n" + "".join(tail).strip())
                except OSError:
                    pass
        print("\n\n".join(chunks) or tr('(günlük boş)'))
        return
    if is_wsl_qemu_vm(vm):
        p = os.path.join(vm["path"], "qemu.log")
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    print("".join(f.readlines()[-60:]).strip() or tr('(günlük boş)'))
                return
            except OSError:
                pass
        print(tr('(günlük boş)'))
        return
    res = subprocess.run(docker + ["logs", "--tail", "60", get_container_name(vm)],
                         capture_output=True, text=True, errors="replace")
    print((res.stdout + res.stderr).strip() or tr('(günlük boş)'))


def show_stats(docker):
    lines = [line for line in (native_stats_line(vm) for vm in get_installed_vms(*get_host_specs())) if line]
    res = subprocess.run(docker + ["stats", "--no-stream", "--format",
                                   "{{.Name}} | CPU {{.CPUPerc}} | RAM {{.MemUsage}}"], capture_output=True, text=True)
    lines += [line for line in res.stdout.splitlines() if line.startswith("zerovm-")]
    print("\n".join(lines) or tr('[i] Çalışan ZeroVM sistemi yok.'))


def vm_info(docker, vm):
    c = vm["config"]
    state = vm_state(docker, vm) or tr('kapalı')
    hw_line = format_qemu_hw_summary(c, vm)
    return (tr('{} ({})\nDurum: {}\nDonanım: {} GB RAM, {} CPU, {} GB disk\n{}: {}\nPortlar: web {}, RDP {}, VNC {}\nKullanılan alan: {} GB\nDizin: {}\n{}').format(vm['name'], get_family_label(vm['family']), state, c['ram_gb'], c['cpu_cores'], c['disk_gb'], tr('QEMU Donanım'), hw_line, c['web_port'], c.get('rdp_port'), c.get('vnc_port'), vm['size_gb'], vm['path'], tr(vm.get('hint') or ''))).strip()


def open_web(docker, vm):
    if native_vm_state(vm) == "running":
        webbrowser.open(f"http://127.0.0.1:{vm['config']['web_port']}/vnc.html?autoconnect=1&resize=scale")
        return
    if is_ios_vm(vm):
        print(tr('[i] iOS sanal makineleri tarayıcı yerine yerel GPU penceresinde (Vulkan/OpenGL) açılır.'))
        return
    if is_wsl_qemu_vm(vm):
        if wsl_qemu_state(vm) != "running":
            print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
            return
        webbrowser.open(f"http://127.0.0.1:{vm['config']['web_port']}/vnc.html?autoconnect=1&resize=scale")
        return
    name = get_container_name(vm)
    if container_state(docker, name) != "running":
        print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
        return
    port = get_published_port(docker, name, 8006) or vm["config"]["web_port"]
    webbrowser.open(f"http://127.0.0.1:{port}")


def update_image(docker, image):
    if image in ("vphone", "qemu-ios"):
        print(tr('[i] İmaj güncellemesi yalnızca Docker tabanlı sistemler içindir.'))
        return
    print(tr('[*] İmaj güncelleniyor: {}').format(image))
    proc = subprocess.Popen(docker + ["pull", image], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace")
    for line in proc.stdout:
        print(line, end="")
    print(tr('[+] Güncel. Yeniden başlatınca kullanılır.') if proc.wait() == 0 else tr('[!] Güncellenemedi.'))


def wait_for_web(docker, name, url, timeout=120):
    """Port açık olmasına değil, sunucunun gerçekten HTTP yanıtı vermesine bakar."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.time() + timeout
    while time.time() < end:
        try:
            opener.open(url, timeout=3).close()
            return True
        except urllib.error.HTTPError:
            return True
        except (OSError, http.client.HTTPException):
            pass
        if container_state(docker, name) in ("exited", "dead"):
            return False
        print(".", end="", flush=True)
        time.sleep(2)
    return False


# ---------------- Anlık görüntü, klon ve ek ayarlar ----------------

def get_installed_vms(total_cpu, total_ram):
    vms = scan_vms(total_cpu, total_ram)
    for vm in vms:
        if vm["key"] not in OS_CATALOG:
            vm["id"] = vm["key"]  # klon ve özel sistemlerin kimliği ada bağlı değil
        vm["name"] = vm["config"].get("label") or vm["name"]
    return vms


def is_off(docker, vm):
    if vm_state(docker, vm) in ("running", "paused", "restarting"):
        print(tr('[!] Bu işlem için önce sistemi kapatın.'))
        return False
    return True


def clean_name(name):
    return re.sub(r"[^\w .-]", "_", name).strip(" .")


def list_snapshots(vm):
    folder = os.path.join(SNAPSHOT_ROOT, get_vm_id(vm))
    return sorted(n for n in os.listdir(folder) if not n.endswith(".tmp")) if os.path.isdir(folder) else []


def take_snapshot(docker, vm, name):
    name = clean_name(name)
    dest = os.path.join(SNAPSHOT_ROOT, get_vm_id(vm), name)
    if not name or not is_off(docker, vm):
        return
    if os.path.exists(dest):
        print(tr('[!] Bu adda bir anlık görüntü var.'))
        return
    print(tr('[*] Anlık görüntü alınıyor ({} GB)...').format(vm['size_gb']))
    try:
        shutil.copytree(vm["path"], dest + ".tmp")
        os.rename(dest + ".tmp", dest)
    finally:
        shutil.rmtree(dest + ".tmp", ignore_errors=True)
    print(tr('[+] Alındı: {}').format(name))


def restore_snapshot(docker, vm, name):
    if name not in list_snapshots(vm) or not is_off(docker, vm):
        return
    path, src = vm["path"], os.path.join(SNAPSHOT_ROOT, get_vm_id(vm), name)
    new, old = path + ".yeni", path + ".eski"
    print(tr("[*] '{}' durumuna dönülüyor...").format(name))
    try:
        shutil.copytree(src, new)
        os.rename(path, old)
        os.rename(new, path)
    finally:
        shutil.rmtree(new, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    print(tr('[+] Geri dönüldü.'))


def delete_snapshot(vm, name):
    if name in list_snapshots(vm):
        shutil.rmtree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm), name))
        print(tr('[+] Anlık görüntü silindi: {}').format(name))


def clone_vm(docker, vm, label):
    label = label.strip()
    if not label or not is_off(docker, vm):
        return
    n = 1
    while os.path.exists(os.path.join(DEFAULT_STORAGE_ROOT, f"{get_vm_id(vm)}_klon{n}")):
        n += 1
    new_id = f"{get_vm_id(vm)}_klon{n}"
    target = os.path.join(DEFAULT_STORAGE_ROOT, new_id)
    print(tr('[*] Klonlanıyor ({} GB)...').format(vm['size_gb']))
    try:
        shutil.copytree(vm["path"], target)
        cfg = dict(vm["config"], label=label, storage_dir=target)
        cfg.update({k: vm[k] for k in ("family", "version", "image")})
        cfg.setdefault("name", label)
        total_cpu, total_ram = get_host_specs()
        assign_free_ports(cfg, get_installed_vms(total_cpu, total_ram))
        cfg["extra_ports"] = ""
        with open(os.path.join(target, "config.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    reg = load_registry()
    reg[new_id] = target
    save_registry(reg)
    print(tr('[+] Klon hazır: {}').format(label))


def parse_ports(text):
    """'2222:22, 8080:80' -> [(2222, 22), (8080, 80)]"""
    pairs = []
    for part in filter(None, (p.strip() for p in text.split(","))):
        match = re.fullmatch(r"(\d+):(\d+)", part)
        if not match or not all(0 < int(x) < 65536 for x in match.groups()):
            raise ValueError(tr('Geçersiz port yönlendirme: {} (örnek: 2222:22)').format(part))
        pairs.append((int(match[1]), int(match[2])))
    return pairs


def update_settings(vm, changes):
    """Kurulu sistemin ayarlarını doğrulayıp kaydeder."""
    total_cpu, total_ram = get_host_specs()
    cfg = dict(vm["config"], **changes)
    # Varsayılanlar küçük bilgisayarlarda sınırı aşabilir; mevcut değer her zaman geçerlidir.
    total_ram = max(total_ram, int(vm["config"]["ram_gb"]))
    total_cpu = max(total_cpu, int(vm["config"]["cpu_cores"]))
    if not 1 <= int(cfg["ram_gb"]) <= total_ram or not 1 <= int(cfg["cpu_cores"]) <= total_cpu:
        raise ValueError(tr('RAM en fazla {} GB, CPU en fazla {} olabilir.').format(total_ram, total_cpu))
    if not int(vm["config"]["disk_gb"]) <= int(cfg["disk_gb"]) <= 2048:
        raise ValueError(tr('Disk yalnızca büyütülebilir (en fazla 2048 GB).'))
    if not all(1024 <= int(cfg[k]) <= 65535 for k in ("web_port", "rdp_port", "vnc_port")):
        raise ValueError(tr('Portlar 1024-65535 arasında olmalı.'))
    parse_ports(cfg.get("extra_ports", ""))
    for key in ("ram_gb", "cpu_cores", "disk_gb", "web_port", "rdp_port", "vnc_port"):
        cfg[key] = int(cfg[key])
    for key, _, _ in QEMU_HW_FIELDS:
        if key in cfg:
            cfg[key] = normalize_qemu_hw_value(key, cfg[key])
    if "qemu_args" in cfg:
        cfg["qemu_args"] = str(cfg.get("qemu_args") or "").strip()
    vm["name"] = cfg.get("label") or vm["name"]
    vm["config"] = cfg
    save_vm_config(vm, cfg)


def launch_ios_vm(item, cfg, safe_mode=False):
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    save_vm_config(item, cfg)
    backend = get_ios_backend(item)

    print("\n==================================================")
    print(tr('  ZeroVM Başlatıyor : {} ({})').format(item['name'], get_family_label(item['family'])))
    print(tr('  Dizin             : {}').format(storage_dir))
    print(tr('  Donanım           : {} GB RAM | {} CPU | {} GB Disk').format(cfg['ram_gb'], cfg['cpu_cores'], cfg['disk_gb']))
    print(tr('  Backend           : {} (Yerel GPU/QEMU Penceresi)').format(backend))
    if safe_mode:
        print(tr('  Güvenli Mod       : {}').format(tr('AÇIK')))
    hint = tr(item.get("hint") or cfg.get("hint", ""))
    if hint:
        print(tr('  Giriş İpucu       : {}').format(hint))
    print("==================================================\n")

    if ios_vm_state({"path": storage_dir, "config": cfg}) == "running":
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))
        return

    if backend == "vphone":
        if os.name == "nt":
            vcmd = find_vphone_cmd() or install_vphone_windows()
            if not vcmd:
                return
            disk_img = os.path.join(storage_dir, "Disk.img")
            if not os.path.isfile(disk_img):
                print(tr('[i] {} içinde Disk.img bulunamadı. Kurulum sihirbazı açılıyor...').format(storage_dir))
                print(tr('[i] Sihirbazda telefonu oluşturduktan (veya .zip içe aktardıktan) sonra ZeroVM üzerinden tekrar Başlatın.'))
                subprocess.Popen(["cmd", "/c", vcmd, "-Gui"], cwd=os.path.dirname(vcmd))
                return
            args = ["cmd", "/c", vcmd, "-VM", storage_dir, "-Smp", str(max(2, int(cfg.get("cpu_cores", 4))))]
            if safe_mode:
                args.append("-Safe")
            proc = subprocess.Popen(args, cwd=os.path.dirname(vcmd))
        else:
            vlinux = find_vphone_cmd()
            if not vlinux:
                vlinux_dir = os.path.join(TOOLS_ROOT, "vphone-linux")
                if shutil.which("git"):
                    os.makedirs(TOOLS_ROOT, exist_ok=True)
                    subprocess.run(["git", "clone", "--depth", "1", "https://github.com/YahiaAngelo/vphone-linux.git", vlinux_dir], check=False)
                vlinux = vlinux_dir if os.path.isdir(vlinux_dir) else ""
            if not vlinux:
                print("[!] vphone-linux not found. See https://github.com/YahiaAngelo/vphone-linux")
                return
            disk_img = os.path.join(storage_dir, "Disk.img")
            if not os.path.isfile(disk_img):
                print(tr('[i] {} içinde Disk.img bulunamadı. Kurulum sihirbazı açılıyor...').format(storage_dir))
                print(f"[i] Run setup in {vlinux} (setup/create-vm.sh) into {storage_dir}")
                return
            run_sh = os.path.join(vlinux, "run.sh")
            proc = subprocess.Popen(["bash", run_sh, storage_dir] if os.path.isfile(run_sh) else ["qemu-vphone", "-M", "vresearch101"], cwd=storage_dir)
    else:
        if os.name == "nt":
            exe = find_qemu_ios_exe() or install_qemu_ios()
            if not exe:
                return
            proc = subprocess.Popen([exe], cwd=storage_dir)
        else:
            exe = find_qemu_ios_exe()
            if not exe:
                print("[!] qemu-system-arm (devos50/qemu-ios) not found in PATH.")
                return
            proc = subprocess.Popen([exe], cwd=storage_dir)

    with open(os.path.join(storage_dir, "vm.pid"), "w", encoding="utf-8") as f:
        f.write(str(proc.pid))
    print(tr('[+] {} yerel pencerede başlatıldı (PID: {}).').format(item['name'], proc.pid))


def is_valid_iso(path):
    """Dosyanın geçerli (HTML sayfası olmayan) bir ISO9660 kalıbı olup olmadığını kontrol eder."""
    try:
        if not os.path.isfile(path) or os.path.getsize(path) < 50 * 1024 * 1024:
            return False
        with open(path, "rb") as f:
            for offset in (0x8001, 0x8801, 0x9001):
                f.seek(offset)
                if f.read(5) == b"CD001":
                    return True
    except OSError:
        pass
    return False


def has_installed_disk(storage_dir):
    """Kurulu sistem içeren büyük (>512 MB) bir sanal disk dosyası var mı?"""
    try:
        for name in os.listdir(storage_dir):
            path = os.path.join(storage_dir, name)
            if name.lower().endswith((".qcow2", ".img", ".raw")) and os.path.isfile(path):
                if os.path.getsize(path) > 512 * 1024 * 1024:
                    return True
    except OSError:
        pass
    return False


def ensure_android_iso(item, storage_dir):
    """Android ISO'yu doğrudan indirip doğrular; SourceForge HTML yönlendirmelerinden kaçınır."""
    for name in sorted(os.listdir(storage_dir)):
        if name.lower().endswith(".iso"):
            candidate = os.path.join(storage_dir, name)
            if is_valid_iso(candidate):
                return candidate

    if has_installed_disk(storage_dir):
        return None

    for name in os.listdir(storage_dir):
        if name == "config.json":
            continue
        path = os.path.join(storage_dir, name)
        if name.lower().endswith((".iso", ".part", ".ver", ".mode", ".rom", ".vars")) or (
            name.lower().endswith((".qcow2", ".img", ".raw")) and os.path.isfile(path) and os.path.getsize(path) < 50 * 1024 * 1024
        ):
            remove_tree(path)

    dest = os.path.join(storage_dir, "android.iso")
    part = dest + ".part"
    urls = [item["version"]] + list(item.get("mirrors", []))
    for url in urls:
        if not url:
            continue
        print(tr('[*] {} ISO indiriliyor: {}').format(item['name'], url))
        try:
            _download_file(
                url, part, progress=True,
                headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"},
                check_html=True, label=item["name"], timeout=30
            )
            if not is_valid_iso(part):
                raise ValueError(tr('Geçersiz veya eksik ISO dosyası'))
            os.replace(part, dest)
            print(tr('[+] ISO hazır: {} ({} MB)').format(dest, os.path.getsize(dest) // (1024 * 1024)))
            return dest
        except Exception as e:
            print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
            if os.path.exists(part):
                os.remove(part)
    return None


def launch_wsl_qemu_vm(item, cfg, conn_choice="1"):
    distro = find_wsl_kvm_distro()
    if not distro:
        return False
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    cfg["wsl_distro"] = distro
    if wsl_qemu_state({"path": storage_dir, "config": cfg}) == "running":
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))
        url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
        if conn_choice == "2" and open_local_vnc(cfg.get("vnc_port", DEFAULT_VNC_PORT), item["name"]):
            return True
        webbrowser.open(url)
        return True

    taken = set()
    cfg.setdefault("vnc_port", DEFAULT_VNC_PORT + 1)
    for key in ("web_port", "vnc_port"):
        port = free_port(cfg[key], taken)
        if port != cfg[key]:
            cfg[key] = port
        taken.add(port)
    save_vm_config(item, cfg)

    iso_path = ensure_android_iso(item, storage_dir) if item["family"] == "android" else None
    if item["family"] == "android" and iso_path is None and not has_installed_disk(storage_dir):
        print(tr('\n[!] Android ISO indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.'))
        return True

    if not ensure_wsl_qemu(distro):
        print("[!] WSL2 QEMU setup failed.")
        return False

    print("\n==================================================")
    print(tr('  ZeroVM Başlatıyor : {} ({})').format(item['name'], get_family_label(item['family'])))
    print(tr('  Dizin             : {}').format(storage_dir))
    print(tr('  Donanım           : {} GB RAM | {} CPU | {} GB Disk').format(cfg['ram_gb'], cfg['cpu_cores'], cfg['disk_gb']))
    print(tr('  Erişim            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}').format(cfg['web_port'], cfg['vnc_port']))
    print(tr('  KVM Hızı          : {}').format(f"AKTİF (WSL2 {distro})"))
    hint = tr(item.get("hint") or cfg.get("hint", ""))
    if hint:
        print(tr('  Giriş İpucu       : {}').format(hint))
    print("==================================================\n")
    print(tr('[*] WSL2 ({}) KVM + QEMU başlatılıyor...').format(distro))

    wsl_dir = _win_to_wsl_path(storage_dir)
    wsl_shared = _win_to_wsl_path(get_shared_dir(item))
    disk_wsl = f"{wsl_dir}/data.qcow2"
    disk_win = os.path.join(storage_dir, "data.qcow2")
    if not os.path.isfile(disk_win):
        subprocess.run(["wsl", "-d", distro, "-u", "root", "qemu-img", "create", "-f", "qcow2", disk_wsl, f"{cfg['disk_gb']}G"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    vnc_disp = max(0, int(cfg["vnc_port"]) - 5900)
    hw_args = build_wsl_qemu_hw_args(cfg, item, disk_wsl, iso_path, wsl_shared)
    qemu_cmd = (
        f"echo $$ > '{wsl_dir}/wsl.pid'; "
        f"websockify --web=/usr/share/novnc {int(cfg['web_port'])} 127.0.0.1:{int(cfg['vnc_port'])} "
        f">'{wsl_dir}/ws.log' 2>&1 & "
        f"WS_PID=$!; echo $WS_PID > '{wsl_dir}/ws.pid'; "
        f"trap 'kill $WS_PID 2>/dev/null; rm -f \"{wsl_dir}/qemu.pid\" \"{wsl_dir}/ws.pid\" \"{wsl_dir}/wsl.pid\"' EXIT; "
        f"qemu-system-x86_64 -enable-kvm {hw_args} "
        f"-vnc 0.0.0.0:{vnc_disp} "
        f"-pidfile '{wsl_dir}/qemu.pid' >'{wsl_dir}/qemu.log' 2>&1"
    )
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    proc = subprocess.Popen(
        ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c", qemu_cmd],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=creationflags
    )

    url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
    print(tr('[*] Sanal makine başlatılıyor ({})').format(url), end="", flush=True)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ready = False
    for _ in range(30):
        if proc.poll() is not None:
            break
        try:
            opener.open(f"http://127.0.0.1:{cfg['web_port']}", timeout=2).close()
            ready = True
            break
        except Exception:
            time.sleep(1)
            print(".", end="", flush=True)
    if ready:
        print(tr(' -> HAZIR!'))
        if conn_choice == "2" and open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
        print(tr('\n[+] Başarılı! {} tarayıcınızda açılıyor: {}').format(item['name'], url))
        webbrowser.open(url)
    else:
        print(tr('\n[!] Web sunucusu zamanında yanıt vermedi. Kontrol için: docker logs {}').format(get_container_name(item)))
    return True



NATIVE_QEMU_PID = "qemu.pid"
NATIVE_WS_PID = "ws.pid"
NATIVE_QMP_SOCK = "qmp.sock"
NATIVE_ARGS_CACHE = "native.args.json"
NATIVE_LOG = "qemu.log"
NATIVE_WS_LOG = "ws.log"


def _native_dir(vm):
    return vm.get("path") or vm.get("config", {}).get("storage_dir", "")


def _native_read_pid(vm, name):
    try:
        with open(os.path.join(_native_dir(vm), name), "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        return pid if _pid_alive(pid) else 0
    except (OSError, ValueError):
        return 0


def _native_clear_pids(vm):
    for fn in (NATIVE_QEMU_PID, NATIVE_WS_PID):
        try:
            os.remove(os.path.join(_native_dir(vm), fn))
        except OSError:
            pass


def native_qemu_path():
    for candidate in (shutil.which("qemu-system-x86_64"),
                      "/opt/homebrew/bin/qemu-system-x86_64",
                      "/usr/local/bin/qemu-system-x86_64"):
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return ""


def native_hvf_available():
    if sys.platform != "darwin" or platform.machine().lower() not in ("x86_64", "amd64"):
        return False
    if not check_macos_hvf():
        return False
    qemu = native_qemu_path()
    if not qemu:
        return False
    try:
        out = subprocess.check_output([qemu, "-accel", "help"], text=True,
                                      stderr=subprocess.DEVNULL, timeout=10)
        return "hvf" in out.lower()
    except Exception:
        return False


def native_websockify_path():
    for candidate in (shutil.which("websockify"),
                      "/opt/homebrew/bin/websockify",
                      "/usr/local/bin/websockify"):
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return ""


def native_novnc_dir():
    for candidate in ("/usr/share/novnc", "/opt/homebrew/share/novnc",
                      "/usr/local/share/novnc", os.path.join(HOME_DIR, "novnc")):
        if os.path.isfile(os.path.join(candidate, "vnc.html")):
            return candidate
    return ""


def native_vm_state(vm):
    if sys.platform != "darwin" or vm.get("family") != "macos":
        return ""
    if _native_read_pid(vm, NATIVE_QEMU_PID):
        return "running"
    _native_clear_pids(vm)
    return ""


def native_args_fingerprint(cfg, item):
    parts = [
        str(cfg.get("ram_gb")), str(cfg.get("cpu_cores")), str(cfg.get("disk_gb")),
        str(cfg.get("machine_type") or item.get("machine_type") or ""),
        str(cfg.get("cpu_type") or item.get("cpu_type") or ""),
        str(cfg.get("vga") or item.get("vga") or ""),
        str(cfg.get("net_type") or item.get("net_type") or ""),
        str(cfg.get("usb_type") or item.get("usb_type") or ""),
        str(cfg.get("audio_type") or item.get("audio_type") or ""),
        str(cfg.get("boot_mode") or item.get("boot_mode") or ""),
        str(cfg.get("disk_type") or item.get("disk_type") or ""),
        str(cfg.get("qemu_args") or ""), str(cfg.get("shared", True)),
        str(item.get("version") or ""), str(cfg.get("storage_dir") or ""),
    ]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def _native_load_args(vm):
    path = os.path.join(_native_dir(vm), NATIVE_ARGS_CACHE)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        args = data.get("args") or []
        return args if isinstance(args, list) and args else None
    except (OSError, ValueError, TypeError):
        return None


def _native_save_args(vm, args, fingerprint):
    path = os.path.join(_native_dir(vm), NATIVE_ARGS_CACHE)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"args": args, "fingerprint": fingerprint}, f, ensure_ascii=False)
    except OSError:
        pass


def _native_args_valid(vm, cfg, item):
    data = None
    try:
        with open(os.path.join(_native_dir(vm), NATIVE_ARGS_CACHE), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, TypeError):
        return False
    return bool(data and data.get("args") and data.get("fingerprint") == native_args_fingerprint(cfg, item))


def _native_extract_args(docker, item, cfg):
    """cfg ve sistem bilgisinden QEMU argümanlarını kurar; varsa Docker konteynerini sarmalayıcıyla çalıştırır."""
    storage = cfg["storage_dir"]
    if not has_installed_disk(storage):
        return None
    tmp = tempfile.mkdtemp(prefix="zerovm-native-")
    try:
        bind_dir = os.path.join(tmp, "bin")
        os.makedirs(bind_dir, exist_ok=True)
        wrapper = os.path.join(bind_dir, "qemu-system-x86_64")
        with open(wrapper, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\n")
            f.write('if [ "$1" = "--version" ]; then echo "QEMU emulator version 9.0.0"; exit 0; fi\n')
            f.write('out=/out/args.bin\n: > "$out"\n')
            f.write('for a in "$@"; do printf \'%s\\0\' "$a" >> "$out"; done\nexit 0\n')
        os.chmod(wrapper, 0o755)
        out_file = os.path.join(tmp, "args.bin")

        cmd = docker + ["run", "--rm", "--entrypoint", "/run/entry.sh",
                        "-v", f"{tmp}:/out:rw",
                        "-v", f"{bind_dir}:/opt/zerovm-bin:ro",
                        "-e", f"RAM_SIZE={cfg['ram_gb']}G",
                        "-e", f"CPU_CORES={cfg['cpu_cores']}",
                        "-e", f"DISK_SIZE={cfg['disk_gb']}G",
                        "-e", "DISK_FMT=qcow2",
                        "-e", f"AUDIO={'N' if cfg.get('audio_type') == 'none' else 'Y'}",
                        "-v", f"{storage}:/storage"]
        if cfg.get("shared", True) and item["family"] != "bsd":
            cmd.extend(["-v", f"{get_shared_dir(item)}:/shared"])
        if item.get("version"):
            if item["family"] in ("macos", "windows"):
                cmd.extend(["-e", f"VERSION={item['version']}"])
            else:
                cmd.extend(["-e", f"BOOT={item['version']}"])
        boot_mode = cfg.get("boot_mode") or item.get("boot_mode") or ""
        if boot_mode:
            cmd.extend(["-e", f"BOOT_MODE={boot_mode}"])
        disk_type = cfg.get("disk_type") or item.get("disk_type", "")
        if disk_type:
            cmd.extend(["-e", f"DISK_TYPE={disk_type}"])
        vga = cfg.get("vga") or item.get("vga") or ""
        if vga:
            cmd.extend(["-e", f"VGA={vga}"])
        extra_qemu_args = build_docker_qemu_args(cfg, item)
        if extra_qemu_args:
            cmd.extend(["-e", f"ARGUMENTS={extra_qemu_args}"])
        container_path = bind_dir + os.pathsep + os.environ.get("PATH", "")
        cmd.extend(["-e", f"PATH={container_path}",
                    "-e", "KVM=N", "-e", "SHUTDOWN=N", "-e", "TIMEOUT=1"])
        cmd.append(item["image"])
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        except subprocess.TimeoutExpired:
            pass
        if not os.path.isfile(out_file):
            return None
        try:
            with open(out_file, "rb") as f:
                raw = f.read()
        except OSError:
            return None
        args = [part.decode("utf-8", "replace") for part in raw.split(b"\0") if part]
        return args or None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _rewrite_native_args(args, cfg, item, storage_dir, shared_dir, vnc_port):
    out = []
    i = 0
    vnc_set = False
    hvf_set = False
    while i < len(args):
        arg = args[i]
        if arg == "-enable-kvm":
            out.extend(["-accel", "hvf"])
            hvf_set = True
            i += 1
            continue
        if arg in ("-daemonize", "-pidfile"):
            i += 2 if arg == "-pidfile" and i + 1 < len(args) else 1
            continue
        if arg in ("-monitor", "-qmp", "-serial", "-chardev"):
            i += 2 if i + 1 < len(args) else 1
            continue
        if arg == "-display":
            i += 2 if i + 1 < len(args) else 1
            continue
        if arg == "-vnc":
            out.extend(["-vnc", f"127.0.0.1:{max(0, int(vnc_port) - 5900)}"])
            vnc_set = True
            i += 2
            continue
        if arg in ("-m", "-smp"):
            if i + 1 < len(args):
                value = args[i + 1]
                if arg == "-m":
                    value = f"{int(cfg['ram_gb'])}G"
                else:
                    value = str(int(cfg["cpu_cores"]))
                out.extend([arg, value])
                i += 2
                continue
        if arg == "-accel" and i + 1 < len(args) and args[i + 1].lower() in ("kvm", "tcg"):
            out.extend(["-accel", "hvf"])
            hvf_set = True
            i += 2
            continue
        mapped = arg.replace("/storage", storage_dir).replace("/shared", shared_dir)
        out.append(mapped)
        i += 1
    if not vnc_set:
        out.extend(["-vnc", f"127.0.0.1:{max(0, int(vnc_port) - 5900)}"])
    if not hvf_set:
        out.extend(["-accel", "hvf"])
    qmp = os.path.join(storage_dir, NATIVE_QMP_SOCK)
    out.extend(["-qmp", f"unix:{qmp},server,nowait",
                "-pidfile", os.path.join(storage_dir, NATIVE_QEMU_PID)])
    return out


def _port_open(port, host="127.0.0.1", timeout=1):
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def _wait_for_port(port, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if _port_open(port):
            return True
        time.sleep(0.5)
    return False


def _native_qmp(vm, command, args=None, timeout=3):
    path = os.path.join(_native_dir(vm), NATIVE_QMP_SOCK)
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect(path)
            f = sock.makefile("rwb")
            f.readline()
            req = {"execute": "qmp_capabilities"}
            f.write((json.dumps(req) + "\n").encode())
            f.readline()
            req = {"execute": command}
            if args:
                req["arguments"] = args
            f.write((json.dumps(req) + "\n").encode())
            return json.loads(f.readline())
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def native_power_action(vm, action):
    if action == "pause":
        return _native_qmp(vm, "stop") is not None
    if action == "unpause":
        return _native_qmp(vm, "cont") is not None
    if action in ("stop", "kill"):
        if action == "stop":
            _native_qmp(vm, "system_powerdown")
            end = time.time() + 30
            while time.time() < end and _native_read_pid(vm, NATIVE_QEMU_PID):
                time.sleep(1)
        pid = _native_read_pid(vm, NATIVE_QEMU_PID)
        if pid:
            try:
                os.kill(pid, signal.SIGKILL if action == "kill" else signal.SIGTERM)
            except OSError:
                pass
            end = time.time() + 5
            while time.time() < end and _native_read_pid(vm, NATIVE_QEMU_PID):
                time.sleep(0.5)
        _native_clear_pids(vm)
        return True
    return False


def native_logs(vm, lines=80):
    path = os.path.join(_native_dir(vm), NATIVE_LOG)
    if not os.path.isfile(path):
        print(tr('(günlük boş)'))
        return
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            tail = "".join(f.readlines()[-lines:]).strip()
        print(tail or tr('(günlük boş)'))
    except OSError:
        print(tr('(günlük boş)'))


def native_stats_line(vm):
    pid = _native_read_pid(vm, NATIVE_QEMU_PID)
    if not pid:
        return ""
    try:
        res = subprocess.run(["ps", "-p", str(pid), "-o", "%cpu=,rss="],
                             capture_output=True, text=True, timeout=5)
        parts = res.stdout.split()
        if len(parts) >= 2:
            return f"{vm['name']} | CPU {parts[0]}% | RSS {int(parts[1]) / 1024:.0f} MB"
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return ""


def native_backend(vm, docker):
    if native_vm_state(vm) == "running":
        return "native"
    if docker:
        if container_state(docker, get_container_name(vm)) in ("running", "paused", "restarting"):
            return "docker"
    if (sys.platform == "darwin" and vm.get("family") == "macos"
            and has_installed_disk(vm.get("path") or vm.get("config", {}).get("storage_dir", ""))
            and _native_args_valid(vm, vm.get("config", {}), vm)):
        return "native"
    return "docker"


def launch_native_vm(item, cfg, conn_choice="1"):
    if sys.platform != "darwin" or item.get("family") != "macos":
        return False
    if not native_hvf_available():
        print(tr('[i] macOS HVF veya QEMU bulunamadı; Docker emülatör moduna düşülüyor.'))
        return False
    storage = cfg["storage_dir"]
    os.makedirs(storage, exist_ok=True)
    if not has_installed_disk(storage):
        print(tr('[i] Kurulu disk yok; kurulum için Docker kullanılıyor.'))
        return False
    if native_vm_state(item) == "running":
        url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
        if conn_choice == "2" and open_local_vnc(cfg.get("vnc_port", DEFAULT_VNC_PORT), item["name"]):
            return True
        webbrowser.open(url)
        return True

    docker = get_docker_cmd()
    args = _native_load_args(item)
    if not args or not _native_args_valid(item, cfg, item):
        args = _native_extract_args(docker, item, cfg)
        if not args:
            print(tr('[i] QEMU argümanları çıkarılamadı; Docker moduna düşülüyor.'))
            return False
        _native_save_args(item, args, native_args_fingerprint(cfg, item))

    taken = set()
    for key in ("web_port", "vnc_port"):
        port = free_port(cfg[key], taken)
        if port != cfg[key]:
            print(tr('[i] {} portu kullanılamıyor, {} kullanılacak.').format(cfg[key], port))
            cfg[key] = port
        taken.add(port)
    save_vm_config(item, cfg)

    _native_clear_pids(item)
    ws_log = open(os.path.join(storage, NATIVE_WS_LOG), "ab")
    ws = native_websockify_path()
    novnc = native_novnc_dir()
    web_url = None
    if ws and novnc:
        proc = subprocess.Popen([ws, "--web", novnc, str(cfg["web_port"]),
                                f"127.0.0.1:{cfg['vnc_port']}"],
                               stdout=ws_log, stderr=ws_log, start_new_session=True)
        try:
            with open(os.path.join(storage, NATIVE_WS_PID), "w", encoding="utf-8") as f:
                f.write(str(proc.pid))
        except OSError:
            pass
        web_url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
    else:
        print(tr('[i] noVNC/websockify yok; yerel VNC (Screen Sharing) kullanılacak.'))
        print(tr('    Kurulum: brew install novnc websockify'))

    qemu_args = _rewrite_native_args(args, cfg, item, storage, get_shared_dir(item), cfg["vnc_port"])
    log = open(os.path.join(storage, NATIVE_LOG), "wb")
    try:
        proc = subprocess.Popen([native_qemu_path(), *qemu_args], stdout=log, stderr=log,
                                start_new_session=True)
    except OSError as e:
        print(tr('[!] QEMU başlatılamadı: {}').format(e))
        log.close(); ws_log.close()
        _native_clear_pids(item)
        return False
    if not _wait_for_port(cfg["vnc_port"], timeout=25):
        print(tr('[!] QEMU VNC kapamadı. Son log satırları:'))
        native_logs(item, 40)
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        _native_clear_pids(item)
        log.close(); ws_log.close()
        return False

    ready = False
    if web_url:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        end = time.time() + 20
        while time.time() < end:
            try:
                opener.open(web_url, timeout=2).close()
                ready = True
                break
            except Exception:
                time.sleep(0.5)
    if not ready:
        ready = _wait_for_port(cfg["vnc_port"], timeout=3)
    if not ready:
        print(tr('[!] Sanal makine hazır olamadı. Log: {}').format(os.path.join(storage, NATIVE_LOG)))
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        _native_clear_pids(item)
        log.close(); ws_log.close()
        return False

    print(tr('\n[+] {} HVF ile başlatıldı (PID {}).').format(item["name"], _native_read_pid(item, NATIVE_QEMU_PID) or proc.pid))
    if conn_choice == "2":
        if open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
    if web_url:
        print(tr('  Web: {}').format(web_url))
        webbrowser.open(web_url)
    else:
        subprocess.Popen(["open", f"vnc://127.0.0.1:{cfg['vnc_port']}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def launch_container(kvm_enabled, item, cfg, conn_choice="1", capture_errors=False):
    if is_ios_vm(item):
        launch_ios_vm(item, cfg, safe_mode=(conn_choice == "2"))
        return
    if is_wsl_qemu_vm(item):
        launch_wsl_qemu_vm(item, cfg, conn_choice=conn_choice)
        return
    docker = get_docker_cmd()
    container_name = get_container_name(item)
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    if (sys.platform == "darwin" and item.get("family") == "macos"
            and has_installed_disk(storage_dir)
            and container_state(docker, container_name) not in ("running", "paused", "restarting")):
        if launch_native_vm(item, cfg, conn_choice=conn_choice):
            return
    if container_state(docker, container_name) == "paused":
        power_action(docker, item, "unpause")
    running = is_container_running(docker, container_name)
    iso_path = None
    if not running:
        if item["family"] == "android":
            iso_path = ensure_android_iso(item, storage_dir)
            if iso_path is None and not has_installed_disk(storage_dir):
                print(tr('\n[!] Android ISO indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.'))
                return
    if not running:
        # Kayıtlı port doluysa (ör. başka bir sistem açıkken) boş olana geç.
        second = "rdp_port" if item["family"] == "windows" else "vnc_port"
        cfg.setdefault("rdp_port", DEFAULT_RDP_PORT)
        cfg.setdefault("vnc_port", DEFAULT_VNC_PORT)
        taken = set()
        for key in ("web_port", second):
            port = free_port(cfg[key], taken)
            if port != cfg[key]:
                print(tr('[i] {} portu kullanılamıyor, {} kullanılacak.').format(cfg[key], port))
                cfg[key] = port
            taken.add(port)
    save_vm_config(item, cfg)
    rdp_port = cfg.get("rdp_port", DEFAULT_RDP_PORT)
    vnc_port = cfg.get("vnc_port", DEFAULT_VNC_PORT)

    if running:
        # Kayıtlı ayarlar değişmiş olabilir; çalışan konteynerin gerçek portlarını kullan.
        cfg["web_port"] = get_published_port(docker, container_name, 8006) or cfg["web_port"]
        rdp_port = get_published_port(docker, container_name, 3389) or rdp_port
        vnc_port = get_published_port(docker, container_name, 5900) or vnc_port
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))

    print("\n==================================================")
    print(tr('  ZeroVM Başlatıyor : {} ({})').format(item['name'], get_family_label(item['family'])))
    print(tr('  Dizin             : {}').format(storage_dir))
    print(tr('  Donanım           : {} GB RAM | {} CPU | {} GB Disk').format(cfg['ram_gb'], cfg['cpu_cores'], cfg['disk_gb']))
    if item["family"] == "windows":
        print(tr('  Erişim            : Web http://127.0.0.1:{} | RDP 127.0.0.1:{}').format(cfg['web_port'], rdp_port))
    else:
        print(tr('  Erişim            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}').format(cfg['web_port'], vnc_port))
    print(tr('  KVM Hızı          : {}').format('AKTİF' if kvm_enabled else 'KAPALI'))
    if item["family"] == "macos" and not kvm_enabled:
        print(tr('[i] macOS VM emülatör modunda çalışıyor (Docker /dev/kvm yok); bu host üzerinde beklenen yavaşlık.'))
    hint = tr(item.get("hint") or cfg.get("hint", ""))
    if hint:
        print(tr('  Giriş İpucu       : {}').format(hint))
    print("==================================================\n")

    run_cmd = docker + [
        "run", "-d",
        "--name", container_name,
        "-p", f"127.0.0.1:{cfg['web_port']}:8006",
        "-e", f"RAM_SIZE={cfg['ram_gb']}G",
        "-e", f"CPU_CORES={cfg['cpu_cores']}",
        "-e", f"DISK_SIZE={cfg['disk_gb']}G",
        "-e", "DISK_FMT=qcow2",
        "-e", f"AUDIO={'N' if cfg.get('audio_type') == 'none' else 'Y'}",
        "-v", f"{storage_dir}:/storage",
        "--cap-add", "NET_ADMIN",
        "--stop-timeout", "120"
    ]
    for host_port, guest_port in parse_ports(cfg.get("extra_ports", "")):
        run_cmd.extend(["-p", f"127.0.0.1:{host_port}:{guest_port}"])
    if item["family"] != "bsd" and cfg.get("shared", True):
        run_cmd.extend(["-v", f"{get_shared_dir(item)}:/shared"])
    if os.path.exists("/dev/net/tun"):
        run_cmd.extend(["--device", "/dev/net/tun"])
    if iso_path:
        run_cmd.extend(["-v", f"{iso_path}:/boot.iso"])
    elif item.get("version"):
        if item["family"] in ["macos", "windows"]:
            run_cmd.extend(["-e", f"VERSION={item['version']}"])
        else:
            run_cmd.extend(["-e", f"BOOT={item['version']}"])
    boot_mode = cfg.get("boot_mode") or item.get("boot_mode") or ("uefi" if item["family"] == "android" else "")
    if boot_mode:
        run_cmd.extend(["-e", f"BOOT_MODE={boot_mode}"])
    disk_type = cfg.get("disk_type") or item.get("disk_type", "")
    if disk_type:
        run_cmd.extend(["-e", f"DISK_TYPE={disk_type}"])
    vga = cfg.get("vga") or item.get("vga") or ("vmware" if item["family"] == "android" else "")
    if vga:
        run_cmd.extend(["-e", f"VGA={vga}"])
    extra_qemu_args = build_docker_qemu_args(cfg, item)
    if extra_qemu_args:
        run_cmd.extend(["-e", f"ARGUMENTS={extra_qemu_args}"])
    if item["family"] == "windows":
        run_cmd.extend(["-p", f"127.0.0.1:{rdp_port}:3389"])
    else:
        run_cmd.extend(["-p", f"127.0.0.1:{vnc_port}:5900"])
    if kvm_enabled:
        run_cmd.extend(["--device", "/dev/kvm"])
    else:
        run_cmd.extend(["-e", "KVM=N"])
    run_cmd.append(item["image"])

    if not running:
        # -f yok: çalışan bir konteyner asla zorla kapatılmaz.
        subprocess.run(docker + ["rm", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        res = subprocess.run(run_cmd, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0 and kvm_enabled and "/dev/kvm" in (res.stderr or ""):
            print(tr('[i] /dev/kvm Docker içinde erişilemiyor, KVM=N ile yeniden deneniyor...'))
            subprocess.run(docker + ["rm", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            run_cmd = [x for i, x in enumerate(run_cmd) if not (x == "--device" or (i > 0 and run_cmd[i - 1] == "--device" and x == "/dev/kvm"))]
            run_cmd.insert(-1, "-e")
            run_cmd.insert(-1, "KVM=N")
            res = subprocess.run(run_cmd, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            if res.stderr:
                print(res.stderr)
            print(tr('\n[!] Konteyner başlatılırken hata oluştu.'))
            return

    url = f"http://127.0.0.1:{cfg['web_port']}"
    print(tr('[*] Sanal makine başlatılıyor ({})').format(url), end="", flush=True)
    ready = wait_for_web(docker, container_name, url)
    if ready:
        print(tr(' -> HAZIR!'))

    if ready:
        if conn_choice == "2":
            if item["family"] == "windows":
                if open_windows_rdp(rdp_port):
                    return
            else:
                if open_local_vnc(vnc_port, item["name"]):
                    return
        print(tr('\n[+] Başarılı! {} tarayıcınızda açılıyor: {}').format(item['name'], url))
        if item["family"] != "windows":
            print(tr('[i] Tarayıcıda ses almak için sağ üstteki: Settings -> Advanced -> Audio seçeneğini açın.'))
        webbrowser.open(url)
    else:
        print(tr('\n[!] Web sunucusu zamanında yanıt vermedi. Kontrol için: docker logs {}').format(container_name))


def get_family_label(family):
    labels = {
        "macos": "macOS",
        "windows": "Windows",
        "linux": "Linux",
        "bsd": "BSD",
        "android": "Android",
        "ios": "iOS",
        "custom": tr('Özel ISO')
    }
    return labels.get(family, family.upper())


def _unlock_and_retry(func, path, _exc):
    try:
        os.chmod(path, 0o700)
        func(path)
    except OSError:
        pass


def remove_tree(path, docker=None):
    """Dosya veya klasörü tamamen siler.

    Docker'ın root olarak oluşturduğu dosyalar normal kullanıcıyla silinemez; bu durumda
    (Docker açıksa) silme işi geçici bir konteynerde root olarak yapılır."""
    if not os.path.lexists(path):
        return True
    if os.path.islink(path) or os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass
        return not os.path.lexists(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_unlock_and_retry)
    else:
        shutil.rmtree(path, onerror=_unlock_and_retry)
    if os.path.lexists(path) and docker:
        parent, name = os.path.split(os.path.abspath(path))
        for image in KNOWN_IMAGES:
            subprocess.run(docker + ["run", "--rm", "--pull", "never", "--entrypoint", "rm",
                                     "-v", f"{parent}:/zerovm_parent", image, "-rf", f"/zerovm_parent/{name}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if not os.path.lexists(path):
                break
    return not os.path.lexists(path)


def docker_usable(docker):
    try:
        return subprocess.run(docker + ["info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def remove_vm(docker, vm):
    if is_ios_vm(vm) or is_wsl_qemu_vm(vm) or native_vm_state(vm) == "running":
        if vm_state(docker, vm) == "running":
            power_action(docker, vm, "kill")
        _native_clear_pids(vm)
        removed = remove_tree(vm["path"], None)
        remove_tree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm)), None)
        if not removed:
            print(f"[!] Silinemedi: {vm['path']}")
            return False
        reg = load_registry()
        reg.pop(get_vm_id(vm), None)
        save_registry(reg)
        return True
    subprocess.run(docker + ["rm", "-f", get_container_name(vm)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    online = docker if docker_usable(docker) else None
    removed = remove_tree(vm["path"], online)
    remove_tree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm)), online)
    if not removed:
        print(f"[!] Silinemedi: {vm['path']}")
        return False
    reg = load_registry()
    reg.pop(get_vm_id(vm), None)
    save_registry(reg)
    return True


def uninstall_all(docker, installed):
    """ZeroVM klasöründeki her şeyi, konteynerleri ve imajları siler. Docker kapalıysa dosyalar yine silinir."""
    online = docker if docker_usable(docker) else None
    if online:
        print("\n[*] Konteynerler temizleniyor...")
        names = {get_container_name(i) for i in list(OS_CATALOG.values()) + list(installed)}
        res = subprocess.run(docker + ["ps", "-a", "--filter", "name=zerovm-", "--format", "{{.Names}}"],
                             capture_output=True, text=True)
        names.update(n for n in res.stdout.split() if n.startswith("zerovm-"))  # klonlar ve özel sistemler dahil
        for name in sorted(names):
            subprocess.run(docker + ["rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        print(tr('\n[!] Docker çalışmıyor: konteyner ve imajlar atlanıyor, dosyalar yine de silinecek.'))

    # Önce her sistemin kendi klasörü (özel konumlar dahil), sonra ZeroVM klasörünün tamamı.
    paths = {i["path"] for i in installed} | set(load_registry().values())
    if os.path.isdir(DEFAULT_STORAGE_ROOT):
        paths.update(os.path.join(DEFAULT_STORAGE_ROOT, n) for n in os.listdir(DEFAULT_STORAGE_ROOT))
    failed = []
    for path in sorted(paths):
        print(f"[*] Siliniyor: {path}")
        if not remove_tree(path, online):
            failed.append(path)
    for root in [DEFAULT_STORAGE_ROOT, SHARED_ROOT, SNAPSHOT_ROOT, BACKUP_ROOT, ICON_ROOT] + [o for o, _ in OLD_DIRS]:
        if os.path.lexists(root):
            print(f"[*] Siliniyor: {root}")
            if not remove_tree(root, online):
                failed.append(root)
    leftovers = [REGISTRY_FILE, ENV_READY_FLAG, WELCOME_DONE_FLAG, SETTINGS_FILE, _HOME_PTR] + [o for o, _ in OLD_FILES]
    if os.path.isdir(HOME_DIR):
        leftovers += [os.path.join(HOME_DIR, n) for n in os.listdir(HOME_DIR) if n.startswith("registry.json.")]
    for path in leftovers:
        remove_tree(path)
    try:
        os.rmdir(HOME_DIR)
    except FileNotFoundError:
        pass
    except OSError:
        print(tr("[i] {} içinde ZeroVM'e ait olmayan dosyalar var; klasör korundu.").format(HOME_DIR))

    if online:
        subprocess.run(docker + ["rmi", "-f", *KNOWN_IMAGES], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if platform.system().lower() == "windows":
        subprocess.run(["cmdkey", "/delete:TERMSRV/127.0.0.1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if failed:
        print(tr('\n[!] Şunlar silinemedi (başka bir program kullanıyor veya izin yok):'))
        for path in failed:
            print(f"    {path}")
        print(tr("    Docker'ı açıp tekrar deneyin ya da klasörleri elle silin."))
    else:
        print(tr('\n[+] ZeroVM ve kurulan tüm sistemler, dosyalar ve yedekler bilgisayarınızdan tamamen kaldırıldı!'))


LINUX_PACKAGES = {
    "ubuntu": "apt-get update && apt-get install -y docker.io && (apt-get install -y freerdp3-x11 || apt-get install -y freerdp2-x11 || true)",
    "debian": "apt-get update && apt-get install -y docker.io && (apt-get install -y freerdp3-x11 || apt-get install -y freerdp2-x11 || true)",
    "arch": "pacman -Syu --noconfirm docker freerdp",
    "fedora": "dnf install -y moby-engine freerdp",
    "opensuse": "zypper install -y docker freerdp",
    "alpine": "apk add --no-cache docker freerdp",
}


_NEED_REBOOT = False


def stream(cmd):
    print("$ " + " ".join(cmd[:3]) + " ...")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    proc = subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace", creationflags=flags
    )
    for line in proc.stdout:
        print(line, end="")
    return proc.wait()


def _ensure_docker_in_path():
    if os.name == "nt" and not shutil.which("docker"):
        bin_dir = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "resources", "bin")
        if os.path.isfile(os.path.join(bin_dir, "docker.exe")):
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")
    elif sys.platform == "darwin":
        for d in ("/opt/homebrew/bin", "/usr/local/bin", "/Applications/Docker.app/Contents/Resources/bin"):
            if os.path.isdir(d) and d not in os.environ.get("PATH", "").split(os.pathsep):
                os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


def _wsl_ready():
    if not shutil.which("wsl"):
        return False
    try:
        res = subprocess.run(["wsl", "--status"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        if res.returncode == 0:
            return True
        res2 = subprocess.run(["wsl", "-l", "-q"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        return res2.returncode == 0
    except Exception:
        return False


def _run_elevated_ps(lines):
    script = "\n".join([
        "$exitCode = 0",
        "$needReboot = $false",
        *lines,
        "if ($exitCode -eq 0 -and $needReboot) { exit 3010 }",
        "exit $exitCode",
    ])
    ps_path = os.path.join(tempfile.gettempdir(), f"zerovm_setup_{os.getpid()}.ps1")
    with open(ps_path, "w", encoding="utf-8") as f:
        f.write(script)
    try:
        cmd = f"$p = Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','{ps_path.replace(chr(39), chr(39)*2)}' -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        rc = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], stdin=subprocess.DEVNULL, creationflags=flags).returncode
        return rc in (0, 3010), (rc == 3010)
    finally:
        try:
            os.remove(ps_path)
        except OSError:
            pass


def _prepare_docker_installer():
    installer = os.path.join(tempfile.gettempdir(), "DockerDesktopInstaller.exe")
    if os.path.isfile(installer) and os.path.getsize(installer) > 100 * 1024 * 1024:
        return installer
    url = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
    print(tr('[*] Docker Desktop indiriliyor: {}').format(url))
    try:
        _download_file(url, installer, progress=True, label="Docker Desktop")
        return installer
    except Exception as e:
        print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
        return ""


def ensure_wsl_ubuntu():
    distro = find_wsl_distro()
    if distro:
        return distro
    if not shutil.which("wsl"):
        return ""
    print(tr('[*] WSL2 Ubuntu-22.04 dağıtımı bulunamadı, kuruluyor...'))
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    for extra in ([], ["--web-download"]):
        proc = subprocess.run(
            ["wsl", "--install", "-d", "Ubuntu-22.04", *extra, "--no-launch"],
            stdin=subprocess.DEVNULL, capture_output=True, creationflags=flags, check=False
        )
        out = (proc.stdout or b"").decode("utf-16-le", errors="ignore").strip()
        if out:
            print(out)
        if find_wsl_distro():
            break
    ub_exe = shutil.which("ubuntu2204.exe") or os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps", "ubuntu2204.exe"
    )
    if ub_exe and os.path.isfile(ub_exe):
        subprocess.run([ub_exe, "install", "--root"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, check=False)
    subprocess.run(["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--", "true"],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, check=False)
    return find_wsl_distro()


def setup_linux():
    distro = get_os_info()[1]
    if shutil.which("docker"):
        install = "true"
    elif distro in LINUX_PACKAGES:
        install = LINUX_PACKAGES[distro]
    else:
        print(tr("[!] {}: otomatik kurulum yok. Docker'ı dağıtımınızın belgelerine göre kurun.").format(distro))
        return
    if not shutil.which("pkexec"):
        print(tr("[!] 'pkexec' bulunamadı. İlk kurulumu terminalde zerovm.py ile yapın."))
        return
    script = f"""set -e
{install}
if command -v systemctl >/dev/null; then systemctl enable --now docker
else rc-update add docker default; rc-service docker start; fi
usermod -aG docker "$1"
if getent group kvm >/dev/null; then usermod -aG kvm "$1"; fi
"""
    if stream(["pkexec", "sh", "-c", script, "sh", getpass.getuser()]) == 0:
        os.makedirs(HOME_DIR, exist_ok=True)
        with open(ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        print(tr("\n[+] Kurulum tamam. Grup izinleri için OTURUMU KAPATIP AÇIN, sonra ZeroVM'i yeniden başlatın."))
    else:
        print(tr('\n[!] Kurulum tamamlanamadı.'))


def _ensure_wsl_nested_virtualization(rec_ram=None, rec_cpu=None):
    config = os.path.expandvars(r"%UserProfile%\.wslconfig")
    try:
        existing = ""
        if os.path.exists(config):
            with open(config, encoding="utf-8-sig", errors="ignore") as f:
                existing = f.read()
        if not existing:
            if rec_ram is None or rec_cpu is None:
                return False
            new = f"[wsl2]\nnestedVirtualization=true\nmemory={rec_ram}GB\nprocessors={rec_cpu}\n"
            with open(config, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
            return True
        lines = existing.splitlines()
        if lines:
            lines[0] = lines[0].lstrip("\ufeff")
        out = []
        i = 0
        saw_wsl2 = False
        while i < len(lines):
            if re.match(r"^\s*\[wsl2\]\s*$", lines[i], re.I):
                if saw_wsl2:
                    j = i + 1
                    while j < len(lines) and not re.match(r"^\s*\[", lines[j]):
                        j += 1
                    i = j
                    continue
                saw_wsl2 = True
                section = []
                j = i + 1
                while j < len(lines) and not re.match(r"^\s*\[", lines[j]):
                    section.append(lines[j])
                    j += 1
                new_section = []
                done = False
                for line in section:
                    if re.match(r"^\s*nestedVirtualization\s*", line, re.I):
                        new_section.append("nestedVirtualization=true")
                        done = True
                    else:
                        new_section.append(line)
                if not done:
                    new_section.append("nestedVirtualization=true")
                out.append("[wsl2]")
                out.extend(new_section)
                i = j
                continue
            out.append(lines[i])
            i += 1
        if not saw_wsl2:
            if out and out[-1].strip():
                out.append("")
            out.append("[wsl2]")
            out.append("nestedVirtualization=true")
        new = "\n".join(out).rstrip() + "\n"
        if new == existing:
            return False
        with open(config, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        return True
    except Exception as e:
        print(tr('[!] .wslconfig güncellenemedi: {}').format(e))
        return False


def _enable_docker_autostart_windows():
    exe = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "Docker Desktop.exe")
    if not os.path.exists(exe):
        return False
    try:
        import winreg
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            try:
                current, _ = winreg.QueryValueEx(k, "Docker Desktop")
            except FileNotFoundError:
                current = ""
            if current and os.path.normcase(current) == os.path.normcase(exe):
                return False
            winreg.SetValueEx(k, "Docker Desktop", 0, winreg.REG_SZ, f'"{exe}"')
        return True
    except Exception as e:
        print(tr('[!] Docker otomatik başlatma ayarlanamadı: {}').format(e))
        return False


def setup_windows(rec_ram, rec_cpu):
    global _NEED_REBOOT
    _NEED_REBOOT = False
    _ensure_docker_in_path()
    print(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))
    config_changed = _ensure_wsl_nested_virtualization(rec_ram, rec_cpu)
    if config_changed:
        print(tr('[*] .wslconfig içine nestedVirtualization=true eklendi; WSL yeniden başlatılıyor...'))

    need_wsl = not _wsl_ready()
    need_docker = not shutil.which("docker")
    docker_inst = _prepare_docker_installer() if need_docker else ""

    ps_lines = []
    if need_wsl:
        ps_lines += [
            "dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart | Out-Null",
            "if ($LASTEXITCODE -eq 3010) { $needReboot = $true }",
            "dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart | Out-Null",
            "if ($LASTEXITCODE -eq 3010) { $needReboot = $true }",
            "wsl.exe --install --no-distribution",
            "if ($LASTEXITCODE -eq 3010) { $needReboot = $true }",
        ]
    if need_docker and docker_inst:
        esc_inst = docker_inst.replace("'", "''")
        ps_lines += [
            f"$dp = Start-Process '{esc_inst}' -ArgumentList 'install','--quiet','--accept-license' -Wait -PassThru",
            "if ($dp.ExitCode -eq 3010) { $needReboot = $true } elseif ($dp.ExitCode -ne 0) { $exitCode = $dp.ExitCode }",
        ]

    need_reboot = False
    if ps_lines:
        print(tr('[*] Tek yönetici onayı ile WSL2 / Docker kurulumu yapılıyor...'))
        ok, reboot_flag = _run_elevated_ps(ps_lines)
        if reboot_flag:
            need_reboot = True
        _ensure_docker_in_path()
        if need_docker and not shutil.which("docker") and shutil.which("winget"):
            stream(["winget", "install", "-e", "--id", "Docker.DockerDesktop",
                    "--accept-package-agreements", "--accept-source-agreements"])
            _ensure_docker_in_path()
        if not ok and need_docker and not shutil.which("docker"):
            print(tr('[!] Docker Desktop kurulamadı.'))

    wsl_ok = False
    if _wsl_ready():
        if config_changed:
            subprocess.run(["wsl", "--shutdown"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        distro = ensure_wsl_ubuntu()
        wsl_ok = bool(distro) and ensure_wsl_qemu(distro)
    else:
        need_reboot = True

    exe = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
    docker_ok = False
    if not need_reboot and os.path.exists(exe):
        docker_ok = ensure_docker(["docker"], timeout=120)
        if not docker_ok and need_docker:
            need_reboot = True

    _enable_docker_autostart_windows()

    if need_reboot:
        _NEED_REBOOT = True
        os.makedirs(HOME_DIR, exist_ok=True)
        with open(WELCOME_DONE_FLAG, "w", encoding="utf-8") as f:
            f.write("reboot")
        _WELCOME_CACHE.clear()
        print(tr('[+] Tüm bileşenler kuruldu! Etkinleşmesi için bilgisayarı şimdi BİR KEZ yeniden başlatın.'))
        return

    if wsl_ok or docker_ok or shutil.which("docker"):
        os.makedirs(HOME_DIR, exist_ok=True)
        with open(ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        if os.path.isfile(WELCOME_DONE_FLAG):
            try:
                os.remove(WELCOME_DONE_FLAG)
            except OSError:
                pass
        _WELCOME_CACHE.clear()
        print(tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))


def check_macos_hvf():
    if sys.platform != "darwin":
        return False
    try:
        out = subprocess.check_output(["sysctl", "-n", "kern.hv_support"], text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
        return out == "1"
    except Exception:
        return False


_DOCKER_KVM_CACHE = {"at": 0.0, "value": False}


def check_docker_kvm(docker=None, force=False):
    if sys.platform != "darwin":
        return check_windows_kvm() if os.name == "nt" else os.path.exists("/dev/kvm")
    # macOS'te /dev/kvm Linux'a özgüdür; Docker Desktop'ın Linux makinesinde
    # genellikle bu cihaz yerleşmez. HVF donanım desteği olsa da konteyner içi
    # QEMU bunu kullanamaz, bu yüzden HVF ile KVM kararını karıştırmıyoruz.
    now = time.time()
    if not force and now - _DOCKER_KVM_CACHE["at"] < 30:
        return _DOCKER_KVM_CACHE["value"]
    cmd = docker or get_docker_cmd()
    try:
        res = subprocess.run(cmd + ["run", "--rm", "--device", "/dev/kvm", "--entrypoint", "true", "alpine"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        value = res.returncode == 0
    except Exception:
        # Docker yanıt vermediyse KVM varsayma; emülatör modunda çalışmak daha güvenli.
        value = False
    _DOCKER_KVM_CACHE["at"] = time.time()
    _DOCKER_KVM_CACHE["value"] = value
    return value


def _install_docker_dmg_macos(gui=True):
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "amd64"
    url = f"https://desktop.docker.com/mac/main/{arch}/Docker.dmg"
    dmg = os.path.join(tempfile.gettempdir(), "Docker.dmg")
    if not (os.path.isfile(dmg) and os.path.getsize(dmg) > 100 * 1024 * 1024):
        print(tr('[*] Docker Desktop (.dmg) indiriliyor: {}').format(url))
        try:
            _download_file(url, dmg, progress=True, label="Docker Desktop")
        except Exception as e:
            print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
            return False
    print(tr('[*] Docker Desktop kuruluyor...'))
    mnt = os.path.join(tempfile.gettempdir(), f"zerovm_docker_mnt_{os.getpid()}")
    os.makedirs(mnt, exist_ok=True)
    if subprocess.run(["hdiutil", "attach", dmg, "-nobrowse", "-quiet", "-mountpoint", mnt], check=False).returncode != 0:
        print(tr('[!] Docker Desktop .dmg kurulumu başarısız oldu.'))
        return False
    try:
        inst = os.path.join(mnt, "Docker.app", "Contents", "MacOS", "install")
        user = os.environ.get("USER") or getpass.getuser()
        if os.path.isfile(inst):
            cmd = [inst, "--accept-license"]
            if user:
                cmd.append(f"--user={user}")
        else:
            cmd = ["ditto", os.path.join(mnt, "Docker.app"), "/Applications/Docker.app"]
        if gui:
            sh_cmd = " ".join(f"'{c}'" for c in cmd)
            rc = subprocess.run(["osascript", "-e", f'do shell script "{sh_cmd}" with administrator privileges'], check=False).returncode
        else:
            rc = subprocess.run(([] if is_admin() else ["sudo"]) + cmd, check=False).returncode
        return rc == 0 and os.path.exists("/Applications/Docker.app")
    finally:
        subprocess.run(["hdiutil", "detach", mnt, "-quiet"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        try:
            os.rmdir(mnt)
        except OSError:
            pass


def _install_homebrew_macos():
    if shutil.which("brew"):
        return True
    print(tr('[*] Homebrew kuruluyor...'))
    cmd = ["/bin/bash", "-c", 'NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"']
    rc = stream(cmd)
    _ensure_docker_in_path()
    if shutil.which("brew"):
        return True
    if rc != 0:
        print(tr('[i] Homebrew kurulamadı; doğrudan Docker.dmg ile devam ediliyor.'))
    return False


_LOGIN_AGENT_ENSURED = False


def _ensure_docker_login_item_macos():
    """Docker Desktop'ı oturum açılışında başlatmak için LaunchAgent kurar."""
    global _LOGIN_AGENT_ENSURED
    if _LOGIN_AGENT_ENSURED:
        return
    _LOGIN_AGENT_ENSURED = True
    label = "com.zerovm.docker"
    plist = os.path.expanduser("~/Library/LaunchAgents/com.zerovm.docker.plist")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        f'    <key>Label</key><string>{label}</string>\n'
        '    <key>ProgramArguments</key><array>\n'
        '        <string>/usr/bin/open</string>\n'
        '        <string>-ga</string>\n'
        '        <string>Docker</string>\n'
        '    </array>\n'
        '    <key>RunAtLoad</key><true/>\n'
        '    <key>KeepAlive</key><false/>\n'
        '    <key>StandardOutPath</key><string>/tmp/zerovm-docker.log</string>\n'
        '    <key>StandardErrorPath</key><string>/tmp/zerovm-docker.log</string>\n'
        '</dict></plist>\n'
    )
    try:
        old = ""
        if os.path.exists(plist):
            with open(plist, encoding="utf-8") as f:
                old = f.read()
        if old != xml:
            os.makedirs(os.path.dirname(plist), exist_ok=True)
            with open(plist, "w", encoding="utf-8") as f:
                f.write(xml)
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{label}"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        res = subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", plist],
                             capture_output=True, text=True)
        if res.returncode != 0:
            print(tr('[!] Docker oturum açılışı ayarlanamadı: {}').format((res.stderr or res.stdout).strip()))
    except Exception as e:
        print(tr('[!] Docker oturum açılışı ayarlanamadı: {}').format(e))


def setup_macos():
    _ensure_docker_in_path()
    print(tr('[*] Tüm macOS bağımlılıkları kuruluyor (Homebrew, Docker, QEMU, FreeRDP)...'))
    has_brew = _install_homebrew_macos()
    if has_brew:
        pkgs = []
        if not shutil.which("qemu-system-x86_64"):
            pkgs.append("qemu")
        if not shutil.which("websockify"):
            pkgs.append("websockify")
        if not native_novnc_dir():
            pkgs.append("novnc")
        if not find_rdp_bin():
            pkgs.append("freerdp")
        if pkgs:
            print(tr('[*] Homebrew üzerinden QEMU / noVNC / websockify kuruluyor...'))
            stream(["brew", "install", *pkgs])
        if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
            print(tr('[*] Homebrew üzerinden Docker Desktop kuruluyor...'))
            stream(["brew", "install", "--cask", "docker"])
            _ensure_docker_in_path()
    if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
        _install_docker_dmg_macos(gui=True)
        _ensure_docker_in_path()
    if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
        print(tr("[!] macOS üzerinde Docker bulunamadı. Homebrew ile 'brew install --cask docker' çalıştırın veya Docker Desktop kurun."))
        return
    if ensure_docker(["docker"], timeout=120):
        os.makedirs(HOME_DIR, exist_ok=True)
        with open(ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        if os.path.isfile(WELCOME_DONE_FLAG):
            try:
                os.remove(WELCOME_DONE_FLAG)
            except OSError:
                pass
        _WELCOME_CACHE.clear()
if check_macos_hvf():
            print(tr('[+] macOS Hypervisor.framework (HVF) AKTİF! kurulu sistemler için yerel QEMU yolunu kullanacak.'))
            if not check_docker_kvm(force=True):
                print(tr('[i] Docker Desktop /dev/kvm sunmuyor; macOS kurulumu yavaş olabilir, sonraki başlatmalarda HVF kullanılır.'))
            print(tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))


def first_run_setup():
    if os.path.exists(ENV_READY_FLAG):
        return
    cpu, ram = get_host_specs()
    if os.name == "nt":
        setup_windows(max(4, ram // 2), max(2, cpu // 2))
    elif sys.platform == "darwin":
        setup_macos()
    else:
        setup_linux()


def docker_running(docker):
    try:
        return subprocess.run(docker + ["info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def ensure_docker(docker, timeout=180):
    """Docker kapalıysa başlatır ve hazır olana kadar bekler."""
    if os.name == "nt":
        _ensure_wsl_nested_virtualization()
        _enable_docker_autostart_windows()
    if sys.platform == "darwin":
        _ensure_docker_login_item_macos()
    if docker_running(docker):
        return True
    if os.name == "nt":
        exe = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "Docker Desktop.exe")
        if not os.path.exists(exe):
            print(tr("[!] Docker Desktop bulunamadı. 'Ortamı Kur' düğmesine basın."))
            return False
        print(tr('[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...'))
        subprocess.Popen([exe])
    elif sys.platform == "darwin":
        _ensure_docker_in_path()
        if not os.path.exists("/Applications/Docker.app") and not shutil.which("docker"):
            print(tr("[!] Docker Desktop bulunamadı. 'Ortamı Kur' düğmesine basın."))
            return False
        if os.path.exists("/Applications/Docker.app"):
            print(tr('[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...'))
            subprocess.Popen(["open", "-a", "Docker"])
            # Docker'ı otomatik başlatmaya çalış (kullanıcı girişi sırasında)
            try:
                subprocess.run(["osascript", "-e", 'tell application "System Events" to make login item at end with properties {name:"Docker", path:"/Applications/Docker.app", hidden:false}'],
                             capture_output=True, text=True, timeout=10)
            except Exception:
                pass
        else:
            print(tr("[!] Docker servisi başlatılamadı."))
            return False
    else:
        if not shutil.which("docker"):
            print(tr("[!] Docker kurulu değil. 'Ortamı Kur' düğmesine basın."))
            return False
        if shutil.which("systemctl"):
            active, start = ["systemctl", "is-active", "--quiet", "docker"], ["systemctl", "start", "docker"]
        else:
            active, start = ["rc-service", "docker", "status"], ["rc-service", "docker", "start"]
        try:
            if subprocess.run(active, capture_output=True).returncode == 0:
                print(tr("[!] Docker çalışıyor ama erişim izni yok. 'Ortamı Kur'a basın; kurduysanız oturumu kapatıp açın."))
                return False
            print(tr('[*] Docker servisi başlatılıyor...'))
            if subprocess.run(["pkexec"] + start).returncode != 0:
                print(tr('[!] Docker servisi başlatılamadı.'))
                return False
        except OSError as e:
            print(tr('[!] Docker servisi başlatılamadı: {}').format(e))
            return False
    end = time.time() + timeout
    while time.time() < end:
        if docker_running(docker):
            print(tr('[+] Docker hazır!'))
            return True
        time.sleep(2)
    print(tr('[!] Docker zamanında yanıt vermedi. Docker Desktop penceresini kontrol edip tekrar deneyin.'))
    return False


PAGE = r"""<!doctype html><html lang="__LANG__"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark light"><title>ZeroVM</title>
<style>
:root{color-scheme:dark light;--bg:#111317;--side:#16181d;--surf:#1a1d23;--hover:#22262d;--line:#2a2f38;--text:#e7e9ec;--mute:#8d95a1;--a:#6ea8fe;--a-ink:#0b1220;--ok:#43b581;--warn:#d9a441;--bad:#ea6a73;--mono:ui-monospace,"Cascadia Mono",Consolas,Menlo,monospace}
@media(prefers-color-scheme:light){:root{--bg:#f6f7f9;--side:#eceef2;--surf:#fff;--hover:#e4e7ed;--line:#d8dce3;--text:#1b1e24;--mute:#68707d;--a:#2b6cdf;--a-ink:#fff;--ok:#1f9d63;--warn:#b7791f;--bad:#c93c47}}
*{box-sizing:border-box;margin:0}
body{font:14px/1.45 "Segoe UI Variable Text","Segoe UI",-apple-system,"SF Pro Text",Inter,Roboto,"Helvetica Neue",sans-serif;background:var(--bg);color:var(--text);display:grid;grid-template-columns:264px 1fr;height:100vh;-webkit-font-smoothing:antialiased}
body.bye{display:grid;grid-template-columns:1fr;place-items:center;color:var(--mute)}
svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none}
:focus-visible{outline:2px solid var(--a);outline-offset:2px}

/* kenar çubuğu */
aside{background:var(--side);border-right:1px solid var(--line);padding:18px 12px 12px;display:flex;flex-direction:column;min-height:0}
.brand{display:flex;align-items:center;gap:10px;font-size:16px;font-weight:600;padding:0 6px 16px;letter-spacing:.01em}
.mark{width:14px;height:19px;border:2.5px solid var(--a);border-radius:50%}
aside .wide{width:100%;justify-content:center}
#q{margin:10px 0 0}
#list{flex:1;overflow:auto;margin:10px -4px 0;padding:0 4px;min-height:80px}
.vm{display:grid;grid-template-columns:30px 1fr;gap:11px;align-items:center;padding:9px 10px;border-radius:7px;cursor:pointer;position:relative}
.vm:hover{background:var(--hover)}
.vm.on{background:var(--hover)}.vm.on::before{content:"";position:absolute;left:0;top:9px;bottom:9px;width:2px;border-radius:2px;background:var(--a)}
.osi{position:relative;display:inline-grid;place-items:center;flex:none;width:30px;height:30px;border-radius:8px;font-weight:700;font-size:13px;line-height:1;color:var(--c);background:color-mix(in srgb,var(--c) 20%,transparent);border:1px solid color-mix(in srgb,var(--c) 38%,transparent);user-select:none}
.osi.lg{width:48px;height:48px;border-radius:12px;font-size:21px}
.osi img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:17%;border-radius:inherit;background:var(--surf)}
.osi.has{color:transparent}
.osi .dot{position:absolute;right:-4px;bottom:-4px;width:11px;height:11px;border:2px solid var(--side)}
.vm:hover .osi .dot,.vm.on .osi .dot{border-color:var(--hover)}
.pick{display:flex;align-items:center;gap:10px;margin-top:4px}.pick select{margin:0;flex:1}.pick:empty{display:none}
.head{display:flex;align-items:center;gap:14px}
.vm b{font-weight:500;display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.vm small{display:flex;justify-content:space-between;gap:8px;color:var(--mute);font-size:12px}
.foot{border-top:1px solid var(--line);margin:8px -12px 0;padding:12px 12px 0;display:flex;flex-direction:column;gap:2px}
.restore{display:grid;grid-template-columns:1fr auto;gap:6px;margin-bottom:8px}
.restore select{margin:0}
.lbl{font-size:12px;color:var(--mute);margin:0 2px 5px}
.nav{width:100%;justify-content:flex-start;border-color:transparent;background:transparent;color:var(--mute)}
.nav:not(:disabled):hover{color:var(--text)}
.nav.danger{color:var(--bad)}

/* düğmeler ve alanlar */
button,.btn{display:inline-flex;align-items:center;gap:7px;height:32px;padding:0 12px;border:1px solid var(--line);background:var(--surf);color:var(--text);border-radius:6px;font:inherit;cursor:pointer;text-decoration:none;white-space:nowrap;transition:background .12s,border-color .12s}
button:not(:disabled):hover,.btn:hover{background:var(--hover)}
button:disabled{opacity:.45;cursor:progress}
.primary,.primary:not(:disabled):hover{background:var(--a);border-color:var(--a);color:var(--a-ink);font-weight:600}
.primary:not(:disabled):hover{filter:brightness(1.1)}
.ghost{background:transparent;border-color:transparent}
.danger{color:var(--bad)}
.ghost.danger:not(:disabled):hover{background:color-mix(in srgb,var(--bad) 13%,transparent)}
.ico{width:30px;height:30px;padding:0;justify-content:center;background:transparent;border-color:transparent;color:var(--mute)}
.ico:not(:disabled):hover{color:var(--text)}.ico.danger:not(:disabled):hover{color:var(--bad)}
input,select{width:100%;height:34px;background:var(--bg);color:var(--text);border:1px solid var(--line);border-radius:6px;padding:0 10px;font:inherit;margin-top:4px}
input:focus-visible,select:focus-visible{outline-offset:-1px;border-color:var(--a)}
input[type=file]{display:none}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--mute);opacity:.55;flex:none}
.running{background:var(--ok);opacity:1}.paused,.restarting{background:var(--warn);opacity:1}

/* ana alan */
main{display:flex;flex-direction:column;min-width:0;min-height:0}
.scroll{flex:1;overflow:auto;padding:28px 36px}
#view{max-width:980px}
.head h2{font-size:24px;font-weight:600;letter-spacing:-.01em;overflow-wrap:anywhere}
.sub{display:flex;align-items:center;flex-wrap:wrap;gap:6px 14px;margin-top:6px;color:var(--mute);font-size:12.5px}
.badge{display:inline-flex;align-items:center;gap:7px;padding:2px 10px 2px 8px;border:1px solid var(--line);border-radius:99px;color:var(--text);background:var(--surf)}
.path{font-family:var(--mono);font-size:12px;overflow-wrap:anywhere}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:20px 0}
.sp{flex:1}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px}
.panel{background:var(--surf);border:1px solid var(--line);border-radius:10px;overflow-wrap:anywhere}
.panel.over{border-color:var(--a)}
.panel>header{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:46px;padding:7px 10px 7px 16px;border-bottom:1px solid var(--line)}
.panel h3{font-size:13.5px;font-weight:600}
.panel .body{padding:4px 16px 14px}
.kv{display:grid;grid-template-columns:104px 1fr;column-gap:12px}
.kv dt,.kv dd{padding:8px 0;border-top:1px solid var(--line);margin:0}
.kv dt{color:var(--mute)}.kv dt:first-of-type,.kv dt:first-of-type+dd{border-top:0}
.ports{display:flex;flex-wrap:wrap;gap:2px 16px}.ports code,.mono{font-family:var(--mono);font-size:13px}
.item{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:40px;border-top:1px solid var(--line)}
.item:first-child{border-top:0}
.item .acts{display:flex;flex:none}
.empty{color:var(--mute);padding:12px 0 2px}
.drop{margin-top:10px;border:1px dashed var(--line);border-radius:8px;padding:14px;text-align:center;color:var(--mute)}
.panel.over .drop{border-color:var(--a)}
.drop .btn{margin-top:8px;color:var(--text)}
.help{display:block;margin-top:10px;color:var(--mute);font-size:12.5px;white-space:pre-line}
.tools{margin-top:24px}.tools .bar{margin:8px 0 0}
.welcome{padding:72px 0;max-width:420px}.welcome h2{font-size:22px;font-weight:600}.welcome p{color:var(--mute);margin:8px 0 20px}
body.onboard{display:block;overflow:auto}
body.onboard aside,body.onboard main{display:none}
#welcome-screen{max-width:960px;margin:0 auto;padding:36px 24px}
#welcome-screen[hidden]{display:none}
#welcome-screen .top{display:flex;align-items:center;gap:14px;margin-bottom:18px}
#welcome-screen .top select{width:auto;min-width:140px}
#w-log{margin-top:16px;background:var(--side);border:1px solid var(--line);border-radius:10px;height:140px}
.pbar{margin:10px 20px 6px;display:flex;flex-direction:column;gap:5px}
.pbar[hidden]{display:none}
#welcome-screen .pbar{margin:14px 0 0}
.pbar-meta{display:flex;justify-content:space-between;font-size:12px;color:var(--mute);font-family:var(--mono)}
.pbar-track{height:8px;border-radius:99px;background:var(--line);overflow:hidden}
.pbar-fill{height:100%;width:0%;background:var(--a);transition:width .25s ease}

/* günlük */
#con{border-top:1px solid var(--line);background:var(--side)}
#con summary{display:flex;align-items:center;gap:10px;list-style:none;cursor:pointer;padding:9px 20px;font-size:13px;font-weight:600;user-select:none}
#con summary::-webkit-details-marker{display:none}
#con summary::before{content:"";width:6px;height:6px;border-right:1.6px solid var(--mute);border-bottom:1.6px solid var(--mute);transform:rotate(-45deg);transition:transform .15s}
#con[open] summary::before{transform:rotate(45deg)}
pre{font:12px/1.55 var(--mono);height:170px;overflow:auto;white-space:pre-wrap;color:var(--mute);padding:4px 20px 14px}
.spin{width:12px;height:12px;border:2px solid var(--line);border-top-color:var(--a);border-radius:50%;animation:s .8s linear infinite}
.spin[hidden]{display:none}@keyframes s{to{transform:rotate(1turn)}}
@media(prefers-reduced-motion:reduce){.spin{animation-duration:3s}}

/* pencere */
dialog{margin:auto;background:var(--surf);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:0;width:min(460px,92vw);max-height:90vh;overflow:auto}
dialog::backdrop{background:#0008}
dialog h3{font-size:16px;font-weight:600;padding:20px 22px 0}
dialog form{padding:6px 22px 20px}
dialog label{display:block;color:var(--mute);font-size:12.5px;margin-top:12px}
dialog [hidden]{display:none}
dialog .trio{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
dialog .duo{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
dialog details.hw{margin-top:14px;border:1px solid var(--line);border-radius:8px;padding:8px 12px}
dialog details.hw summary{cursor:pointer;font-size:13px;font-weight:600;color:var(--text);user-select:none}
dialog .bar{justify-content:flex-end;margin:22px 0 0}

@media(max-width:760px){body{display:block;height:auto}aside{border-right:0;border-bottom:1px solid var(--line)}main{display:block}.scroll{padding:20px 16px}}
</style><body class="__ONBOARD__">
<aside>
<div class="brand"><span class="mark"></span>ZeroVM</div>
<button class="primary wide" data-i="plus" onclick="newVM()">Yeni sistem</button>
<input id="q" type="search" placeholder="Sistem ara" aria-label="Sistem ara" oninput="draw()">
<div id="list"></div>
<nav class="foot">
 <div class="lbl">Yedekten geri yükle</div>
 <div class="restore"><select id="bk" aria-label="Yedek"></select><button onclick="restoreBk()" data-i="undo">Yükle</button></div>
 <button class="nav" data-i="folder" onclick="act('open_home')">ZeroVM klasörü</button>
 <button class="nav" data-i="up" onclick="act('fetch_icons')">Logoları indir</button>
 <button class="nav" data-i="disc" onclick="act('open_icons')">Logo klasörü</button>
 <button class="nav" data-i="trash" onclick="ask('Tüm logolar silinecek (harf rozetine dönülür).')&&act('delete_icons')">Logoları sil</button>
 <button class="nav" data-i="chart" onclick="act('stats')">Kaynak kullanımı</button>
 <button class="nav" data-i="sliders" onclick="appSettings()">Ayarlar</button>
 <button class="nav danger" data-i="trash" onclick="ask('ZeroVM klasöründeki her şey silinecek: sistemler, diskler, anlık görüntüler, paylaşılan dosyalar, yedekler ve logolar!')&&act('uninstall')">Tamamen kaldır</button>
 <button class="nav" data-i="power" onclick="act('quit')">Çıkış</button>
</nav>
</aside>
<main><div class="scroll"><div id="view"></div></div>
<details id="con" open><summary>Günlük<i id="busy" class="spin" hidden></i><span class="sp"></span><button type="button" class="ghost" style="padding:2px 8px;font-size:12px" onclick="event.preventDefault();event.stopPropagation();act('clear_log')">Temizle</button></summary><div id="pbar" class="pbar" hidden><div class="pbar-meta"><span id="pbar-lbl"></span><span id="pbar-pct"></span></div><div class="pbar-track"><div id="pbar-fill" class="pbar-fill"></div></div></div><pre id="log"></pre></details></main>
<div id="welcome-screen" hidden></div>
<dialog id="dlg"></dialog>
<script>
const T=new URLSearchParams(location.search).get('token'),$=i=>document.getElementById(i);
const LANG="__LANG__";
const EN_JS={"Temizle": "Clear","Bilgisayarı Yeniden Başlat": "Restart Computer","Bilgisayar yeniden başlatılacak.": "The computer will be restarted.","Kurulum Dizini (isteğe bağlı)": "Install Directory (optional)","Varsayılan": "Default","Akıcı": "Smooth","Yavaş (KVM kapalı / düşük kaynak)": "Slow (KVM off / low resources)","Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)": "Limited (16 GB+ RAM & Vulkan GPU recommended)","Genel Ayarlar": "General Settings","Varsayılan RAM (GB)": "Default RAM (GB)","Varsayılan CPU": "Default CPU","Başlangıç Web Portu": "Base Web Port","Bağımlılıkları Kontrol Et / Kur": "Check / Install Dependencies","ZeroVM Karşılama ve İlk Kurulum": "ZeroVM Welcome & First-Time Setup","Sistem Özellikleri": "System Specifications","Gerekli Programlar ve Bağımlılıklar": "Required Programs & Dependencies","Akıcı Çalışacak Sanal Makineler": "Smoothly Supported Virtual Machines","Kurulum Konumu": "Installation Directory","ZeroVM Klasörü": "ZeroVM Folder","Klasör Seç...": "Browse...","Eksikleri Kur ve Başla": "Install Missing & Start","Başla": "Start","Kurulum tamamlandığında bu ekran bir daha gösterilmez.": "Once setup completes, this screen will not be shown again.","Yenile": "Refresh","Dil": "Language","İşletim Sistemi": "Operating System","Ekran Kartı": "Graphics (GPU)","Sanallaştırma": "Virtualization","AKTİF": "ACTIVE","KAPALI": "OFF","Bilinmiyor": "Unknown","Yeni sistem": "New system","Sistem ara": "Search systems","Yedekten geri yükle": "Restore from backup","Yedek": "Backup","Yükle": "Restore","ZeroVM klasörü": "ZeroVM folder","Logoları indir": "Download logos","Logo klasörü": "Logo folder","Logoları sil": "Delete logos","Kaynak kullanımı": "Resource usage","Ortamı kur": "Set up environment","Tamamen kaldır": "Uninstall completely","Çıkış": "Exit","Günlük": "Log","Henüz sistem yok.": "No systems yet.","Eşleşen sistem yok.": "No matching systems.","Henüz sistem yok": "No systems yet","Bir işletim sistemi seçerek ilk sanal makinenizi kurun.": "Install your first virtual machine by choosing an operating system.","Çalışıyor": "Running","Duraklatıldı": "Paused","Yeniden başlıyor": "Restarting","Kapalı": "Off","Başlat": "Start","Kapat": "Shut down","Yeniden başlat": "Restart","Devam ettir": "Resume","Duraklat": "Pause","Zorla kapat": "Force shut down","Donanım": "Hardware","Ayarlar": "Settings","Bellek": "Memory","İşlemci": "Processor","Portlar": "Ports","Yönlendirme": "Forwarding","yok": "none","Not": "Note","Anlık görüntüler": "Snapshots","Görüntü al": "Take snapshot","Henüz anlık görüntü yok.": "No snapshots yet.","Geri dön": "Revert","Sil": "Delete","Dosya paylaşımı": "File sharing","Klasörü aç": "Open folder","Dosyaları buraya bırakın": "Drop files here","Dosya seç": "Choose files","İndir": "Download","Araçlar": "Tools","Klonla": "Clone","Yedek al": "Back up","Günlükleri göster": "Show logs","Depolama klasörü": "Storage folder","İmajı güncelle": "Update image","ISO temizle": "Clean up ISO","Sistemi sil": "Delete system","Vazgeç": "Cancel","Kaydet": "Save","Oluştur": "Create","Ad": "Name","Yönlendirme (2222:22)": "Forwarding (2222:22)","Paylaşım": "Sharing","Açık": "On","Platform": "Platform","Özel ISO": "Custom ISO","Sürüm": "Version","Sistem adı": "System name","ISO bağlantısı (URL)": "ISO link (URL)","Web portu": "Web port","RDP portu": "RDP port","VNC portu": "VNC port","Yedek yok": "No backups","Yedek yok.": "No backups.","Anlık görüntü adı": "Snapshot name","Klonun adı": "Name of the clone","Klon": "Clone","ZeroVM kapatıldı. Sekmeyi kapatabilirsiniz.": "ZeroVM has been shut down. You can close this tab.",
"QEMU Donanım": "QEMU Hardware",
"QEMU Donanım Türleri": "QEMU Hardware Types",
"Disk Denetleyici": "Disk Controller",
"Ekran Kartı (VGA)": "Graphics (VGA)",
"Ağ Kartı (NIC)": "Network Adapter (NIC)",
"Önyükleme (Boot)": "Boot Mode",
"Makine / Yonga Seti": "Machine / Chipset",
"CPU Türü": "CPU Type",
"USB Denetleyici": "USB Controller",
"Ses Kartı": "Sound Card",
"Ek QEMU Argümanları": "Extra QEMU Arguments",
"Otomatik / Varsayılan": "Auto / Default"," Devam edilsin mi?": " Continue?","için işlem yapılacak.": "will be affected.","ZeroVM klasöründeki her şey silinecek: sistemler, diskler, anlık görüntüler, paylaşılan dosyalar, yedekler ve logolar!": "Everything in the ZeroVM folder will be deleted: systems, disks, snapshots, shared files, backups and logos!","Tüm logolar silinecek (harf rozetine dönülür).": "All logos will be deleted (letter badges return).","Zorla kapatmak veri kaybettirebilir.": "Forcing a shutdown may cause data loss.","Kurulum tamamen bittiyse silin.": "Delete only if the installation has fully finished.","Sistem ve anlık görüntüleri silinecek.": "The system and its snapshots will be deleted."};
const t=s=>LANG==='en'&&EN_JS[s]!==undefined?EN_JS[s]:s;
const RX=[[/^(\d+) çekirdek$/,'$1 cores'],[/^([\d.]+) GB kullanılıyor, (\d+) GB ayrıldı$/,'$1 GB used, $2 GB allocated']];
function trDom(root){
 if(LANG!=='en')return;
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),list=[];
 while(w.nextNode())list.push(w.currentNode);
 for(const n of list){const p=n.parentNode;if(!p||['PRE','SCRIPT','STYLE','TEXTAREA'].includes(p.nodeName))continue;
  const raw=n.nodeValue,s=raw.trim();if(!s)continue;
  let r=EN_JS[s];if(r===undefined)for(const [re,to] of RX)if(re.test(s)){r=s.replace(re,to);break}
  if(r!==undefined)n.nodeValue=raw.replace(s,r)}
 root.querySelectorAll('[placeholder],[title],[aria-label]').forEach(e=>['placeholder','title','aria-label'].forEach(a=>{const v=e.getAttribute(a);if(v!==null&&EN_JS[v]!==undefined)e.setAttribute(a,EN_JS[v])}))}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const ST={running:'Çalışıyor',paused:'Duraklatıldı',restarting:'Yeniden başlıyor'};
const P={
 play:'<polygon points="7 4 20 12 7 20 7 4"/>',stop:'<rect x="5" y="5" width="14" height="14" rx="2"/>',
 refresh:'<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',pause:'<rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/>',
 monitor:'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
 sliders:'<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
 copy:'<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
 save:'<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',up:'<path d="M12 15V4M7 9l5-5 5 5M4 21h16"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',camera:'<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
 folder:'<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 trash:'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',term:'<path d="M4 17l6-5-6-5M12 19h8"/>',
 chart:'<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',power:'<path d="M12 3v9M6.4 6.4a8 8 0 1 0 11.2 0"/>',
 undo:'<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',box:'<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
 disc:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/>',drive:'<rect x="3" y="14" width="18" height="6" rx="2"/><path d="M3 14l3-9h12l3 9M7 17h.01"/>'};
const ic=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${P[n]}</svg>`;
const LG={macos:['#8a93a6','M'],windows:['#2d7fd3','W'],android:['#3ddc84','A'],ios:['#111827','iOS'],ubuntu:['#e2622a','U'],ubuntus:['#e2622a','U'],kubuntu:['#2f8fd0','K'],xubuntu:['#4a6fd8','X'],
 mint:['#6bb34a','M'],zorin:['#2f9fd8','Z'],debian:['#c2335a','D'],fedora:['#3c6eb4','F'],arch:['#2a9ad4','A'],cachy:['#2fb5a0','C'],manjaro:['#35b57a','M'],
 gentoo:['#7a6bb8','G'],nixos:['#5277c3','N'],kali:['#3a6ea5','K'],tails:['#8a63d2','T'],suse:['#4fae3c','S'],mx:['#6b7686','MX'],alma:['#2f8f9d','A'],
 rocky:['#10b981','R'],centos:['#9a52c0','C'],slack:['#5c6aa0','S'],alpine:['#2377bd','A'],zima:['#3b82f6','Z'],freebsd:['#c4343c','F'],openbsd:['#d9a21b','O'],netbsd:['#e67e22','N']};
const osi=(id,name,fam,cls='',inner='')=>{const k=String(id).replace(/_klon\d+$/,'').replace(/^[a-z]+_/,'');
 const [c,t]=(fam==='macos'||fam==='windows'||fam==='android'||fam==='ios'?LG[fam]:fam==='custom'?null:LG[k])||['#7b8494',String(name||'?').trim().charAt(0).toUpperCase()];
 const ik=fam==='macos'||fam==='windows'||fam==='android'||fam==='ios'?fam:k,img=(S.icons||[]).includes(ik)?`<img src="/icon?token=${T}&key=${encodeURIComponent(ik)}&v=${S.iconv||0}" alt="" onload="this.parentNode.classList.add('has')" onerror="this.remove()">`:'';
 return `<span class="osi ${cls}" style="--c:${c}">${esc(t)}${img}${inner}</span>`};
document.querySelectorAll('[data-i]').forEach(e=>e.insertAdjacentHTML('afterbegin',ic(e.dataset.i)));
document.documentElement.lang=LANG;trDom(document.body);
let S={vms:[],catalog:[],backups:[]},sel=null,last='';
const ask=m=>confirm(t(m)+t(' Devam edilsin mi?'));
async function setLang(l){if(await act('set_lang',{lang:l}))location.reload()}
async function api(url,opt={}){const r=await fetch(url,{...opt,headers:{'X-Token':T}});const j=await r.json();if(!r.ok)throw Error(j.error);return j}
async function pickHome(targetId='w-home',applyHome=true){try{const el=$(targetId);const r=await api('/api/action',{method:'POST',body:JSON.stringify({action:'pick_home',id:null,data:{current:el?.value||'',apply:applyHome}})});if(r.path&&el)el.value=r.path;if(applyHome)poll()}catch(e){alert(e.message)}}
async function act(action,data,id=sel){return api('/api/action',{method:'POST',body:JSON.stringify({action,id:['create','restore','stats','setup','save_app_settings','welcome_install','refresh_welcome','pick_home','clear_log','reboot_pc','uninstall','quit','open_backups','open_home','open_icons','fetch_icons','delete_icons','set_lang'].includes(action)?null:id,data})}).then(r=>{if(action==='quit'){document.body.className='bye';document.body.textContent=t('ZeroVM kapatıldı. Sekmeyi kapatabilirsiniz.');return true}poll();return true}).catch(e=>{alert(e.message);return false})}
async function poll(){try{S=await api('/api/state');draw()}catch(e){}}
function named(action,title,value){const n=prompt(t(title),value);if(n)act(action,{name:n})}
function restoreBk(){$('bk').value?act('restore',{name:$('bk').value}):alert(t('Yedek yok.'))}
const panel=(title,action,body,attrs='')=>`<section class="panel" ${attrs}><header><h3>${title}</h3>${action}</header><div class="body">${body}</div></section>`;
function drawProg(p,prefix='pbar'){const box=$(prefix);if(!box)return;if(!p||!p.active){box.hidden=true;return}box.hidden=false;$(prefix+'-lbl').textContent=p.label||'';$(prefix+'-pct').textContent=p.total_mb>0?`${p.pct}% (${p.done_mb} / ${p.total_mb} MB)`:`${p.done_mb} MB`;$(prefix+'-fill').style.width=(p.total_mb>0?p.pct:35)+'%'}
function draw(){draw0();trDom(document.body)}
function draw0(){
 $('log').textContent=S.log;$('log').scrollTop=1e9;$('busy').hidden=!S.busy;
 drawProg(S.progress,'pbar');drawProg(S.progress,'w-pbar');
 if($('w-log')){$('w-log').textContent=S.log;$('w-log').scrollTop=1e9}
 document.querySelectorAll('button').forEach(b=>b.disabled=S.busy);
 const key=JSON.stringify([S.first_run,S.welcome,S.vms,S.backups,S.busy,sel,$('q').value,S.icons,S.iconv]);if(key===last)return;last=key;
 document.body.classList.toggle('onboard',!!S.first_run);
 $('welcome-screen').hidden=!S.first_run;
 if(S.first_run&&S.welcome){
  const w=S.welcome,sp=w.specs,allOk=w.deps.every(d=>d.ok);
  const depRows=w.deps.map(d=>`<div class="item"><span>${esc(d.name)}</span><strong style="color:${d.ok?'#22c55e':'#ef4444'}">${d.ok?'✓':'✗'}</strong></div>`).join('');
  const recRows=w.recs.map(r=>`<div class="item"><span>${esc(r.name)}</span><small style="color:${r.ok?'#22c55e':'#f59e0b'}">${r.ok?'✓':'!'} ${esc(t(r.note))}</small></div>`).join('');
  $('welcome-screen').innerHTML=`<div class="top"><div class="brand" style="padding:0"><span class="mark"></span>ZeroVM</div><div><h2>ZeroVM Karşılama ve İlk Kurulum</h2><div class="sub"><span>Kurulum tamamlandığında bu ekran bir daha gösterilmez.</span></div></div><span class="sp"></span><select id="lang" aria-label="Dil / Language" onchange="setLang(this.value)"><option value="tr">Türkçe</option><option value="en">English</option></select><button class="ghost" onclick="act('refresh_welcome')">${ic('refresh')}Yenile</button></div>
  <div class="cols">
   ${panel('Sistem Özellikleri','',`<dl class="kv"><dt>İşletim Sistemi</dt><dd>${esc(sp.os)}</dd><dt>İşlemci</dt><dd>${esc(sp.cpu_name)} (${sp.cpu_cores})</dd><dt>Bellek</dt><dd>${sp.ram_gb} GB</dd><dt>Ekran Kartı</dt><dd>${esc(sp.gpu_name==='Bilinmiyor'?t('Bilinmiyor'):sp.gpu_name)}</dd><dt>Sanallaştırma</dt><dd>${sp.kvm?t('AKTİF'):t('KAPALI')}</dd></dl>`)}
   ${panel('Gerekli Programlar ve Bağımlılıklar','',depRows)}
   ${panel('Akıcı Çalışacak Sanal Makineler','',recRows)}
   ${panel('Kurulum Konumu','',`<label style="display:block;margin:8px 0">ZeroVM Klasörü<div style="display:flex;gap:8px;margin-top:6px"><input id="w-home" value="${esc(sp.home_dir)}" style="flex:1;margin:0"><button type="button" onclick="pickHome()">${ic('folder')}Klasör Seç...</button></div></label><div class="bar" style="margin:12px 0 0"><button class="primary" onclick="act('welcome_install',{home_dir:$('w-home').value})">${ic('play')}${allOk?'Başla':'Eksikleri Kur ve Başla'}</button>${w.need_reboot?`<button class="ghost" onclick="ask('Bilgisayar yeniden başlatılacak.')&&act('reboot_pc')">${ic('refresh')}Bilgisayarı Yeniden Başlat</button>`:''}</div>`)}
  </div>
  <div id="w-pbar" class="pbar" hidden><div class="pbar-meta"><span id="w-pbar-lbl"></span><span id="w-pbar-pct"></span></div><div class="pbar-track"><div id="w-pbar-fill" class="pbar-fill"></div></div></div>
  <pre id="w-log">${esc(S.log)}</pre>`;
  drawProg(S.progress,'w-pbar');
  $('lang').value=LANG;
  document.querySelectorAll('button').forEach(x=>x.disabled=S.busy);return
 }
 if(!S.vms.some(v=>v.id===sel))sel=S.vms[0]?.id??null;
 $('bk').innerHTML=S.backups.length?S.backups.map(b=>`<option>${esc(b)}</option>`).join(''):'<option value="">Yedek yok</option>';
 const shown=S.vms.filter(v=>v.name.toLowerCase().includes($('q').value.toLowerCase()));
 $('list').innerHTML=shown.length?shown.map(v=>`<div class="vm ${v.id===sel?'on':''}" data-id="${esc(v.id)}" tabindex="0">${osi(v.id,v.name,v.family,'','<i class="dot '+esc(v.state)+'"></i>')}<div><b>${esc(v.name)}</b><small><span>${ST[v.state]||'Kapalı'}</span><span>${v.cfg.ram_gb} GB</span></small></div></div>`).join(''):`<p class="empty">${S.vms.length?'Eşleşen sistem yok.':'Henüz sistem yok.'}</p>`;
 document.querySelectorAll('.vm').forEach(d=>{d.onclick=()=>{sel=d.dataset.id;draw()};d.onkeydown=e=>{if(e.key==='Enter')d.click()}});
 const v=S.vms.find(x=>x.id===sel);
 if(!v){$('view').innerHTML=`<div class="welcome"><h2>Henüz sistem yok</h2><p>Bir işletim sistemi seçerek ilk sanal makinenizi kurun.</p><button class="primary" onclick="newVM()">${ic('plus')}Yeni sistem</button></div>`;document.querySelectorAll('button').forEach(x=>x.disabled=S.busy);return}
 const c=v.cfg,b=(a,t,k='',i='')=>`<button class="${k}" onclick="act('${a}')">${i?ic(i):''}${t}</button>`;
 const snaps=v.snapshots.length?v.snapshots.map((n,i)=>`<div class="item"><span>${esc(n)}</span><span class="acts"><button class="ico" title="Geri dön" aria-label="Geri dön" onclick="snap('snap_restore',${i})">${ic('undo')}</button><button class="ico danger" title="Sil" aria-label="Sil" onclick="snap('snap_delete',${i})">${ic('trash')}</button></span></div>`).join(''):'<p class="empty">Henüz anlık görüntü yok.</p>';
 const files=v.files.map(n=>`<div class="item"><span>${esc(n)}</span><a class="btn ico" title="İndir" aria-label="İndir" href="/download?token=${T}&id=${encodeURIComponent(v.id)}&name=${encodeURIComponent(n)}">${ic('save')}</a></div>`).join('');
 $('view').innerHTML=`<div class="head">${osi(v.id,v.name,v.family,'lg')}<div><h2>${esc(v.name)}</h2><div class="sub"><span class="badge"><span class="dot ${esc(v.state)}"></span>${ST[v.state]||'Kapalı'}</span><span class="path">${esc(v.path)}</span></div></div></div>
 <div class="bar">${b('web','Başlat','primary','play')}${v.family==='ios'?b('rdp','Safe Mode','','monitor'):b('rdp','RDP / VNC','','monitor')}${b('stop','Kapat','','stop')}${b('restart','Yeniden başlat','','refresh')}${v.family==='ios'?'':(v.state==='paused'?b('unpause','Devam ettir','','play'):b('pause','Duraklat','','pause'))}<span class="sp"></span>
 <button class="ghost danger" onclick="ask('Zorla kapatmak veri kaybettirebilir.')&&act('kill')">${ic('power')}Zorla kapat</button></div>
 <div class="cols">
 ${panel('Donanım',`<button class="ghost" onclick="settings()">${ic('sliders')}Ayarlar</button>`,`<dl class="kv"><dt>Bellek</dt><dd>${c.ram_gb} GB</dd><dt>İşlemci</dt><dd>${c.cpu_cores} çekirdek</dd><dt>Disk</dt><dd>${v.size} GB kullanılıyor, ${c.disk_gb} GB ayrıldı</dd><dt>QEMU Donanım</dt><dd class="mono">${esc(v.hw_summary||t('Varsayılan'))}</dd><dt>Portlar</dt><dd class="ports"><span>Web <code>${c.web_port}</code></span><span>RDP <code>${c.rdp_port}</code></span><span>VNC <code>${c.vnc_port}</code></span></dd><dt>Yönlendirme</dt><dd class="mono">${esc(c.extra_ports||'yok')}</dd><dt>Not</dt><dd>${esc(c.notes||'yok')}</dd></dl>`)}
 ${panel('Anlık görüntüler',`<button class="ghost" onclick="named('snap_take','Anlık görüntü adı',new Date().toLocaleDateString(LANG))">${ic('camera')}Görüntü al</button>`,snaps)}
 ${panel('Dosya paylaşımı',`<button class="ghost" onclick="act('open_shared')">${ic('folder')}Klasörü aç</button>`,`${files}<div class="drop">Dosyaları buraya bırakın<br><label class="btn">${ic('up')}Dosya seç<input type="file" multiple onchange="upload(this.files)"></label></div><small class="help">${esc(v.help)}</small>`,'id="drop"')}
 </div>
 <div class="tools"><div class="lbl">Araçlar</div><div class="bar"><button onclick="named('clone','Klonun adı',t('Klon'))">${ic('copy')}Klonla</button>${b('backup','Yedek al','','save')}${b('logs','Günlükleri göster','','term')}${b('open_storage','Depolama klasörü','','drive')}${b('update','İmajı güncelle','','refresh')}<button onclick="ask('Kurulum tamamen bittiyse silin.')&&act('cleanup')">${ic('disc')}ISO temizle</button><span class="sp"></span><button class="ghost danger" onclick="ask('Sistem ve anlık görüntüleri silinecek.')&&act('delete')">${ic('trash')}Sistemi sil</button></div></div>`;
 const d=$('drop');d.ondragover=e=>{e.preventDefault();d.classList.add('over')};d.ondragleave=()=>d.classList.remove('over');d.ondrop=e=>{e.preventDefault();d.classList.remove('over');upload(e.dataTransfer.files)};
 document.querySelectorAll('button').forEach(x=>x.disabled=S.busy)}
function snap(a,i){const n=S.vms.find(v=>v.id===sel).snapshots[i];if(ask(`'${n}' ${t('için işlem yapılacak.')}`))act(a,{name:n})}
async function upload(files){const id=sel;for(const f of files){try{await api(`/upload?id=${encodeURIComponent(id)}&name=${encodeURIComponent(f.name)}`,{method:'POST',body:f})}catch(e){alert(e.message)}}poll()}
function form(title,fields,save,ok='Kaydet'){const d=$('dlg');d.innerHTML=`<h3>${title}</h3><form method="dialog">${fields}<div class="bar"><button class="ghost" value="no" formnovalidate>Vazgeç</button><button class="primary" value="ok">${ok}</button></div></form>`;
 trDom(d);d.returnValue='';d.onclose=()=>{if(d.returnValue==='ok')save(Object.fromEntries(new FormData(d.querySelector('form'))))};d.showModal()}
const inp=(n,t,v='')=>`<label>${t}<input name="${n}" value="${esc(v)}"></label>`,trio=(...a)=>`<div class="trio">${a.join('')}</div>`,duo=(...a)=>`<div class="duo">${a.join('')}</div>`;
function qemuHwFields(cfg={}){const hw=S.qemu_hw||[];
 const selH=(k,l,opts)=>`<label>${t(l)}<select name="${k}">${opts.map(o=>`<option value="${esc(o)}" ${(cfg[k]||'')===o?'selected':''}>${o?esc(o):t('Otomatik / Varsayılan')}</option>`).join('')}</select></label>`;
 const rows=[];for(let i=0;i<hw.length;i+=2){const a=hw[i],b=hw[i+1];rows.push(b?duo(selH(a.key,a.label,a.options),selH(b.key,b.label,b.options)):selH(a.key,a.label,a.options))}
 return `<details class="hw"><summary>${t('QEMU Donanım Türleri')}</summary>${rows.join('')}${inp('qemu_args',t('Ek QEMU Argümanları'),cfg.qemu_args||'')}</details>`;
}
function appSettings(){const st=S.app_settings||{};
 form('Genel Ayarlar',
  `<label>Dil / Language<select name="lang"><option value="tr" ${LANG==='tr'?'selected':''}>Türkçe</option><option value="en" ${LANG==='en'?'selected':''}>English</option></select></label>`+
  `<label>ZeroVM Klasörü<div style="display:flex;gap:8px;margin-top:4px"><input id="app-home" name="home_dir" value="${esc(st.home_dir||'')}" style="flex:1;margin:0"><button type="button" onclick="pickHome('app-home')">${ic('folder')}Klasör Seç...</button></div></label>`+
  trio(inp('default_ram','Varsayılan RAM (GB)',st.default_ram||''),inp('default_cpu','Varsayılan CPU',st.default_cpu||''),inp('default_port','Başlangıç Web Portu',st.default_port||8006))+
  `<div class="bar" style="margin:12px 0 0"><button type="button" class="ghost" onclick="$('dlg').close();act('setup')">${ic('box')}Bağımlılıkları Kontrol Et / Kur</button></div>`,
  async x=>{const prev=LANG;if(await act('save_app_settings',x)&&x.lang!==prev)location.reload()});
}
function settings(){const v=S.vms.find(x=>x.id===sel),c=v.cfg;form('Ayarlar',inp('label','Ad',v.name)+inp('notes','Not',c.notes||'')+trio(inp('ram_gb','RAM (GB)',c.ram_gb),inp('cpu_cores','CPU',c.cpu_cores),inp('disk_gb','Disk (GB)',c.disk_gb))+trio(inp('web_port','Web portu',c.web_port),inp('rdp_port','RDP portu',c.rdp_port),inp('vnc_port','VNC portu',c.vnc_port))+inp('extra_ports','Yönlendirme (2222:22)',c.extra_ports||'')+`<label>Paylaşım<select name="shared"><option value="1">Açık</option><option value="" ${c.shared===false?'selected':''}>Kapalı</option></select></label>`+qemuHwFields(c),x=>act('settings',{...x,shared:!!x.shared}))}
function newVM(){const F={macos:'macOS',windows:'Windows',linux:'Linux',bsd:'BSD',android:'Android',ios:'iOS'};
 const st=S.app_settings||{};
 const fams=Object.entries(F).filter(([k])=>S.catalog.some(i=>i.family===k));
 const opts=k=>S.catalog.filter(i=>i.family===k).map(i=>`<option value="${i.key}">${esc(i.name)}</option>`).join('');
 form('Yeni sistem',`<label>Platform<select name="family">${fams.map(([k,t])=>`<option value="${k}">${t}</option>`).join('')}<option value="custom">Özel ISO</option></select></label>
 <div id="nv-std"><label>Sürüm<div class="pick"><span id="nv-ic"></span><select name="os">${fams.length?opts(fams[0][0]):''}</select></div></label></div>
 <div id="nv-custom" hidden>${inp('name','Sistem adı')+inp('url','ISO bağlantısı (URL)')}</div>`+
 `<label>Kurulum Dizini (isteğe bağlı)<div style="display:flex;gap:8px;margin-top:4px"><input id="nv-dir" name="storage_dir" placeholder="Varsayılan" style="flex:1;margin:0"><button type="button" onclick="pickHome('nv-dir',false)">${ic('folder')}Klasör Seç...</button></div></label>`+
 trio(inp('ram_gb','RAM (GB)',st.default_ram||Math.max(2,Math.min(8,S.host.ram>>1))),inp('cpu_cores','CPU',st.default_cpu||Math.max(1,Math.min(4,S.host.cpu>>1))),inp('disk_gb','Disk (GB)',64))+qemuHwFields({}),
 x=>act('create',{...x,os:x.family==='custom'?'custom':x.os}),'Oluştur');
 const d=$('dlg'),fam=d.querySelector('[name=family]'),os=d.querySelector('[name=os]'),disk=d.querySelector('[name=disk_gb]');
 const sync=()=>{const i=S.catalog.find(c=>c.key===os.value);if(i){disk.value=i.disk;$('nv-ic').innerHTML=osi(i.id,i.name,i.family);for(const k of ['disk_type','vga','boot_mode']){const el=d.querySelector(`[name=${k}]`);if(el)el.value=i[k]||''}}};
 fam.onchange=()=>{const c=fam.value==='custom';$('nv-std').hidden=c;$('nv-custom').hidden=!c;if(!c){os.innerHTML=opts(fam.value);sync()}else{for(const k of ['disk_type','vga','boot_mode']){const el=d.querySelector(`[name=${k}]`);if(el)el.value=''}}};
 os.onchange=sync;fam.onchange()}
let _pt=null;async function poll(){try{S=await api('/api/state');draw()}catch(e){}clearTimeout(_pt);_pt=setTimeout(poll,S.busy?700:3000)}poll();
</script></html>"""


# ---------------- Web arayüzü ----------------

TOKEN = secrets.token_urlsafe(24)
LOCK = threading.Lock()
JOB = {"busy": False}
PROGRESS = {"active": False, "label": "", "pct": 0, "done_mb": 0, "total_mb": 0}
LOG = []


class LogWriter:
    def write(self, text):
        LOG.append(text)
        del LOG[:-600]

    def flush(self):
        pass


def docker_cmd():
    cmd = get_docker_cmd()
    return ["sudo", "-n", "docker"] if cmd[0] == "sudo" else cmd


def has_kvm():
    if os.name == "nt":
        return check_windows_kvm()
    if sys.platform == "darwin":
        return check_docker_kvm()
    return os.path.exists("/dev/kvm")


def run_job(func):
    """Aynı anda tek uzun işlem çalışır."""
    with LOCK:
        if JOB["busy"]:
            raise ValueError(tr('Başka bir işlem sürüyor.'))
        JOB["busy"] = True

    def work():
        try:
            func()
        except Exception as e:
            print(f"\n[!] Hata: {e}")
        finally:
            JOB["busy"] = False

    threading.Thread(target=work, daemon=True).start()


def find_vm(vm_id):
    for vm in get_installed_vms(*get_host_specs()):
        if get_vm_id(vm) == vm_id:
            return vm
    raise ValueError(tr('Sistem bulunamadı.'))


def list_icons():
    """{anahtar: değişiklik zamanı} ; dosya adı (uzantısız) anahtardır: windows, macos, ubuntu, debian..."""
    found = {}
    try:
        for n in os.listdir(ICON_ROOT):
            stem, ext = os.path.splitext(n)
            path = os.path.join(ICON_ROOT, n)
            if ext.lower() in ICON_EXTS and re.fullmatch(r"[a-z0-9_-]+", stem.lower()) \
                    and os.path.isfile(path) and not os.path.islink(path):
                found.setdefault(stem.lower(), int(os.path.getmtime(path)))
    except OSError:
        pass
    return found


def find_icon(key):
    if not re.fullmatch(r"[a-z0-9_-]+", key or ""):
        return None
    for n in os.listdir(ICON_ROOT) if os.path.isdir(ICON_ROOT) else []:
        stem, ext = os.path.splitext(n)
        path = os.path.join(ICON_ROOT, n)
        if stem.lower() == key and ext.lower() in ICON_EXTS and os.path.isfile(path) and not os.path.islink(path):
            return path
    return None


# Logo kaynakları (sırayla denenir; ilk bulunan kullanılır). Bulunamayan olursa harf rozeti kalır.
_SI = "https://cdn.simpleicons.org/"
_FA = "https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free/svgs/brands/"
_DEV = "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/"
ICON_SOURCES = {
    "macos": [_SI + "apple", _FA + "apple.svg"],
    "ios": [_SI + "ios", _SI + "apple", _FA + "apple.svg"],
    "android": [_SI + "android", _FA + "android.svg"],
    "windows": [_DEV + "windows11/windows11-original.svg", _DEV + "windows8/windows8-original.svg",
                _FA + "windows.svg", _SI + "windows11", _SI + "windows"],
    "ubuntu": [_SI + "ubuntu"], "ubuntus": [_SI + "ubuntu"], "kubuntu": [_SI + "kubuntu"], "xubuntu": [_SI + "xubuntu"],
    "mint": [_SI + "linuxmint"], "zorin": [_SI + "zorin", _SI + "zorinos"], "debian": [_SI + "debian"],
    "fedora": [_SI + "fedora"], "arch": [_SI + "archlinux"], "cachy": [_SI + "cachyos"], "manjaro": [_SI + "manjaro"],
    "gentoo": [_SI + "gentoo"], "nixos": [_SI + "nixos"], "kali": [_SI + "kalilinux"], "tails": [_SI + "tails"],
    "suse": [_SI + "opensuse"], "mx": [_SI + "mxlinux"], "alma": [_SI + "almalinux"], "rocky": [_SI + "rockylinux"],
    "centos": [_SI + "centos"], "slack": [_SI + "slackware"], "alpine": [_SI + "alpinelinux"],
    "zima": [_SI + "zimaos", _SI + "casaos"], "freebsd": [_SI + "freebsd"], "openbsd": [_SI + "openbsd"],
    "netbsd": [_SI + "netbsd"],
}
ICON_FILL = {"windows": "0078d4"}   # rengi olmayan (tek renkli) logolara verilir
ICON_NEUTRAL = "9aa3b0"             # koyu renkler koyu temada görünmez; bunun yerine açık gri


def _prepare_svg(data, key):
    if b"<svg" not in data[:2000]:
        raise ValueError("SVG değil")
    if b"fill=" not in data:  # renksiz logo: siyah çizilirdi
        fill = ICON_FILL.get(key, ICON_NEUTRAL).encode()
        data = data.replace(b"<svg", b'<svg fill="#' + fill + b'"', 1)

    def lighten(m):
        r, g, b = (int(m[1][i:i + 2], 16) for i in (0, 2, 4))
        return b'fill="#' + ICON_NEUTRAL.encode() + b'"' if 0.299 * r + 0.587 * g + 0.114 * b < 70 else m[0]
    return re.sub(rb'fill="#([0-9a-fA-F]{6})"', lighten, data)


def fetch_icons():
    """Eksik logoları indirir; var olanlara dokunmaz."""
    os.makedirs(ICON_ROOT, exist_ok=True)
    have, ok, missing = list_icons(), 0, []
    print("[*] Logolar indiriliyor...")
    for key, urls in ICON_SOURCES.items():
        if key in have:
            continue
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ZeroVM"})
                with _urlopen(req, timeout=15) as r:
                    data = _prepare_svg(r.read(300_000), key)
                with open(os.path.join(ICON_ROOT, key + ".svg"), "wb") as f:
                    f.write(data)
                ok += 1
                break
            except (OSError, ValueError, http.client.HTTPException):
                continue
        else:
            missing.append(key)
    print(f"[+] {ok} logo indirildi." + (tr(' Bulunamayanlar (harf rozeti kalır): {}').format(', '.join(missing)) if missing else ""))
    if missing and ok == 0:
        print(tr('[i] Hiç logo inmediyse internet bağlantısını kontrol edin.'))


def delete_icons():
    count = len(list_icons())
    remove_tree(ICON_ROOT)
    print(f"[+] {count} logo silindi." if not os.path.lexists(ICON_ROOT) else tr('[!] Logo klasörü silinemedi.'))


_WELCOME_CACHE = {}


def _wsl_qemu_ready(distro):
    if not distro:
        return False
    try:
        res = subprocess.run(
            ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c",
             "command -v qemu-system-x86_64 >/dev/null && command -v qemu-img >/dev/null && command -v websockify >/dev/null && test -d /usr/share/novnc"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10
        )
        return res.returncode == 0
    except Exception:
        return False


def get_detailed_specs():
    system, distro = get_os_info()
    cpu_cores, ram_gb = get_host_specs()
    os_label = f"{system.upper()} ({distro.capitalize()})"
    cpu_name = platform.processor() or "x86_64"
    gpu_name = "Bilinmiyor"
    if os.name == "nt":
        try:
            ver = sys.getwindowsversion()
            os_label = f"Windows {'11' if ver.build >= 22000 else '10'} ({platform.machine()})"
        except Exception:
            pass
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                cpu_name = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except Exception:
            pass
        try:
            import winreg
            gpus = []
            cls_key = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls_key) as ck:
                for idx in range(8):
                    try:
                        sub = winreg.EnumKey(ck, idx)
                        if not sub.isdigit():
                            continue
                        with winreg.OpenKey(ck, sub) as sk:
                            desc = winreg.QueryValueEx(sk, "DriverDesc")[0].strip()
                            if desc and desc not in gpus:
                                gpus.append(desc)
                    except OSError:
                        pass
            if gpus:
                gpu_name = ", ".join(gpus)
        except Exception:
            pass
        if gpu_name == "Bilinmiyor":
            try:
                res = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ', '"],
                    capture_output=True, text=True, timeout=8
                )
                if res.returncode == 0 and res.stdout.strip():
                    gpu_name = res.stdout.strip()
            except Exception:
                pass
        kvm_ok = bool(check_windows_kvm())
    elif system == "darwin":
        mac_ver = platform.mac_ver()[0]
        os_label = f"macOS {mac_ver} ({platform.machine()})".strip()
        for key in ("machdep.cpu.brand_string", "hw.model"):
            try:
                out = subprocess.check_output(["sysctl", "-n", key], text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
                if out:
                    cpu_name = out
                    break
            except Exception:
                pass
        try:
            out = subprocess.check_output(["system_profiler", "SPDisplaysDataType"], text=True, stderr=subprocess.DEVNULL, timeout=8)
            gpus = [l.split(":", 1)[1].strip() for l in out.splitlines() if "Chipset Model:" in l]
            if gpus:
                gpu_name = ", ".join(gpus)
        except Exception:
            pass
        kvm_ok = check_macos_hvf() or check_docker_kvm()
    else:
        try:
            with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.lower().startswith("model name"):
                        cpu_name = line.split(":", 1)[1].strip()
                        break
        except OSError:
            pass
        if shutil.which("lspci"):
            try:
                res = subprocess.run(["lspci"], capture_output=True, text=True, timeout=5)
                gpus = [l.split(":", 2)[-1].strip() for l in res.stdout.splitlines() if any(t in l for t in ("VGA", "3D", "Display"))]
                if gpus:
                    gpu_name = ", ".join(gpus)
            except Exception:
                pass
        kvm_ok = os.path.exists("/dev/kvm")
    return {
        "os": os_label, "cpu_name": cpu_name, "cpu_cores": cpu_cores,
        "ram_gb": ram_gb, "gpu_name": gpu_name, "kvm": kvm_ok, "home_dir": HOME_DIR
    }


def get_dependency_status():
    _ensure_docker_in_path()
    if os.name == "nt":
        wsl_ok = _wsl_ready()
        distro, qemu_ok = "", False
        if wsl_ok:
            try:
                res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True, timeout=5)
                raw = (res.stdout or "").replace("\x00", "")
                for d in [l.strip() for l in raw.splitlines() if l.strip() and "docker-desktop" not in l.lower()]:
                    chk = subprocess.run(
                        ["wsl", "-d", d, "-u", "root", "--", "bash", "-c",
                         "test -e /dev/kvm && echo KVM_OK; command -v qemu-system-x86_64 >/dev/null && command -v qemu-img >/dev/null && command -v websockify >/dev/null && test -d /usr/share/novnc && echo QEMU_OK"],
                        capture_output=True, text=True, timeout=8
                    )
                    out = chk.stdout or ""
                    if "KVM_OK" in out:
                        distro = d
                        qemu_ok = "QEMU_OK" in out
                        break
            except Exception:
                pass
        wslconfig_ok = os.path.exists(os.path.expandvars(r"%UserProfile%\.wslconfig"))
        return [
            {"id": "wsl", "name": "WSL2", "ok": wsl_ok},
            {"id": "wslconfig", "name": ".wslconfig (Nested Virtualization)", "ok": wslconfig_ok},
            {"id": "wsl_ubuntu", "name": "WSL2 Ubuntu-22.04 (KVM)", "ok": bool(distro)},
            {"id": "wsl_qemu", "name": "WSL2 QEMU + OVMF + noVNC", "ok": qemu_ok},
            {"id": "docker", "name": "Docker Desktop", "ok": bool(shutil.which("docker"))},
        ]
    if sys.platform == "darwin":
        has_rdp = os.path.exists("/Applications/Windows App.app") or os.path.exists("/Applications/Microsoft Remote Desktop.app") or bool(find_rdp_bin())
        is_arm = platform.machine().lower() in ("arm64", "aarch64")
        has_brew = bool(shutil.which("brew"))
        deps = [
            {"id": "docker", "name": "Docker Desktop", "ok": bool(shutil.which("docker") or os.path.exists("/Applications/Docker.app"))},
            {"id": "hvf", "name": "Hypervisor.framework (HVF)", "ok": check_macos_hvf()},
        ]
        if is_arm or has_brew:
            deps.append({"id": "brew", "name": "Homebrew", "ok": has_brew})
            deps.append({"id": "qemu", "name": "QEMU (qemu-system-x86_64)", "ok": bool(shutil.which("qemu-system-x86_64"))})
        deps.append({"id": "vnc", "name": tr('macOS Ekran Paylaşımı (VNC)'), "ok": os.path.exists("/System/Library/CoreServices/Applications/Screen Sharing.app")})
        if is_arm or has_brew or has_rdp:
            deps.append({"id": "rdp", "name": tr('Windows App / RDP İstemcisi'), "ok": has_rdp})
        return deps
    return [
        {"id": "docker", "name": "Docker", "ok": bool(shutil.which("docker"))},
        {"id": "kvm", "name": "KVM (/dev/kvm)", "ok": os.path.exists("/dev/kvm")},
        {"id": "rdp", "name": "FreeRDP / Remmina", "ok": bool(find_rdp_bin())},
    ]


def get_vm_recommendations(specs):
    ram, cpu, kvm = specs["ram_gb"], specs["cpu_cores"], specs["kvm"]
    return [
        {"name": "Linux & BSD", "ok": kvm and ram >= 4 and cpu >= 2,
         "note": tr('Akıcı') if (kvm and ram >= 4) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "Android (WSL2 KVM / QEMU)", "ok": kvm and ram >= 8,
         "note": tr('Akıcı') if (kvm and ram >= 8) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "Windows 10 / 11", "ok": kvm and ram >= 8 and cpu >= 4,
         "note": tr('Akıcı') if (kvm and ram >= 8 and cpu >= 4) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "macOS", "ok": kvm and ram >= 8 and cpu >= 4,
         "note": tr('Akıcı') if (kvm and ram >= 8 and cpu >= 4) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "iOS (vphone / qemu-ios)", "ok": ram >= 16 and cpu >= 8,
         "note": tr('Akıcı') if (ram >= 16 and cpu >= 8) else tr('Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)')},
    ]


def get_state():
    cpu, ram = get_host_specs()
    docker, vms = docker_cmd(), []
    with LOCK:
        for vm in get_installed_vms(cpu, ram):
            shared = get_shared_dir(vm)
            vms.append({
                "id": get_vm_id(vm), "name": vm["name"], "family": vm["family"], "size": vm["size_gb"],
                "path": vm["path"], "cfg": vm["config"], "hw_summary": format_qemu_hw_summary(vm["config"], vm),
                "snapshots": list_snapshots(vm), "help": shared_help(vm),
                "files": sorted(n for n in os.listdir(shared) if os.path.isfile(os.path.join(shared, n))),
                "state": vm_state(docker, vm) if (is_ios_vm(vm) or is_wsl_qemu_vm(vm)) else (container_state(docker, get_container_name(vm)) if shutil.which("docker") else "")})
        catalog = [{"key": k, "id": get_vm_id(i), "name": i["name"], "family": i["family"], "disk": i["default_disk"],
                    "disk_type": i.get("disk_type", ""), "vga": i.get("vga", ""), "boot_mode": i.get("boot_mode", "")}
                   for k, i in OS_CATALOG.items() if not is_vm_installed(i)]
    backups = sorted(f for f in os.listdir(BACKUP_ROOT) if f.endswith(".tar")) if os.path.isdir(BACKUP_ROOT) else []
    icons = list_icons()
    first_run = not os.path.exists(ENV_READY_FLAG)
    if not _WELCOME_CACHE:
        sp = get_detailed_specs()
        deps = get_dependency_status()
        if os.name == "nt" and any(d["id"] == "wsl_ubuntu" and d["ok"] for d in deps):
            sp["kvm"] = True
        _WELCOME_CACHE["data"] = {
            "specs": sp, "deps": deps, "recs": get_vm_recommendations(sp), "need_reboot": _NEED_REBOOT
        }
    else:
        _WELCOME_CACHE["data"]["need_reboot"] = _NEED_REBOOT
    welcome = _WELCOME_CACHE["data"]
    app_settings = {"home_dir": HOME_DIR, "default_ram": max(2, min(8, ram // 2)),
                    "default_cpu": max(1, min(4, cpu // 2)), "default_port": DEFAULT_PORT}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved_s = json.load(f)
        for k in ("default_ram", "default_cpu", "default_port"):
            if isinstance(saved_s.get(k), int) and saved_s[k] > 0:
                app_settings[k] = saved_s[k]
    except (OSError, ValueError, AttributeError):
        pass
    qemu_hw = [{"key": k, "label": tr(lbl), "options": list(opts)} for k, lbl, opts in QEMU_HW_FIELDS]
    return {"vms": vms, "catalog": catalog, "qemu_hw": qemu_hw, "backups": backups, "busy": JOB["busy"],
            "first_run": first_run, "welcome": welcome, "app_settings": app_settings,
            "progress": dict(PROGRESS),
            "icons": sorted(icons), "iconv": max(icons.values(), default=0),
            "host": {"cpu": cpu, "ram": ram}, "log": "".join(LOG)[-8000:]}


def create_vm(docker, data):
    cpu, ram = get_host_specs()
    if data["os"] == "custom":
        url = data.get("url", "").strip()
        item = {"family": "custom", "name": data.get("name", "").strip(), "version": url,
                "image": "qemux/qemu:latest", "default_disk": 32}
        if not item["name"] or not url.startswith(("http://", "https://")):
            raise ValueError(tr('Özel kurulum için ad ve HTTP(S) bağlantısı gerekli.'))
    else:
        item = OS_CATALOG[data["os"]]
    if is_name_taken(item):
        raise ValueError(tr('Bu sistem veya ad zaten kurulu.'))
    custom_dir = (data.get("storage_dir") or "").strip()
    custom_dir = os.path.abspath(os.path.expanduser(custom_dir)) if custom_dir else None
    cfg = assign_free_ports(load_vm_config(item, cpu, ram, custom_dir=custom_dir), get_installed_vms(cpu, ram))
    for key, low, high in (("ram_gb", 1, ram), ("cpu_cores", 1, cpu), ("disk_gb", 8, 2048)):
        cfg[key] = int(data[key])
        if not low <= cfg[key] <= high:
            raise ValueError(tr('{}: {} ile {} arasında olmalı.').format(key, low, high))
    for key, _, _ in QEMU_HW_FIELDS:
        if key in data:
            cfg[key] = normalize_qemu_hw_value(key, data[key])
    if "qemu_args" in data:
        cfg["qemu_args"] = str(data.get("qemu_args") or "").strip()
    run_job(lambda: start_vm(docker, item, cfg, "1"))


def start_vm(docker, item, cfg, choice):
    if is_ios_vm(item) or is_wsl_qemu_vm(item):
        launch_container(False, item, cfg, conn_choice=choice, capture_errors=True)
        return
    if not ensure_docker(docker):
        return
    if subprocess.run(docker + ["image", "inspect", item["image"]], capture_output=True).returncode != 0:
        update_image(docker, item["image"])
    launch_container(has_kvm(), item, cfg, conn_choice=choice, capture_errors=True)


def pick_folder_dialog(initial_dir=""):
    initial = initial_dir or HOME_DIR
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askdirectory(initialdir=initial if os.path.isdir(initial) else os.path.expanduser("~"))
        root.destroy()
        if chosen:
            return os.path.abspath(chosen)
    except Exception:
        pass
    if os.name == "nt":
        try:
            ps = ("Add-Type -AssemblyName System.Windows.Forms; "
                  "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
                  f"$f.SelectedPath = '{initial.replace(chr(39), chr(39)*2)}'; "
                  "if ($f.ShowDialog() -eq 'OK') { $f.SelectedPath }")
            res = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps],
                                 capture_output=True, text=True, timeout=120)
            if res.returncode == 0 and res.stdout.strip():
                return os.path.abspath(res.stdout.strip())
        except Exception:
            pass
    elif sys.platform == "darwin":
        try:
            res = subprocess.run(["osascript", "-e", "POSIX path of (choose folder)"],
                                 capture_output=True, text=True, timeout=120)
            if res.returncode == 0 and res.stdout.strip():
                return os.path.abspath(res.stdout.strip())
        except Exception:
            pass
    else:
        for cmd in (["zenity", "--file-selection", "--directory"], ["kdialog", "--getexistingdirectory", initial]):
            if shutil.which(cmd[0]):
                try:
                    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                    if res.returncode == 0 and res.stdout.strip():
                        return os.path.abspath(res.stdout.strip())
                except Exception:
                    pass
    return ""


def do_action(action, vm_id, data):
    docker = docker_cmd()
    vm = find_vm(vm_id) if vm_id else None

    def with_docker(func):
        if vm and (is_ios_vm(vm) or is_wsl_qemu_vm(vm)):
            run_job(func)
        else:
            run_job(lambda: ensure_docker(docker) and func())

    if action == "create":
        create_vm(docker, data)
    elif action in ("web", "rdp"):
        run_job(lambda: start_vm(docker, vm, vm["config"], "1" if action == "web" else "2"))
    elif action in ("stop", "kill", "pause", "unpause"):
        with_docker(lambda: power_action(docker, vm, action))
    elif action == "restart":
        with_docker(lambda: restart_vm(docker, has_kvm(), vm))
    elif action == "delete":
        with_docker(lambda: is_off(docker, vm) and remove_vm(docker, vm))
    elif action == "clone":
        with_docker(lambda: clone_vm(docker, vm, data["name"]))
    elif action == "snap_take":
        with_docker(lambda: take_snapshot(docker, vm, data["name"]))
    elif action == "snap_restore":
        with_docker(lambda: restore_snapshot(docker, vm, data["name"]))
    elif action == "snap_delete":
        run_job(lambda: delete_snapshot(vm, data["name"]))
    elif action == "settings":
        update_settings(vm, data)
    elif action == "backup":
        os.makedirs(BACKUP_ROOT, exist_ok=True)
        dest = unique_path(BACKUP_ROOT, f"{vm_id}-yedek.tar")
        with_docker(lambda: backup_vm(docker, vm, dest))
    elif action == "restore":
        run_job(lambda: restore_vm(os.path.join(BACKUP_ROOT, os.path.basename(data["name"]))))
    elif action == "logs":
        run_job(lambda: show_logs(docker, vm))
    elif action == "stats":
        run_job(lambda: show_stats(docker))
    elif action == "update":
        with_docker(lambda: update_image(docker, vm["config"].get("image") or vm["image"]))
    elif action == "cleanup":
        if not is_off(docker, vm):
            raise ValueError(tr('Önce sistemi kapatın.'))
        for path in find_install_media(vm["path"]):
            os.remove(path)
            print(f"[+] Silindi: {path}")
    elif action == "open_shared":
        open_folder(get_shared_dir(vm))
    elif action == "open_storage":
        open_folder(vm["path"])
    elif action == "open_backups":
        os.makedirs(BACKUP_ROOT, exist_ok=True)
        open_folder(BACKUP_ROOT)
    elif action == "delete_icons":
        run_job(delete_icons)
    elif action == "fetch_icons":
        run_job(fetch_icons)
    elif action == "set_lang":
        set_lang(data.get("lang"))
        _WELCOME_CACHE.clear()
        LOG.clear()
        if not os.path.exists(ENV_READY_FLAG):
            LOG.append(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...') + "\n")
    elif action == "open_icons":
        os.makedirs(ICON_ROOT, exist_ok=True)
        open_folder(ICON_ROOT)
    elif action == "open_home":
        os.makedirs(HOME_DIR, exist_ok=True)
        open_folder(HOME_DIR)
    elif action == "setup":
        _WELCOME_CACHE.clear()
        cpu, ram = get_host_specs()
        if os.name == "nt":
            run_job(lambda: setup_windows(max(4, ram // 2), max(2, cpu // 2)))
        elif sys.platform == "darwin":
            run_job(setup_macos)
        else:
            run_job(setup_linux)
    elif action == "save_app_settings":
        global DEFAULT_PORT
        if data.get("lang") in LANGS:
            set_lang(data["lang"])
        home_dir = (data.get("home_dir") or "").strip()
        if home_dir and os.path.abspath(os.path.expanduser(home_dir)) != HOME_DIR:
            set_home_dir(home_dir)
            os.makedirs(HOME_DIR, exist_ok=True)
            with open(ENV_READY_FLAG, "w", encoding="utf-8") as f:
                f.write("ok")
        saved = {}
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except (OSError, ValueError):
            pass
        cpu, ram = get_host_specs()
        for key, lo, hi in (("default_ram", 1, ram), ("default_cpu", 1, cpu), ("default_port", 1024, 65535)):
            val = str(data.get(key, "")).strip()
            if val:
                n = int(val)
                if not lo <= n <= hi:
                    raise ValueError(tr('{}: {} ile {} arasında olmalı.').format(key, lo, hi))
                saved[key] = n
        if "default_port" in saved:
            DEFAULT_PORT = saved["default_port"]
        os.makedirs(HOME_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(saved, f, indent=4)
        _WELCOME_CACHE.clear()
    elif action == "clear_log":
        LOG.clear()
    elif action == "reboot_pc":
        if os.name == "nt":
            subprocess.Popen(["shutdown", "/r", "/t", "3"])
        elif sys.platform == "darwin":
            subprocess.Popen(["osascript", "-e", 'tell application "System Events" to restart'])
        elif shutil.which("systemctl"):
            subprocess.Popen(["pkexec", "systemctl", "reboot"])
    elif action == "refresh_welcome":
        _WELCOME_CACHE.clear()
    elif action == "pick_home":
        chosen = pick_folder_dialog((data.get("current") or "").strip())
        if chosen and data.get("apply", True):
            set_home_dir(chosen)
            if _WELCOME_CACHE.get("data"):
                _WELCOME_CACHE["data"]["specs"]["home_dir"] = chosen
        return {"ok": True, "path": chosen}
    elif action == "welcome_install":
        home_dir = (data.get("home_dir") or "").strip()
        if home_dir:
            set_home_dir(home_dir)
        _WELCOME_CACHE.clear()
        run_job(first_run_setup)
    elif action == "uninstall":
        _WELCOME_CACHE.clear()
        installed = get_installed_vms(*get_host_specs())
        run_job(lambda: uninstall_all(docker, installed))  # Docker kapalı olsa da dosyalar silinir
    else:
        raise ValueError(tr('Bilinmeyen işlem.'))


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body, kind="application/json", extra=()):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        for key, value in (("Content-Type", kind), ("Content-Length", str(len(body))), *extra):
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def allowed(self, query):
        # Yalnızca yerel adres + gizli anahtar: başka web siteleri komut gönderemesin.
        host = (self.headers.get("Host") or "").split(":")[0]
        token = self.headers.get("X-Token") or query.get("token", "")
        return host == "127.0.0.1" and secrets.compare_digest(token.encode(), TOKEN.encode())

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        try:
            if not self.allowed(query):
                return self.reply(403, {"error": tr('Yetkisiz. Programın açtığı adresi kullanın.')})
            if url.path == "/":
                html = PAGE.replace("__LANG__", get_lang()).replace("__ONBOARD__", "onboard" if not os.path.exists(ENV_READY_FLAG) else "")
                return self.reply(200, html.encode(), "text/html; charset=utf-8")
            if url.path == "/api/state":
                return self.reply(200, get_state())
            if url.path == "/icon":
                path = find_icon(query.get("key", ""))
                if not path:
                    return self.reply(404, {"error": tr('Logo yok.')})
                kinds = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp",
                         ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
                with open(path, "rb") as f:
                    return self.reply(200, f.read(), kinds[os.path.splitext(path)[1].lower()],
                                      (("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; sandbox"),
                                       ("Cache-Control", "no-cache")))
            if url.path == "/download":
                path = os.path.join(get_shared_dir(find_vm(query["id"])), os.path.basename(query["name"]))
                if os.path.islink(path) or not os.path.isfile(path):
                    return self.reply(404, {"error": tr('Dosya yok.')})
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(os.path.getsize(path)))
                self.send_header("Content-Disposition",
                                 "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(path)))
                self.end_headers()
                with open(path, "rb") as f:
                    return shutil.copyfileobj(f, self.wfile)
            self.reply(404, {"error": "Yok."})
        except Exception as e:
            self.reply(400, {"error": str(e)})

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        try:
            if not self.headers.get("X-Token") or not self.allowed(query):
                return self.reply(403, {"error": "Yetkisiz."})
            left = int(self.headers.get("Content-Length", 0))
            if url.path == "/upload":
                folder = get_shared_dir(find_vm(query["id"]))
                path = unique_path(folder, os.path.basename(query["name"]))
                with open(path, "wb") as f:
                    while left:
                        chunk = self.rfile.read(min(left, 1 << 20))
                        if not chunk:
                            raise ValueError(tr('Yükleme yarım kaldı.'))
                        f.write(chunk)
                        left -= len(chunk)
                print(tr('[+] Gönderildi: {}').format(path))
            else:
                req = json.loads(self.rfile.read(left))
                if req["action"] == "quit":
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    res = None
                else:
                    res = do_action(req["action"], req.get("id"), req.get("data") or {})
            self.reply(200, res if isinstance(res, dict) else {"ok": True})
        except Exception as e:
            self.reply(400, {"error": str(e)})


def main():
    migrate_old_layout()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/?token={TOKEN}"
    print(tr("ZeroVM arayüzü: {}\nVeri klasörü: {}\nKapatmak için Ctrl+C veya arayüzdeki 'Çıkış' düğmesi.").format(url, HOME_DIR))
    _ensure_docker_in_path()
    with contextlib.redirect_stdout(LogWriter()):
        if not os.path.exists(ENV_READY_FLAG):
            resume_after_reboot = False
            if os.path.isfile(WELCOME_DONE_FLAG):
                try:
                    with open(WELCOME_DONE_FLAG, "r", encoding="utf-8") as f:
                        resume_after_reboot = (f.read().strip() == "reboot")
                    if not resume_after_reboot:
                        os.remove(WELCOME_DONE_FLAG)
                except OSError:
                    pass
            if resume_after_reboot:
                print(tr('[*] Önceki kurulum devam ettiriliyor...'))
                run_job(first_run_setup)
            else:
                print(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))
            def _warm():
                sp = get_detailed_specs()
                deps = get_dependency_status()
                if os.name == "nt" and any(d["id"] == "wsl_ubuntu" and d["ok"] for d in deps):
                    sp["kvm"] = True
                _WELCOME_CACHE["data"] = {
                    "specs": sp, "deps": deps, "recs": get_vm_recommendations(sp), "need_reboot": _NEED_REBOOT
                }
            threading.Thread(target=_warm, daemon=True).start()
        elif shutil.which("docker"):
            run_job(lambda: ensure_docker(docker_cmd()))
        else:
            print(tr("[!] Docker bulunamadı. 'Ortamı Kur' düğmesine basın."))
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
