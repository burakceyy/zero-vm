"""ZeroVM: ortak mantık ve komut satırı arayüzü (GUI bu dosyayı içe aktarır)."""
import os
import re
import sys
import json
import time
import ctypes
import socket
import shutil
import platform
import tarfile
import tempfile
import http.client
import urllib.error
import urllib.request
import subprocess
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
    "w5": {"family": "windows", "name": "Windows 7 Ultimate", "version": "7", "image": "dockurr/windows:latest", "default_disk": 32},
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
}
DEFAULT_PORT = 8006
DEFAULT_RDP_PORT = 3389
DEFAULT_VNC_PORT = 5900
# Tüm ZeroVM verisi tek klasörde durur; alt klasörler gerektiğinde açılır.
# Başka bir yer için ZEROVM_HOME ortam değişkenini ayarlayın.
HOME_DIR = os.path.abspath(os.path.expanduser(os.environ.get("ZEROVM_HOME") or os.path.join("~", "ZeroVM")))
DEFAULT_STORAGE_ROOT = os.path.join(HOME_DIR, "vms")        # sistemler ve diskleri
SHARED_ROOT = os.path.join(HOME_DIR, "shared")              # sistemle paylaşılan dosyalar
SNAPSHOT_ROOT = os.path.join(HOME_DIR, "snapshots")         # anlık görüntüler
BACKUP_ROOT = os.path.join(HOME_DIR, "backups")             # yedekler
ICON_ROOT = os.path.join(HOME_DIR, "icons")                 # işletim sistemi logoları (arayüz kullanır)
REGISTRY_FILE = os.path.join(HOME_DIR, "registry.json")
ENV_READY_FLAG = os.path.join(HOME_DIR, ".env_ready")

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
}


def is_admin():
    if platform.system().lower() == "windows":
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    return os.geteuid() == 0


def get_docker_cmd():
    if platform.system().lower() == "windows" or is_admin():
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
            for d in ["gentoo", "nixos", "ubuntu", "debian", "arch", "fedora"]:
                if d in content:
                    distro = d
                    break
    elif system == "windows":
        distro = "windows"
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
    return DEFAULT_PORT + 4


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
    if "hint" in item:
        cfg["hint"] = item["hint"]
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
                    installed.append(entry)
                except Exception:
                    pass
    return installed


