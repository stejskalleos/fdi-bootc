"""Discovery screen for FDI TUI."""

import os
import requests
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Input, Label, Header, Footer, LoadingIndicator
from textual.containers import Vertical, Horizontal, Center
from textual.worker import Worker, WorkerState


class DiscoveryScreen(Screen):
    """Discovery configuration and submission screen."""

    BINDINGS = [
        ("escape", "go_back", "Back"),
    ]

    CSS = """
    DiscoveryScreen {
        align: center middle;
    }

    #form-container {
        width: 70;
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

    #status.info {
        color: $accent;
    }

    #button-row {
        margin-top: 2;
        align: center middle;
    }

    #button-row Button {
        margin: 0 1;
    }

    #server-type {
        text-align: center;
        color: $text-muted;
        padding: 1;
    }

    LoadingIndicator {
        height: 3;
    }
    """

    def __init__(self) -> None:
        super().__init__()
        self._server_type: str | None = None
        self._facts_endpoint: str | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Vertical(id="form-container"):
                yield Static("Foreman Discovery", id="title")

                yield Label("Foreman/Proxy URL:", classes="field-label")
                yield Input(
                    id="foreman-url",
                    placeholder="https://foreman.example.com",
                    value=os.environ.get("FDI_FOREMAN_URL", "")
                )

                yield Static("", id="server-type")
                yield Static("", id="status")
                yield LoadingIndicator(id="loading")

                with Horizontal(id="button-row"):
                    yield Button("Detect Server", id="btn-detect", variant="default")
                    yield Button("Submit Facts", id="btn-submit", variant="primary")
                    yield Button("Back", id="btn-back")
        yield Footer()

    def on_mount(self) -> None:
        """Hide loading indicator on mount."""
        self.query_one("#loading", LoadingIndicator).display = False

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-detect":
            self.detect_server()
        elif event.button.id == "btn-submit":
            self.submit_facts()
        elif event.button.id == "btn-back":
            self.action_go_back()

    def detect_server(self) -> None:
        """Detect server type (Foreman or Smart Proxy)."""
        url = self.query_one("#foreman-url", Input).value.strip().rstrip("/")
        if not url:
            self._set_status("Please enter a URL", "error")
            return

        self._set_status("Detecting server type...", "info")
        self.query_one("#loading", LoadingIndicator).display = True
        self.run_worker(self._detect_server_worker(url), name="detect_server")

    async def _detect_server_worker(self, url: str) -> tuple[str, str]:
        """Worker to detect server type."""
        return self._detect_server_type(url)

    def _detect_server_type(self, url: str) -> tuple[str, str]:
        """
        Detect if URL is Foreman or Smart Proxy.
        Returns (server_type, facts_endpoint)
        """
        # Try Foreman API first - check /api/v2/status
        try:
            response = requests.get(
                f"{url}/api/v2/status",
                headers={"Accept": "application/json"},
                timeout=5,
                verify=False
            )
            if response.status_code == 200:
                return ("foreman", f"{url}/api/v2/discovered_hosts/facts")
        except requests.RequestException:
            pass

        # Try Smart Proxy - check /version
        try:
            response = requests.get(
                f"{url}/version",
                headers={"Accept": "application/json"},
                timeout=5,
                verify=False
            )
            if response.status_code == 200:
                return ("proxy", f"{url}/discovery/create")
        except requests.RequestException:
            pass

        raise ConnectionError(f"Cannot determine server type for {url}")

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        """Handle worker state changes."""
        self.query_one("#loading", LoadingIndicator).display = False

        if event.worker.name == "detect_server":
            if event.state == WorkerState.SUCCESS:
                self._server_type, self._facts_endpoint = event.worker.result
                server_type_display = "Foreman Server" if self._server_type == "foreman" else "Smart Proxy"
                self.query_one("#server-type", Static).update(f"Detected: {server_type_display}")
                self._set_status("Server detected successfully", "success")
            elif event.state == WorkerState.ERROR:
                self._set_status(f"Detection failed: {event.worker.error}", "error")

        elif event.worker.name == "submit_facts":
            if event.state == WorkerState.SUCCESS:
                self._set_status("Facts submitted successfully!", "success")
                self.notify("Discovery completed successfully!", severity="information")
            elif event.state == WorkerState.ERROR:
                self._set_status(f"Submission failed: {event.worker.error}", "error")

    def submit_facts(self) -> None:
        """Submit facts to Foreman/Proxy."""
        url = self.query_one("#foreman-url", Input).value.strip().rstrip("/")
        if not url:
            self._set_status("Please enter a URL", "error")
            return

        # Detect server if not already done
        if not self._facts_endpoint:
            try:
                self._server_type, self._facts_endpoint = self._detect_server_type(url)
            except ConnectionError as e:
                self._set_status(str(e), "error")
                return

        self._set_status("Collecting and submitting facts...", "info")
        self.query_one("#loading", LoadingIndicator).display = True
        self.run_worker(self._submit_facts_worker(), name="submit_facts")

    async def _submit_facts_worker(self) -> bool:
        """Worker to submit facts."""
        # Import here to avoid circular imports
        import sys
        sys.path.insert(0, "/opt/fdi/src")
        from fdi_facts.collector import FactsCollector

        collector = FactsCollector()
        facts = collector.collect()

        response = requests.post(
            self._facts_endpoint,
            json={"facts": facts},
            headers={"Content-Type": "application/json"},
            timeout=30,
            verify=False
        )

        if response.status_code not in (200, 201):
            raise RuntimeError(f"Server returned {response.status_code}: {response.text}")

        return True

    def _set_status(self, message: str, status_type: str = "info") -> None:
        """Set status message."""
        status = self.query_one("#status", Static)
        status.update(message)
        status.remove_class("success", "error", "info")
        status.add_class(status_type)

    def action_go_back(self) -> None:
        """Go back to main menu."""
        self.app.pop_screen()
