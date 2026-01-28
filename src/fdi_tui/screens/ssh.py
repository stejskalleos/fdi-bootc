"""SSH configuration screen for FDI TUI."""

import subprocess
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Input, Label, Header, Footer, Checkbox
from textual.containers import Vertical, Horizontal, Center


class SSHScreen(Screen):
    """SSH configuration screen."""

    BINDINGS = [
        ("escape", "go_back", "Back"),
    ]

    CSS = """
    SSHScreen {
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

    #status {
        text-align: center;
        padding: 1;
        margin-top: 1;
    }

    #status.success {
        color: $success;
    }

    #status.error {
        color: $error;
    }

    #button-row {
        margin-top: 2;
        align: center middle;
    }

    #button-row Button {
        margin: 0 1;
    }

    #ssh-info {
        text-align: center;
        color: $text-muted;
        padding: 1;
        margin-top: 1;
    }

    Checkbox {
        margin: 1 0;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Vertical(id="form-container"):
                yield Static("SSH Configuration", id="title")

                yield Checkbox("Enable SSH Service", id="ssh-enabled", value=True)

                yield Label("Root Password:", classes="field-label")
                yield Input(
                    id="password",
                    placeholder="Enter new root password",
                    password=True
                )

                yield Label("Confirm Password:", classes="field-label")
                yield Input(
                    id="password-confirm",
                    placeholder="Confirm password",
                    password=True
                )

                yield Static("", id="status")
                yield Static("", id="ssh-info")

                with Horizontal(id="button-row"):
                    yield Button("Apply", id="btn-apply", variant="primary")
                    yield Button("Cancel", id="btn-cancel")
        yield Footer()

    def on_mount(self) -> None:
        """Update SSH info on mount."""
        self._update_ssh_info()

    def _update_ssh_info(self) -> None:
        """Update SSH connection information."""
        try:
            # Get current IP address
            result = subprocess.run(
                ["hostname", "-I"],
                capture_output=True,
                text=True,
                check=True
            )
            ip = result.stdout.strip().split()[0] if result.stdout.strip() else "unknown"
            self.query_one("#ssh-info", Static).update(f"Connect via: ssh root@{ip}")
        except Exception:
            self.query_one("#ssh-info", Static).update("")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-apply":
            self.apply_config()
        elif event.button.id == "btn-cancel":
            self.action_go_back()

    def apply_config(self) -> None:
        """Apply SSH configuration."""
        password = self.query_one("#password", Input).value
        password_confirm = self.query_one("#password-confirm", Input).value
        ssh_enabled = self.query_one("#ssh-enabled", Checkbox).value

        # Validate passwords match
        if password and password != password_confirm:
            self._set_status("Passwords do not match", "error")
            return

        try:
            # Enable/disable SSH service
            if ssh_enabled:
                subprocess.run(["systemctl", "enable", "sshd"], check=True)
                subprocess.run(["systemctl", "start", "sshd"], check=True)
            else:
                subprocess.run(["systemctl", "stop", "sshd"], check=True)
                subprocess.run(["systemctl", "disable", "sshd"], check=True)

            # Set root password if provided
            if password:
                process = subprocess.Popen(
                    ["chpasswd"],
                    stdin=subprocess.PIPE,
                    text=True
                )
                process.communicate(input=f"root:{password}")
                if process.returncode != 0:
                    raise RuntimeError("Failed to set password")

            status_msg = "SSH " + ("enabled" if ssh_enabled else "disabled")
            if password:
                status_msg += ", password updated"
            self._set_status(status_msg, "success")
            self.notify("SSH configuration applied", severity="information")

            # Clear password fields
            self.query_one("#password", Input).value = ""
            self.query_one("#password-confirm", Input).value = ""

            self._update_ssh_info()

        except Exception as e:
            self._set_status(f"Failed: {e}", "error")

    def _set_status(self, message: str, status_type: str = "info") -> None:
        """Set status message."""
        status = self.query_one("#status", Static)
        status.update(message)
        status.remove_class("success", "error")
        status.add_class(status_type)

    def action_go_back(self) -> None:
        """Go back to main menu."""
        self.app.pop_screen()