def check_windows_kvm():
    try:
        res = subprocess.run(["wsl", "test", "-e", "/dev/kvm"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0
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
    return False


def open_local_vnc(vnc_port, os_name):
    host_os = platform.system().lower()
    print(tr('\n[+] {} Yerel VNC Bağlantısı -> 127.0.0.1:{}').format(os_name, vnc_port))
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
    print(f"[*] {vm['name']} {messages[action]}...")
    res = subprocess.run(docker + [action, get_container_name(vm)], capture_output=True, text=True)
    print("[+] Tamam." if res.returncode == 0 else f"[!] {res.stderr.strip()}")
    return res.returncode == 0


def restart_vm(docker, kvm, vm):
    """Kapatıp yeniden oluşturur; değişen ayarlar da uygulanır."""
    state = container_state(docker, get_container_name(vm))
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
    else:
        how = tr('Linux içinde: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared')
    return (tr('Bilgisayarınızdaki klasör: {}\n{}\nSistem bu özellikten önce başlatıldıysa bir kez yeniden başlatın.').format(get_shared_dir(vm), how))


def open_folder(path):
    print(tr('[i] Klasör: {}').format(path))
    try:
        if os.name == "nt":
            os.startfile(path)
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
    res = subprocess.run(docker + ["logs", "--tail", "60", get_container_name(vm)],
                         capture_output=True, text=True, errors="replace")
    print((res.stdout + res.stderr).strip() or tr('(günlük boş)'))


def show_stats(docker):
    res = subprocess.run(docker + ["stats", "--no-stream", "--format",
                                   "{{.Name}} | CPU {{.CPUPerc}} | RAM {{.MemUsage}}"], capture_output=True, text=True)
    lines = [line for line in res.stdout.splitlines() if line.startswith("zerovm-")]
    print("\n".join(lines) or tr('[i] Çalışan ZeroVM sistemi yok.'))


def vm_info(docker, vm):
    c = vm["config"]
    state = container_state(docker, get_container_name(vm)) or tr('kapalı')
    return (tr('{} ({})\nDurum: {}\nDonanım: {} GB RAM, {} CPU, {} GB disk\nPortlar: web {}, RDP {}, VNC {}\nKullanılan alan: {} GB\nDizin: {}\n{}').format(vm['name'], get_family_label(vm['family']), state, c['ram_gb'], c['cpu_cores'], c['disk_gb'], c['web_port'], c.get('rdp_port'), c.get('vnc_port'), vm['size_gb'], vm['path'], tr(vm.get('hint') or ''))).strip()


def open_web(docker, vm):
    name = get_container_name(vm)
    if container_state(docker, name) != "running":
        print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
        return
    port = get_published_port(docker, name, 8006) or vm["config"]["web_port"]
    webbrowser.open(f"http://127.0.0.1:{port}")


def update_image(docker, image):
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
    if container_state(docker, get_container_name(vm)) in ("running", "paused", "restarting"):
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
    vm["name"] = cfg.get("label") or vm["name"]
    vm["config"] = cfg
    save_vm_config(vm, cfg)


def launch_container(kvm_enabled, item, cfg, conn_choice="1", capture_errors=False):
    docker = get_docker_cmd()
    container_name = get_container_name(item)
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    if container_state(docker, container_name) == "paused":
        power_action(docker, item, "unpause")
    running = is_container_running(docker, container_name)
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
        "-e", "AUDIO=Y",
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
    if item.get("version"):
        if item["family"] in ["macos", "windows"]:
            run_cmd.extend(["-e", f"VERSION={item['version']}"])
        else:
            run_cmd.extend(["-e", f"BOOT={item['version']}"])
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
        res = subprocess.run(run_cmd, stderr=subprocess.PIPE if capture_errors else None, text=True)
        if res.returncode != 0:
            if capture_errors:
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
    leftovers = [REGISTRY_FILE, ENV_READY_FLAG, SETTINGS_FILE] + [o for o, _ in OLD_FILES]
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


# ---------------- Komut satırı arayüzü ----------------

def pause_and_exit(code=0):
    if platform.system().lower() == "windows":
        os.system("pause")
    sys.exit(code)


def elevate_windows():
    if not is_admin():
        print(tr('[*] ZeroVM kurulum ve yönetim işlemleri için Yönetici izni isteniyor...'))
        script_path = os.path.abspath(sys.argv[0])
        res = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{script_path}"', None, 1
        )
        if res <= 32:
            print(tr("[!] Yönetici izni reddedildi. Lütfen sağ tıklayıp 'Yönetici olarak çalıştır' deyin."))
            pause_and_exit(1)
        sys.exit(0)


def cleanup_media_menu(total_cpu, total_ram):
    docker = get_docker_cmd()
    candidates = [(vm, find_install_media(vm["path"])) for vm in get_installed_vms(total_cpu, total_ram)]
    candidates = [(vm, media) for vm, media in candidates if media]
    if not candidates:
        print(tr('\n[i] Temizlenecek kurulum dosyası bulunamadı.'))
        return
    print(tr('\n--- Kurulum Dosyalarını Temizle ---'))
    for idx, (vm, media) in enumerate(candidates, 1):
        size = sum(os.path.getsize(p) for p in media) / (1024 ** 3)
        print(f"  [{idx}] {vm['name']} ({size:.2f} GB: {', '.join(os.path.basename(p) for p in media)})")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(candidates):
        return
    vm, media = candidates[int(choice) - 1]
    if is_container_running(docker, get_container_name(vm)):
        print(tr('[!] Bu sistem çalışıyor. Önce durdurun.'))
        return
    print(tr('[!] Yalnızca kurulum TAMAMEN bittiyse silin. Canlı (live) sistemler bu dosyalar olmadan açılmaz.'))
    if input("Silinsin mi? (e/h): ").strip().lower() not in ("e", "y"):
        return
    for path in media:
        try:
            os.remove(path)
            print(f"[+] Silindi: {path}")
        except OSError as e:
            print(f"[!] Silinemedi: {path} ({e})")


def setup_windows_environment(rec_ram, rec_cpu):
    elevate_windows()
    wsl_config = os.path.expandvars(r"%UserProfile%\.wslconfig")
    config_created = False
    if not os.path.exists(wsl_config):
        print(tr('[*] WSL2 iç içe sanallaştırma (Nested Virtualization) yapılandırılıyor...'))
        with open(wsl_config, "w", encoding="utf-8") as f:
            f.write(f"[wsl2]\nnestedVirtualization=true\nmemory={rec_ram + 2}GB\nprocessors={rec_cpu}\n")
        config_created = True

    if not os.path.exists(ENV_READY_FLAG):
        subprocess.run(["dism.exe", "/online", "/enable-feature", "/featurename:Microsoft-Windows-Subsystem-Linux", "/all", "/norestart"], stdout=subprocess.DEVNULL)
        subprocess.run(["dism.exe", "/online", "/enable-feature", "/featurename:VirtualMachinePlatform", "/all", "/norestart"], stdout=subprocess.DEVNULL)

    if not shutil.which("docker"):
        print(tr('[*] Docker bulunamadı. Winget üzerinden otomatik kuruluyor...'))
        res = subprocess.run(["winget", "install", "-e", "--id", "Docker.DockerDesktop", "--accept-package-agreements", "--accept-source-agreements"])
        if res.returncode != 0:
            print(tr("[!] Otomatik Docker kurulumu başarısız oldu. Lütfen Docker Desktop'ı manuel yükleyin."))
            pause_and_exit(1)
        print(tr("[+] Docker Desktop kuruldu! Lütfen bilgisayarınızı yeniden başlatıp ZeroVM'i tekrar çalıştırın."))
        pause_and_exit(0)

    if config_created:
        print(tr('[*] Yeni WSL2 ayarlarının aktif olması için WSL yeniden başlatılıyor...'))
        subprocess.run(["wsl", "--shutdown"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)

    try:
        subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    except subprocess.CalledProcessError:
        docker_exe = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
        if os.path.exists(docker_exe):
            print(tr('[*] Docker Desktop başlatılıyor...'))
            subprocess.Popen([docker_exe])
            for _ in range(45):
                try:
                    subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                    print(tr('[+] Docker servisi hazır!'))
                    break
                except subprocess.CalledProcessError:
                    time.sleep(2)
            else:
                print(tr('[!] Docker Desktop zamanında yanıt vermedi.'))
                pause_and_exit(1)

    os.makedirs(HOME_DIR, exist_ok=True)
    with open(ENV_READY_FLAG, "w", encoding="utf-8") as f:
        f.write("ok")

    if not check_windows_kvm():
        print(tr('\n[!] UYARI: Windows WSL2 içinde KVM donanım hızlandırması aktif değil!'))
        choice = input(tr('Yine de yavaş modda (KVM olmadan) devam etmek ister misiniz? (e/h): ')).strip().lower()
        if choice not in ("e", "y"):
            pause_and_exit(0)
        return False

    print(tr('[+] Windows WSL2 KVM Donanım Hızlandırması AKTİF!'))
    return True


def install_linux_rdp_client(distro, sudo):
    if find_rdp_bin():
        return True
    print(tr("\n[*] Sesli Tam Ekran RDP için 'freerdp' istemcisi eksik. Kuruluyor..."))
    if distro in ["ubuntu", "debian"]:
        os.system(f"{sudo}apt-get update && {sudo}apt-get install -y freerdp2-x11")
    elif distro == "arch":
        os.system(f"{sudo}pacman -Sy --noconfirm freerdp")
    elif distro == "fedora":
        os.system(f"{sudo}dnf install -y freerdp")
    elif distro == "gentoo":
        res = os.system(f"{sudo}emerge --noreplace net-misc/freerdp")
        if res != 0 or not find_rdp_bin():
            print(tr("[!] Gentoo'da 'net-misc/freerdp' USE flag onayı gerektiriyor olabilir."))
            return False
    elif distro == "nixos":
        print(tr('[i] NixOS için: environment.systemPackages = [ pkgs.freerdp ];'))
        return False
    return find_rdp_bin() is not None


def setup_linux_environment(distro):
    sudo = "" if is_admin() else "sudo "
    docker = get_docker_cmd()
    if os.path.exists(ENV_READY_FLAG) and shutil.which("docker"):
        try:
            subprocess.run(docker + ["info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return os.path.exists("/dev/kvm")
        except Exception:
            pass

    print("[*] Sistem gereksinimleri kontrol ediliyor (Docker, QEMU, FreeRDP)...")
    if not shutil.which("docker"):
        print(tr('[*] {} üzerinde Docker kuruluyor...').format(distro.capitalize()))
        if distro in ["ubuntu", "debian"]:
            os.system(f"{sudo}apt-get update && {sudo}apt-get install -y docker.io qemu-kvm freerdp2-x11")
        elif distro == "arch":
            os.system(f"{sudo}pacman -Sy --noconfirm docker qemu-base freerdp")
        elif distro == "fedora":
            os.system(f"{sudo}dnf install -y docker qemu-kvm freerdp")
        elif distro == "gentoo":
            res = os.system(f"{sudo}emerge --noreplace app-containers/docker app-containers/docker-cli app-emulation/qemu net-misc/freerdp")
            if res != 0 or not shutil.which("docker"):
                print(tr('\n[!] Gentoo üzerinde paket kurulumu USE flag onayı nedeniyle tamamlanamadı.'))
                print("    1. sudo emerge --autounmask-write app-containers/docker app-containers/docker-cli app-emulation/qemu net-misc/freerdp")
                print(tr('    2. sudo etc-update'))
                print("    3. sudo emerge app-containers/docker app-containers/docker-cli app-emulation/qemu net-misc/freerdp")
                pause_and_exit(1)
        elif distro == "nixos":
            print(tr("[!] NixOS algılandı. configuration.nix içine 'virtualisation.docker.enable = true;' ve 'pkgs.freerdp' ekleyin."))
            pause_and_exit(1)
    else:
        install_linux_rdp_client(distro, sudo)

    if not shutil.which("docker"):
        print(tr("\n[!] HATA: 'docker' komutu bulunamadı."))
        pause_and_exit(1)

    if distro != "nixos":
        if shutil.which("systemctl"):
            os.system(f"{sudo}systemctl enable --now docker")
        elif shutil.which("rc-service"):
            os.system(f"{sudo}rc-update add docker default && {sudo}rc-service docker start")

    user = os.environ.get("USER", "")
    if user:
        os.system(f"{sudo}usermod -aG docker,kvm {user}")

    os.makedirs(HOME_DIR, exist_ok=True)
    with open(ENV_READY_FLAG, "w", encoding="utf-8") as f:
        f.write("ok")
    return os.path.exists("/dev/kvm")


def prompt_hardware_settings(item, total_cpu, total_ram, current_cfg, is_new_install=True):
    vm_id = get_vm_id(item)
    print(tr('\n--- {} | Kurulum & Donanım Ayarları (Sistem: {} CPU, {} GB RAM) ---').format(item['name'], total_cpu, total_ram))
    print(tr("[i] Varsayılan/mevcut değerleri kabul etmek için doğrudan Enter'a basın.\n"))
    storage_dir = current_cfg["storage_dir"]
    if is_new_install:
        print(tr('  -> Dosyalar şuraya kaydedilecek: {}').format(storage_dir))

    while True:
        ram_in = input(tr('  -> RAM Miktarı (GB) [Mevcut: {}]: ').format(current_cfg['ram_gb'])).strip()
        if not ram_in:
            ram_gb = current_cfg["ram_gb"]
            break
        if ram_in.isdigit() and 1 <= int(ram_in) <= total_ram:
            ram_gb = int(ram_in)
            break
        print(tr('     Lütfen 1 ile {} arasında bir sayı girin.').format(total_ram))

    while True:
        cpu_in = input(tr('  -> CPU Çekirdek Sayısı [Mevcut: {}]: ').format(current_cfg['cpu_cores'])).strip()
        if not cpu_in:
            cpu_cores = current_cfg["cpu_cores"]
            break
        if cpu_in.isdigit() and 1 <= int(cpu_in) <= total_cpu:
            cpu_cores = int(cpu_in)
            break
        print(tr('     Lütfen 1 ile {} arasında bir sayı girin.').format(total_cpu))

    disk_gb = current_cfg["disk_gb"]
    if is_new_install:
        while True:
            disk_in = input(tr('  -> Disk Boyutu (GB) [Varsayılan: {}]: ').format(disk_gb)).strip()
            if not disk_in:
                break
            if disk_in.isdigit() and 8 <= int(disk_in) <= 2048:
                disk_gb = int(disk_in)
                break
            print(tr('     Lütfen en az 8 GB olacak şekilde bir sayı girin.'))

    while True:
        port_in = input(tr('  -> Web Port Numarası [Mevcut: {}]: ').format(current_cfg['web_port'])).strip()
        if not port_in:
            web_port = current_cfg["web_port"]
            break
        if port_in.isdigit() and 1024 <= int(port_in) <= 65535:
            web_port = int(port_in)
            break
        print(tr('     Lütfen 1024 ile 65535 arasında geçerli bir port girin.'))

    rdp_port = current_cfg.get("rdp_port", DEFAULT_RDP_PORT)
    vnc_port = current_cfg.get("vnc_port", DEFAULT_VNC_PORT)
    if item["family"] == "windows":
        while True:
            rdp_in = input(tr('  -> Sesli RDP Port Numarası [Mevcut: {}]: ').format(rdp_port)).strip()
            if not rdp_in:
                break
            if rdp_in.isdigit() and 1024 <= int(rdp_in) <= 65535 and int(rdp_in) != web_port:
                rdp_port = int(rdp_in)
                break
            print(tr('     Lütfen Web portundan farklı, 1024-65535 arasında bir port girin.'))
    else:
        while True:
            vnc_in = input(tr('  -> Yerel VNC Port Numarası [Mevcut: {}]: ').format(vnc_port)).strip()
            if not vnc_in:
                break
            if vnc_in.isdigit() and 1024 <= int(vnc_in) <= 65535 and int(vnc_in) != web_port:
                vnc_port = int(vnc_in)
                break
            print(tr('     Lütfen Web portundan farklı, 1024-65535 arasında bir port girin.'))

    return {
        "ram_gb": ram_gb,
        "cpu_cores": cpu_cores,
        "disk_gb": disk_gb,
        "web_port": web_port,
        "rdp_port": rdp_port,
        "vnc_port": vnc_port,
        "storage_dir": storage_dir
    }


def start_installed_menu(kvm_enabled, total_cpu, total_ram):
    installed = get_installed_vms(total_cpu, total_ram)
    if not installed:
        print(tr("\n[i] Henüz kurulu bir işletim sistemi yok. Önce 'Yeni İşletim Sistemi Kur' seçeneğini kullanın."))
        return
    print(tr('\n--- Başlatılacak Kurulu Sistemi Seçin ---'))
    for idx, item in enumerate(installed, 1):
        c = item["config"]
        tag = get_family_label(item["family"])
        print(f"  [{idx}] [{tag}] {item['name']} ({item['size_gb']} GB | {c['ram_gb']}GB RAM, {c['cpu_cores']} CPU, Port:{c['web_port']})")
        print(tr('      Dizin: {}').format(item['path']))
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice) - 1
    if 0 <= idx < len(installed):
        target = installed[idx]
        launch_container(kvm_enabled, target, target["config"], ask_connection(target, target["config"]))


def install_custom_iso(kvm_enabled, total_cpu, total_ram):
    print(tr("\n--- Özel ISO URL'si ile Sistem Kurulumu ---"))
    print(tr('[i] Doğrudan indirilebilir .iso, .qcow2 veya .img bağlantısı girebilirsiniz.'))
    custom_name = input(tr('  -> Sistem Adı (Örn: EndeavourOS, Haiku, ReactOS): ')).strip()
    if not custom_name:
        return
    iso_url = input(tr('  -> ISO / İmaj İndirme Bağlantısı (URL): ')).strip()
    if not iso_url.startswith(("http://", "https://")):
        print(tr('[!] Geçerli bir HTTP/HTTPS bağlantısı girmelisiniz.'))
        return
    target = {
        "family": "custom",
        "name": custom_name,
        "version": iso_url,
        "image": "qemux/qemu:latest",
        "default_disk": 32
    }
    if is_name_taken(target):
        print(tr('[!] Bu ad mevcut bir sistemle çakışıyor. Farklı bir ad girin.'))
        return
    default_cfg = assign_free_ports(load_vm_config(target, total_cpu, total_ram), get_installed_vms(total_cpu, total_ram))
    new_cfg = prompt_hardware_settings(target, total_cpu, total_ram, default_cfg, is_new_install=True)
    launch_container(kvm_enabled, target, new_cfg)


def install_new_menu(kvm_enabled, total_cpu, total_ram):
    print(tr('\n--- Hangi Platformu Kurmak İstersiniz? ---'))
    print("  [1] macOS (Sequoia, Sonoma, Ventura, Monterey, Big Sur)")
    print("  [2] Windows (Windows 11, 10 Pro, 10 LTSC, 8.1, 7)")
    print(tr('  [3] Linux (23 Dağıtım: Ubuntu, Arch, Gentoo, NixOS, Debian, Fedora, Kali...)'))
    print("  [4] BSD (FreeBSD, OpenBSD, NetBSD)")
    print(tr("  [5] Özel ISO URL'si ile Kur"))
    print(tr('  [0] Geri Dön'))
    fam_choice = input(tr('\nPlatform Seçiminiz (0-5): ')).strip()
    if fam_choice == "5":
        install_custom_iso(kvm_enabled, total_cpu, total_ram)
        return
    family_map = {"1": "macos", "2": "windows", "3": "linux", "4": "bsd"}
    if fam_choice not in family_map:
        return
    family = family_map[fam_choice]
    available = [val for val in OS_CATALOG.values() if val["family"] == family and not is_vm_installed(val)]
    if not available:
        print(tr('\n[i] Desteklenen tüm {} sürümleri zaten kurulu!').format(get_family_label(family)))
        return
    print(tr('\n--- Kurulacak Yeni {} Sürümünü Seçin ---').format(get_family_label(family)))
    for idx, val in enumerate(available, 1):
        print(f"  [{idx}] {val['name']}")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice) - 1
    if 0 <= idx < len(available):
        target = available[idx]
        default_cfg = assign_free_ports(load_vm_config(target, total_cpu, total_ram), get_installed_vms(total_cpu, total_ram))
        new_cfg = prompt_hardware_settings(target, total_cpu, total_ram, default_cfg, is_new_install=True)
        launch_container(kvm_enabled, target, new_cfg)


def stop_containers_menu(total_cpu, total_ram):
    docker = get_docker_cmd()
    print(tr('[*] Çalışan tüm ZeroVM konteynerleri durduruluyor...'))
    for item in OS_CATALOG.values():
        subprocess.run(docker + ["stop", get_container_name(item)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for item in get_installed_vms(total_cpu, total_ram):
        subprocess.run(docker + ["stop", get_container_name(item)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(tr('[+] Tüm sanal makineler güvenli şekilde durduruldu.'))


def delete_single_vm(total_cpu, total_ram):
    docker = get_docker_cmd()
    installed = get_installed_vms(total_cpu, total_ram)
    if not installed:
        print(tr('\n[i] Sistemde kurulu herhangi bir sanal işletim sistemi bulunamadı.'))
        return
    print(tr('\n--- Silmek İstediğiniz Kurulu Sistemi Seçin ---'))
    for idx, item in enumerate(installed, 1):
        print(f"  [{idx}] {item['name']} ({item['size_gb']} GB) -> {item['path']}")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice) - 1
    if 0 <= idx < len(installed):
        target = installed[idx]
        confirm = input(tr("[!] '{}' ve TÜM VERİLERİ ({} GB) silinecek. Emin misiniz? (e/h): ").format(target['name'], target['size_gb'])).strip().lower()
        if confirm in ("e", "y"):
            if remove_vm(docker, target):
                print(tr('[+] {} başarıyla silindi.').format(target['name']))
            else:
                print(tr('[!] Bazı dosyalar silinemedi (izin sorunu olabilir).'))


def delete_icons_cli():
    if not os.path.isdir(ICON_ROOT):
        print("[i] Silinecek logo yok.")
        return
    count = len([n for n in os.listdir(ICON_ROOT) if os.path.isfile(os.path.join(ICON_ROOT, n))])
    if input(tr('{} logo dosyası silinecek (arayüzde harf rozetine dönülür). Emin misiniz? (e/h): ').format(count)).strip().lower() not in ("e", "y"):
        return
    print("[+] Logolar silindi." if remove_tree(ICON_ROOT) else tr('[!] Logo klasörü silinemedi.'))


def full_uninstall(total_cpu, total_ram):
    docker = get_docker_cmd()
    installed = get_installed_vms(total_cpu, total_ram)
    print(tr('\n[!!!] DİKKAT: ZEROVM TAM KALDIRMA İŞLEMİ [!!!]'))
    print(tr('Bu işlem aşağıdakilerin TAMAMINI sisteminizden kalıcı olarak silecektir:'))
    print(tr('  1. Çalışan veya durdurulmuş tüm ZeroVM konteynerleri'))
    print(tr("  2. İndirilen 'dockurr/macos', 'dockurr/windows' ve 'qemux/qemu' Docker imajları"))
    print(tr('  3. Kurulu olan tüm işletim sistemleri ve sanal diskler:'))
    for item in installed:
        print(f"     - {item['name']} -> {item['path']}")
    print(tr('  4. Paylaşılan dosyalar, anlık görüntüler, yedekler ve logolar: {}').format(HOME_DIR))
    print(tr('  5. Eski sürümlerden kalan dağınık ZeroVM klasörleri'))
    confirm = input(tr("ZeroVM'i ve her şeyi tamamen kaldırmak istediğinize emin misiniz? (EVET yazın): ")).strip()
    if confirm.upper() not in ("EVET", "YES"):
        print(tr('[*] Kaldırma işlemi iptal edildi.'))
        return

    uninstall_all(docker, installed)


def pick_vm(total_cpu, total_ram):
    installed = get_installed_vms(total_cpu, total_ram)
    if not installed:
        print("\n[i] Kurulu sistem yok.")
        return None
    print()
    for idx, vm in enumerate(installed, 1):
        state = container_state(get_docker_cmd(), get_container_name(vm)) or tr('kapalı')
        print(f"  [{idx}] {vm['name']} ({state})")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSistem seçin: ')).strip()
    if choice.isdigit() and 1 <= int(choice) <= len(installed):
        return installed[int(choice) - 1]
    return None


def submenu(title, entries):
    """entries: (etiket, işlev) listesi. 0 ile geri dönülür."""
    while True:
        print(f"\n---------- {title} ----------")
        for idx, (label, _) in enumerate(entries, 1):
            print(f"  [{idx}] {label}")
        print(tr('  [0] Geri Dön'))
        choice = input(tr('\nSeçiminiz: ')).strip()
        if choice == "0":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(entries):
            try:
                entries[int(choice) - 1][1]()
            except (OSError, shutil.Error, tarfile.TarError) as e:
                print(f"[!] Hata: {e}")
        else:
            print(tr('Geçersiz seçim.'))


def ask_paths(prompt):
    raw = input(prompt).strip().strip('"').strip("'")
    return os.path.expanduser(raw) if raw else ""


def send_to_vm(vm):
    path = ask_paths(tr('Gönderilecek dosya/klasör yolu: '))
    if path:
        copy_items([path], get_shared_dir(vm))
        print(shared_help(vm))


def receive_from_vm(vm):
    folder = get_shared_dir(vm)
    names = sorted(os.listdir(folder))
    if not names:
        print(tr('[i] Paylaşım klasörü boş. Önce sanal sistemin içinden dosyayı oraya kopyalayın.'))
        print(shared_help(vm))
        return
    for idx, name in enumerate(names, 1):
        print(f"  [{idx}] {name}")
    choice = input(tr('Alınacak numara (0: vazgeç): ')).strip()
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        dest = ask_paths(tr('Kaydedilecek klasör: '))
        if os.path.isdir(dest):
            copy_items([os.path.join(folder, names[int(choice) - 1])], dest)
        else:
            print(tr('[!] Klasör bulunamadı.'))


def backup_cli(vm):
    folder = ask_paths(tr('Yedeğin kaydedileceği klasör [Enter: {}]: ').format(BACKUP_ROOT))
    if not folder:
        folder = BACKUP_ROOT
        os.makedirs(folder, exist_ok=True)
    if os.path.isdir(folder):
        backup_vm(get_docker_cmd(), vm, unique_path(folder, f"{get_vm_id(vm)}-yedek.tar"))
    else:
        print(tr('[!] Klasör bulunamadı.'))


def restore_cli():
    path = ask_paths(tr('Yedek dosyasının yolu (.tar) [Enter: yedekler klasöründen seç]: '))
    if not path:
        names = sorted(n for n in os.listdir(BACKUP_ROOT) if n.endswith(".tar")) if os.path.isdir(BACKUP_ROOT) else []
        if not names:
            print(tr('[i] {} içinde yedek yok.').format(BACKUP_ROOT))
            return
        for idx, name in enumerate(names, 1):
            print(f"  [{idx}] {name}")
        choice = input(tr('Numara (0: vazgeç): ')).strip()
        if not (choice.isdigit() and 1 <= int(choice) <= len(names)):
            return
        path = os.path.join(BACKUP_ROOT, names[int(choice) - 1])
    restore_vm(path)


def clone_cli(vm):
    name = input(tr('Klonun adı: ')).strip()
    if name:
        clone_vm(get_docker_cmd(), vm, name)


def settings_cli(vm):
    print(tr("[i] Değiştirmek istemediğiniz alanda Enter'a basın."))
    changes = {}
    for key, label in (("label", tr('Ad')), ("notes", tr('Not')), ("ram_gb", tr('RAM (GB)')), ("cpu_cores", "CPU"),
                       ("disk_gb", tr('Disk (GB, yalnızca büyür)')), ("web_port", tr('Web portu')), ("rdp_port", tr('RDP portu')),
                       ("vnc_port", tr('VNC portu')), ("extra_ports", tr('Port yönlendirme (2222:22,8080:80 | yok: -)')),
                       ("shared", tr('Paylaşımlı klasör (e/h)'))):
        current = vm["name"] if key == "label" else vm["config"].get(key, True if key == "shared" else "")
        value = input(f"  {label} [{current}]: ").strip()
        if value:
            changes[key] = value.lower() in ("e", "y") if key == "shared" else ("" if value == "-" else value)
    try:
        update_settings(vm, changes)
        print(tr('[+] Kaydedildi. Yeniden başlatınca uygulanır.'))
    except ValueError as e:
        print(f"[!] {e}")


def snapshot_cli(vm, action):
    docker = get_docker_cmd()
    names = list_snapshots(vm)
    if action == "take":
        take_snapshot(docker, vm, input(tr('Anlık görüntü adı: ')))
        return
    if not names:
        print(tr('[i] Anlık görüntü yok.'))
        return
    for idx, name in enumerate(names, 1):
        print(f"  [{idx}] {name}")
    choice = input(tr('Numara (0: vazgeç): ')).strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(names):
        return
    name = names[int(choice) - 1]
    if input(tr("'{}' için emin misiniz? (e/h): ").format(name)).strip().lower() not in ("e", "y"):
        return
    if action == "restore":
        restore_snapshot(docker, vm, name)
    else:
        delete_snapshot(vm, name)


def language_menu():
    print("\n--- Dil / Language ---")
    print(tr('  [1] Türkçe\n  [2] English\n  [0] Geri / Back'))
    choice = input("> ").strip()
    if choice in ("1", "2"):
        set_lang("tr" if choice == "1" else "en")
        print(tr('[+] Dil değiştirildi: Türkçe') if choice == "1" else "[+] Language changed: English")


def main():
    try:
        migrate_old_layout()
        print("==================================================")
        print(tr('      ZeroVM - Evrensel Sanal Sistem Yöneticisi   '))
        print("==================================================\n")
        system, distro = get_os_info()
        total_cpu, total_ram = get_host_specs()
        print(tr('[*] Ana Sistem : {} ({}) | Donanım: {} CPU, {} GB RAM').format(system.upper(), distro.capitalize(), total_cpu, total_ram))
        print(tr('[*] Veri Klasörü: {}').format(HOME_DIR))

        if system == "windows":
            kvm = setup_windows_environment(max(4, total_ram // 2), max(2, total_cpu // 2))
        elif system == "linux":
            kvm = setup_linux_environment(distro)
        else:
            print(tr('[!] Desteklenmeyen işletim sistemi.'))
            pause_and_exit(1)
        docker = get_docker_cmd()

        def on_vm(func):
            def run():
                vm = pick_vm(total_cpu, total_ram)
                if vm:
                    func(vm)
            return run

        def start(vm):
            launch_container(kvm, vm, vm["config"], ask_connection(vm, vm["config"]))

        def info(vm):
            print("\n" + vm_info(docker, vm))

        def system_menu():
            submenu(tr('Sistem'), [
                (tr('Yeni Kur'), lambda: install_new_menu(kvm, total_cpu, total_ram)),
                (tr('Ayarlar'), on_vm(settings_cli)),
                (tr('Klonla'), on_vm(clone_cli)),
                (tr('Bilgi'), on_vm(info)),
                (tr('Sil'), lambda: delete_single_vm(total_cpu, total_ram))])

        def power_menu():
            submenu(tr('Güç'), [
                (tr('Başlat'), on_vm(start)),
                (tr('Kapat'), on_vm(lambda vm: power_action(docker, vm, "stop"))),
                (tr('Yeniden Başlat'), on_vm(lambda vm: restart_vm(docker, kvm, vm))),
                (tr('Duraklat'), on_vm(lambda vm: power_action(docker, vm, "pause"))),
                (tr('Devam Ettir'), on_vm(lambda vm: power_action(docker, vm, "unpause"))),
                (tr('Zorla Kapat (veri kaybı olabilir)'), on_vm(lambda vm: power_action(docker, vm, "kill"))),
                (tr('Tümünü Kapat'), lambda: stop_containers_menu(total_cpu, total_ram))])

        def file_menu():
            submenu(tr('Dosya'), [
                (tr('Sisteme Dosya/Klasör Gönder'), on_vm(send_to_vm)),
                (tr('Sistemden Dosya/Klasör Al'), on_vm(receive_from_vm)),
                (tr('Paylaşım Klasörünü Aç'), on_vm(lambda vm: open_folder(get_shared_dir(vm)))),
                (tr('Sistem İçinden Nasıl Erişilir?'), on_vm(lambda vm: print(shared_help(vm))))])

        def backup_menu():
            submenu(tr('Yedek'), [(tr('Yedek Al'), on_vm(backup_cli)), (tr('Yedekten Yükle'), restore_cli)])

        def snapshot_menu():
            submenu(tr('Anlık Görüntü'), [
                (tr('Al'), on_vm(lambda vm: snapshot_cli(vm, "take"))),
                (tr('Geri Dön'), on_vm(lambda vm: snapshot_cli(vm, "restore"))),
                (tr('Sil'), on_vm(lambda vm: snapshot_cli(vm, "delete")))])

        def tools_menu():
            submenu(tr('Araçlar'), [
                (tr('Tarayıcıda Aç'), on_vm(lambda vm: open_web(docker, vm))),
                (tr('Günlükler'), on_vm(lambda vm: show_logs(docker, vm))),
                (tr('Kaynak Kullanımı'), lambda: show_stats(docker)),
                (tr('Depolama Klasörünü Aç'), on_vm(lambda vm: open_folder(vm["path"]))),
                (tr('İmajı Güncelle'), on_vm(lambda vm: update_image(docker, vm["image"]))),
                (tr('Kurulum Dosyalarını Temizle'), lambda: cleanup_media_menu(total_cpu, total_ram)),
                (tr('Arayüz Logolarını Sil'), delete_icons_cli)])

        menus = {"1": system_menu, "2": power_menu, "3": file_menu, "4": backup_menu, "5": tools_menu, "7": snapshot_menu, "8": language_menu}
        while True:
            print(tr('\n================ ZEROVM ANA MENÜ ================'))
            print(tr('  [1] Sistem\n  [2] Güç\n  [3] Dosya\n  [4] Yedek\n  [5] Araçlar\n  [7] Anlık Görüntü\n  [8] Dil / Language'))
            print(tr("  [6] ZeroVM'i Tamamen Kaldır\n  [0] Çıkış"))
            action = input(tr('\nSeçiminiz: ')).strip()
            if action in menus:
                menus[action]()
            elif action == "6":
                full_uninstall(total_cpu, total_ram)
                break
            elif action == "0":
                break
            else:
                print(tr('Geçersiz seçim.'))
    except (KeyboardInterrupt, EOFError):
        print(tr('\n[!] İşlem kullanıcı tarafından iptal edildi.'))
    except Exception as e:
        print(f"\n[!] Beklenmeyen hata: {e}")
    finally:
        pause_and_exit(0)


def ask_connection(item, cfg):
    print(tr('\n--- Bağlantı Yöntemi Seçin ---'))
    if item["family"] == "windows":
        print(tr('  [1] Web Tarayıcısı (noVNC - Tüm Windows Sürümleri)'))
        print(tr('  [2] Uzak Masaüstü (RDP - Windows 10/11 Tam Ekran & Sesli)'))
    else:
        print(tr('  [1] Web Tarayıcısı (noVNC - Tarayıcıda {})').format(item['name']))
        print(tr('  [2] Yerel VNC İstemcisi (Port {} - Tam Ekran)').format(cfg.get('vnc_port', DEFAULT_VNC_PORT)))
    return input(tr('Seçiminiz [Varsayılan: 1]: ')).strip() or "1"


if __name__ == "__main__":
    main()
