"""Network configuration screen for FDI TUI."""

import subprocess
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Input, Label, Header, Footer, RadioButton, RadioSet
from textual.containers import Vertical, Horizontal, Center
from textual.validation import Validator, ValidationResult
import ipaddress


class IPValidator(Validator):
    """Validate IPv4 address format."""

    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success()  # Allow empty for optional fields
        try:
            ipaddress.IPv4Address(value)
            return self.success()
        except ValueError:
            return self.failure("Invalid IP address format")


class NetmaskValidator(Validator):
    """Validate netmask (CIDR or dotted decimal)."""

    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success()
        # Try CIDR notation (e.g., /24 or just 24)
        cidr_value = value.lstrip("/")
        try:
            cidr = int(cidr_value)
            if 0 <= cidr <= 32:
                return self.success()
        except ValueError:
            pass
        # Try dotted decimal notation
        try:
            ipaddress.IPv4Address(value)
            return self.success()
        except ValueError:
            return self.failure("Invalid netmask format (use /24 or 255.255.255.0)")


class NetworkScreen(Screen):
    """Network configuration screen."""

    BINDINGS = [
        ("escape", "go_back", "Back"),
    ]

    CSS = """
    NetworkScreen {
        align: center middle;
    }

    #form-container {
        width: 60;
        height: auto;
        padding: 2;
        border: solid $primary;
    }

    #title {
        text-align: center;
        text-style: bold;
        color: $accent;
        padding: 1;
    }

    .field-label {
        margin-top: 1;
    }

    Input {
        margin-bottom: 1;
    }

    Input.-invalid {
        border: tall $error;
    }

    Input.-valid {
        border: tall $success 60%;
    }

    #button-row {
        margin-top: 2;
        align: center middle;
    }

    #button-row Button {
        margin: 0 1;
    }

    #manual-config {
        display: none;
    }

    #manual-config.visible {
        display: block;
    }

    RadioSet {
        margin: 1 0;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Vertical(id="form-container"):
                yield Static("Network Configuration", id="title")

                yield Label("Network Mode:")
                with RadioSet(id="network-mode"):
                    yield RadioButton("DHCP (Automatic)", id="radio-dhcp", value=True)
                    yield RadioButton("Manual Configuration", id="radio-manual")

                with Vertical(id="manual-config"):
                    yield Label("IP Address:", classes="field-label")
                    yield Input(
                        id="ip",
                        placeholder="192.168.1.100",
                        validators=[IPValidator()],
                        validate_on=["blur"]
                    )

                    yield Label("Netmask:", classes="field-label")
                    yield Input(
                        id="netmask",
                        placeholder="255.255.255.0 or /24",
                        validators=[NetmaskValidator()],
                        validate_on=["blur"]
                    )

                    yield Label("Gateway:", classes="field-label")
                    yield Input(
                        id="gateway",
                        placeholder="192.168.1.1",
                        validators=[IPValidator()],
                        validate_on=["blur"]
                    )

                    yield Label("DNS Server:", classes="field-label")
                    yield Input(
                        id="dns",
                        placeholder="8.8.8.8",
                        validators=[IPValidator()],
                        validate_on=["blur"]
                    )

                    yield Label("Domain Name (optional):", classes="field-label")
                    yield Input(
                        id="domain",
                        placeholder="example.com"
                    )

                with Horizontal(id="button-row"):
                    yield Button("Apply", id="btn-apply", variant="primary")
                    yield Button("Cancel", id="btn-cancel")
        yield Footer()

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        """Handle network mode change."""
        manual_config = self.query_one("#manual-config")
        if event.pressed.id == "radio-manual":
            manual_config.add_class("visible")
        else:
            manual_config.remove_class("visible")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-apply":
            self.apply_config()
        elif event.button.id == "btn-cancel":
            self.action_go_back()

    def apply_config(self) -> None:
        """Apply network configuration."""
        radio_set = self.query_one("#network-mode", RadioSet)
        is_dhcp = radio_set.pressed_button.id == "radio-dhcp"

        try:
            # Get the primary network interface
            interface = self._get_primary_interface()

            if is_dhcp:
                self._apply_dhcp(interface)
                self.notify("DHCP configuration applied", severity="information")
            else:
                # Validate manual config
                ip = self.query_one("#ip", Input).value
                netmask = self.query_one("#netmask", Input).value
                gateway = self.query_one("#gateway", Input).value
                dns = self.query_one("#dns", Input).value
                domain = self.query_one("#domain", Input).value

                if not all([ip, netmask, gateway]):
                    self.notify("IP, Netmask, and Gateway are required", severity="error")
                    return

                self._apply_static(interface, ip, netmask, gateway, dns, domain)
                self.notify("Static configuration applied", severity="information")

            self.app.pop_screen()

        except Exception as e:
            self.notify(f"Failed to apply config: {e}", severity="error")

    def _get_primary_interface(self) -> str:
        """Get the primary network interface name."""
        result = subprocess.run(
            ["nmcli", "-t", "-f", "DEVICE,TYPE", "device", "status"],
            capture_output=True,
            text=True,
            check=True
        )
        for line in result.stdout.strip().split("\n"):
            if "ethernet" in line.lower():
                return line.split(":")[0]
        raise RuntimeError("No ethernet interface found")

    def _apply_dhcp(self, interface: str) -> None:
        """Apply DHCP configuration."""
        subprocess.run(
            ["nmcli", "connection", "modify", interface, "ipv4.method", "auto"],
            check=True
        )
        subprocess.run(
            ["nmcli", "connection", "up", interface],
            check=True
        )

    def _apply_static(self, interface: str, ip: str, netmask: str, gateway: str,
                      dns: str = "", domain: str = "") -> None:
        """Apply static IP configuration."""
        # Convert netmask to CIDR if needed
        if not netmask.startswith("/"):
            try:
                # Try to convert dotted decimal to CIDR
                netmask_int = int(ipaddress.IPv4Address(netmask))
                cidr = bin(netmask_int).count("1")
                netmask = f"/{cidr}"
            except ValueError:
                netmask = f"/{netmask}"

        # Build the address string
        address = f"{ip}{netmask}"

        # Apply configuration
        subprocess.run(
            ["nmcli", "connection", "modify", interface,
             "ipv4.method", "manual",
             "ipv4.addresses", address,
             "ipv4.gateway", gateway],
            check=True
        )

        if dns:
            subprocess.run(
                ["nmcli", "connection", "modify", interface, "ipv4.dns", dns],
                check=True
            )

        if domain:
            subprocess.run(
                ["nmcli", "connection", "modify", interface, "ipv4.dns-search", domain],
                check=True
            )

        subprocess.run(
            ["nmcli", "connection", "up", interface],
            check=True
        )

    def action_go_back(self) -> None:
        """Go back to main menu."""
        self.app.pop_screen()
