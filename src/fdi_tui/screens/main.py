import os
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Header, Footer
from textual.containers import Vertical, Center
from textual.binding import Binding
from fdi_tui.lib.bindings import ScreenBindingsMixin, QUIT_BINDING

class MainScreen(ScreenBindingsMixin, Screen):
    BINDINGS = [
        Binding("d", "discovery", "Discovery"),
        Binding("n", "network", "Network"),
        Binding("s", "ssh", "SSH"),
        Binding("r", "reboot", "Reboot"),
        *QUIT_BINDING,
    ]
    CSS_PATH = "styles.css"

    def compose(self) -> ComposeResult:
        with Center():
            with Vertical(id="menu-container"):
                yield Static("Foreman Discovery Image", id="title")
                yield Static("Bootc Edition", id="subtitle")
                yield Button("Start Discovery", id="btn-discovery", classes="menu-button", variant="primary")
                yield Button("Network Configuration", id="btn-network", classes="menu-button")
                yield Button("SSH Settings", id="btn-ssh", classes="menu-button")
                yield Button("Reboot System", id="btn-reboot", classes="menu-button", variant="error")
                yield Static(self.debug(), id="debug")
        yield Footer()

    def debug(self) -> str:
        foreman_url = os.environ.get("FDI_FOREMAN_URL", "N/A")
        ssh_enabled = os.environ.get("FDI_SSH_ENABLED", "N/A")
        network_mode = os.environ.get("FDI_NETWORK_MODE", "dhcp")
        return f"Foreman URL: {foreman_url}\nSSH Enabled: {ssh_enabled}\nNetwork Mode: {network_mode}"

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        button_id = event.button.id
        if button_id == "btn-discovery":
            self.app.push_screen("discovery")
        elif button_id == "btn-network":
            self.app.push_screen("network")
        elif button_id == "btn-ssh":
            self.app.push_screen("ssh")
        elif button_id == "btn-reboot":
            self.action_reboot()

    def action_discovery(self) -> None:
        """Navigate to discovery screen."""
        self.app.push_screen("discovery")

    def action_network(self) -> None:
        """Navigate to network screen."""
        self.app.push_screen("network")

    def action_ssh(self) -> None:
        """Navigate to SSH screen."""
        self.app.push_screen("ssh")

    def action_reboot(self) -> None:
        """Reboot the system."""
        import subprocess
        self.notify("Rebooting system...", severity="warning")
        subprocess.run(["systemctl", "reboot"], check=False)
