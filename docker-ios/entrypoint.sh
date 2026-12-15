#!/bin/bash
set -e

export DISPLAY=:0
export WINDOW=1

# Donanım GPU (/dev/dri) yoksa yazılım Vulkan (Lavapipe) kullan
if [ ! -d "/dev/dri" ] || [ -z "$(ls -A /dev/dri 2>/dev/null)" ]; then
    export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json
fi

Xvfb :0 -screen 0 1280x800x24 &
sleep 1
openbox &

# ZeroVM standart noVNC (8006) ve VNC (5900) portları
x11vnc -display :0 -forever -nopw -shared -rfbport 5900 &
websockify --web=/usr/share/novnc/ 8006 localhost:5900 &

# Paylaşılan klasörü iOS Dosyalar/Safari uygulamasından (http://10.0.2.2:8080) erişilebilir yap
python3 -m http.server 8080 --directory /shared &

mkdir -p /storage/vms
rm -rf /opt/vphone/vms
ln -s /storage/vms /opt/vphone/vms

cd /opt/vphone

DEVICE_MODEL="${DEVICE:-iPhone17,3}"
IOS_VER="${VERSION:-26.6.2}"
SCALE_VAL="${SCALE:-1}"
TRIM_FLAG=""
[ "${TRIM:-1}" = "1" ] && TRIM_FLAG="--trim"

if [ -z "$(ls -A /storage/vms 2>/dev/null)" ]; then
    echo "[ZeroVM-iOS] İlk kurulum başlatılıyor (${DEVICE_MODEL} - iOS ${IOS_VER})..."
    echo "[ZeroVM-iOS] IPSW indirme ve firmware yaması 45-90 dakika sürebilir."
    ./setup/create-vm.sh --device "${DEVICE_MODEL}" --ios "${IOS_VER}" --scale "${SCALE_VAL}" ${TRIM_FLAG}
fi

echo "[ZeroVM-iOS] iOS sanal makinesi başlatılıyor..."
exec ./setup/start-vm.sh ${TRIM_FLAG}
