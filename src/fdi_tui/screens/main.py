"""Main menu screen for FDI TUI."""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Header, Footer
from textual.containers import Vertical, Center


class MainScreen(Screen):
    """Main menu screen with navigation options."""

    BINDINGS = [
        ("d", "discovery", "Discovery"),
        ("n", "network", "Network"),
        ("s", "ssh", "SSH"),
        ("r", "reboot", "Reboot"),
        ("q", "quit", "Quit"),
    ]

    CSS = """
    MainScreen {
        align: center middle;
    }

    #title {
        text-align: center;
        text-style: bold;
        color: $accent;
        padding: 1;
    }

    #subtitle {
        text-align: center;
        color: $text-muted;
        padding-bottom: 2;
    }

    .menu-button {
        width: 100%;
        margin: 1;
    }

    #menu-container {
        width: 50;
        height: auto;
        padding: 2;
        border: solid $primary;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Vertical(id="menu-container"):
                yield Static("Foreman Discovery Image", id="title")
                yield Static("Bootc Edition", id="subtitle")
                yield Button("Start Discovery", id="btn-discovery", classes="menu-button", variant="primary")
                yield Button("Network Configuration", id="btn-network", classes="menu-button")
                yield Button("SSH Settings", id="btn-ssh", classes="menu-button")
                yield Button("Reboot System", id="btn-reboot", classes="menu-button", variant="error")
        yield Footer()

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

    def action_quit(self) -> None:
        """Quit the application."""
        self.app.exit()
