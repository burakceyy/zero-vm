FROM fedora:43

WORKDIR /opt/vphone

RUN dnf -y update && dnf -y install \
    git sudo procps-ng python3 \
    xorg-x11-server-Xvfb x11vnc openbox novnc python3-websockify \
    mesa-vulkan-drivers vulkan-loader vulkan-tools \
    usbutils kmod \
    && dnf clean all

RUN git clone --recursive https://github.com/YahiaAngelo/vphone-linux /opt/vphone \
    && chmod +x setup/*.sh *.sh \
    && ./setup/setup.sh

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8006 5900
VOLUME ["/storage", "/shared"]

ENTRYPOINT ["/entrypoint.sh"]
