# Foreman Discovery Image - Bootc Edition

A modern replacement for the [Foreman Discovery Image](https://github.com/theforeman/foreman-discovery-image) using bootable containers (bootc) based on CentOS Stream 10.

## Features

- **Bootable Container Image**: Built on CentOS Stream 10 bootc for easy deployment and updates
- **Modern TUI**: Text-based user interface built with [Textual](https://github.com/Textualize/textual)
- **Auto-detection**: Automatically detects whether the provided URL is a Foreman instance or Smart Proxy
- **Network Configuration**: Support for DHCP and manual IP configuration
- **SSH Access**: Configurable SSH access with password authentication
- **Reboot API**: RESTful API for remote reboot (compatible with Foreman Discovery plugin)
- **Ansible Facts**: System facts collection using ansible-core

## Quick Start

### Building the Container Image

```bash
# Build the container image
podman build -t fdi-bootc:latest .

# Optionally, push to a registry
podman push fdi-bootc:latest quay.io/your-org/fdi-bootc:latest
```

### Converting to Bootable Disk Image

Use [bootc-image-builder](https://github.com/osbuild/bootc-image-builder) to create bootable disk images:

```bash
# Create a QCOW2 image for VMs
sudo podman run \
    --rm \
    --privileged \
    --pull=newer \
    --security-opt label=type:unconfined_t \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    -v ./output:/output \
    quay.io/centos-bootc/bootc-image-builder:latest \
    --type qcow2 \
    --local \
    localhost/fdi-bootc:latest

# Create an ISO image for bare metal
sudo podman run \
    --rm \
    --privileged \
    --pull=newer \
    --security-opt label=type:unconfined_t \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    -v ./output:/output \
    quay.io/centos-bootc/bootc-image-builder:latest \
    --type iso \
    --local \
    localhost/fdi-bootc:latest
```

## Configuration

Configuration can be set via environment variables. These can be:

1. Set in `/etc/fdi/fdi.conf` on the booted system
2. Passed via kernel command line
3. Pre-configured in the container image

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FDI_FOREMAN_URL` | Foreman or Smart Proxy URL | (none) |
| `FDI_NETWORK_MODE` | Network mode: `dhcp` or `manual` | `dhcp` |
| `FDI_API_PORT` | Port for the reboot API | `8080` |
| `FDI_SSH_ENABLED` | Enable SSH service | `true` |

### Example Configuration

```bash
# /etc/fdi/fdi.conf
FDI_FOREMAN_URL=https://foreman.example.com
FDI_NETWORK_MODE=dhcp
FDI_API_PORT=8080
FDI_SSH_ENABLED=true
```

## Usage

### TUI Interface

When the system boots, a text-based user interface is displayed on the console with the following options:

1. **Start Discovery**: Enter the Foreman/Proxy URL and submit system facts
2. **Network Configuration**: Configure network settings (DHCP or manual)
3. **SSH Settings**: Enable/disable SSH and set root password
4. **Reboot System**: Reboot the machine

### Keyboard Shortcuts

- `d` - Go to Discovery screen
- `n` - Go to Network Configuration
- `s` - Go to SSH Settings
- `r` - Reboot system
- `q` - Quit (returns to login prompt)
- `Escape` - Go back to previous screen

### API Endpoints

The reboot API runs on port 8080 (configurable) and provides the following endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/reboot` | PUT/POST | Trigger system reboot |
| `/bmc/<hostname>/chassis/power/cycle` | PUT | BMC-compatible power cycle (for Foreman compatibility) |
| `/health` | GET | Health check |
| `/version` | GET | API version |

### Example API Usage

```bash
# Trigger reboot
curl -X PUT http://192.168.1.100:8080/reboot

# BMC-compatible reboot (for Foreman)
curl -X PUT http://192.168.1.100:8080/bmc/ignored/chassis/power/cycle

# Health check
curl http://192.168.1.100:8080/health
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Bootc Container Image                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  systemd    │  │ fdi-tui     │  │     fdi-api         │  │
│  │  (init)     │  │ (Textual)   │  │     (Flask)         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ NetworkMgr  │  │ ansible     │  │     sshd            │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
        │                   │                    │
        │                   │                    │
        ▼                   ▼                    ▼
   ┌─────────┐      ┌─────────────┐       ┌───────────┐
   │ Network │      │   Foreman   │       │    SSH    │
   │  Config │      │   Server    │       │   Access  │
   └─────────┘      └─────────────┘       └───────────┘
```

## Development

### Prerequisites

- Python 3.9+
- podman (for building container images)

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the TUI locally (for testing)
cd src
python -m fdi_tui.app

# Run the API locally
cd src
python -m fdi_api.server

# Test facts collection
cd src
python -m fdi_facts.collector
```

### Project Structure

```
fdi_bootc/
├── Containerfile              # Container build file
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── src/
│   ├── fdi_tui/               # TUI application
│   │   ├── app.py             # Main application
│   │   └── screens/           # TUI screens
│   ├── fdi_api/               # Reboot API
│   │   └── server.py          # Flask server
│   └── fdi_facts/             # Facts collection
│       └── collector.py       # Ansible facts wrapper
├── systemd/
│   ├── fdi-tui.service        # TUI systemd unit
│   └── fdi-api.service        # API systemd unit
└── config/
    └── fdi.conf               # Default configuration
```

## Compatibility

This project is designed to be compatible with the Foreman Discovery plugin. It supports:

- Facts submission to Foreman (`/api/v2/discovered_hosts/facts`)
- Facts submission via Smart Proxy (`/discovery/create`)
- BMC-compatible reboot API

## License

This project is open source. See the LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.
