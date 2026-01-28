# Foreman Discovery Image - Bootc Replacement
# Based on CentOS Stream 10 bootable container

FROM quay.io/centos-bootc/centos-bootc:stream10

# Install required packages
RUN dnf install -y \
    python3 \
    python3-pip \
    ansible-core \
    openssh-server \
    && dnf clean all

# Copy Python application
COPY requirements.txt /opt/fdi/requirements.txt
RUN pip3 install --no-cache-dir -r /opt/fdi/requirements.txt

# Copy application source
COPY src/ /opt/fdi/src/
COPY config/ /opt/fdi/config/

# Copy systemd service units
COPY systemd/fdi-tui.service /usr/lib/systemd/system/fdi-tui.service
COPY systemd/fdi-api.service /usr/lib/systemd/system/fdi-api.service

# Enable services
RUN systemctl enable fdi-tui.service && \
    systemctl enable fdi-api.service && \
    systemctl enable sshd.service

# Create fdi user for running services
RUN useradd -r -s /sbin/nologin fdi

# Set permissions
RUN chmod +x /opt/fdi/src/fdi_tui/app.py && \
    chmod +x /opt/fdi/src/fdi_api/server.py

# Validate bootc image
RUN bootc container lint

# Required labels for bootc
LABEL containers.bootc 1
LABEL ostree.bootable 1

ENV container=oci
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
