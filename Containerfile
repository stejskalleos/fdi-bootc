# Begin with a standard bootc base image that is reused as a "builder" for the custom image.
FROM quay.io/centos-bootc/centos-bootc:stream10 as builder
# Configure and override source RPM repositories, if necessary. This step is not required when building up from minimal unless referencing specific content views or target mirrored/snapshotted/pinned versions of content.
# Add additional repositories to apply customizations to the image. However, referencing a custom manifest in this step is not currently supported without forking the code.
# Build the root file system using the specified repositories and non-RPM content from the "builder" base image.
# If no repositories are defined, the default build will be used. You can modify the scope of packages in the base image by changing the manifest between the "standard" and "minimal" sets.
# RUN /usr/libexec/bootc-base-imagectl build-rootfs --manifest=minimal /target-rootfs

# Create a new, empty image from scratch.
# FROM scratch
# Copy the root file system built in the previous step into this image.
# COPY --from=builder /target-rootfs/ /

# Apply customizations to the image. This syntax uses "heredocs" https://www.docker.com/blog/introduction-to-heredocs-in-dockerfiles/ to pass multi-line arguments in a more readable format.
RUN <<EORUN
# Set pipefail to display failures within the heredoc and avoid false-positive successful builds.
set -xeuo pipefail
dnf -y install NetworkManager openssh-server python3 python3-pip ansible-core
dnf clean all
rm /var/{log,cache,lib}/* -rf
bootc container lint
EORUN

COPY requirements.txt /tmp/requirements.txt
RUN pip3 install -r /tmp/requirements.txt
RUN rm -f /tmp/requirements.txt

# TODO: Check the sshd_config file for the correct settings
RUN echo "root:${FDI_ROOT_PASSWD}" | chpasswd && \
    sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config && \
    sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config

RUN mkdir -p /opt/fdi/src
COPY src/ /opt/fdi/src/

# The TUI Wrapper
COPY <<EOF /usr/local/bin/foreman-discovery
#!/bin/bash
# Ensure the terminal is initialized properly for Textual
export TERM=linux
/usr/bin/python3 /opt/fdi/src/fdi_tui/app.py
EOF
RUN chmod +x /usr/local/bin/foreman-discovery

# The Systemd Service
COPY <<EOF /etc/systemd/system/fdi-tui.service
[Unit]
Description=Foreman Discovery TUI
After=network-online.target
Before=multi-user.target
Conflicts=getty@tty1.service

[Service]
Type=oneshot
StandardInput=tty
StandardOutput=tty
TTYPath=/dev/tty1
ExecStart=/usr/local/bin/foreman-discovery
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

RUN systemctl enable fdi-tui.service sshd

# Define required labels for this bootc image to be recognized as such.
LABEL containers.bootc 1
LABEL ostree.bootable 1
# https://pagure.io/fedora-kiwi-descriptions/pull-request/52
ENV container=oci
# Optional labels that only apply when running this image as a container. These keep the default entry point running under systemd.
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
