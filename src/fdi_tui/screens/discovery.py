import os
import requests
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Input, Label, Header, Footer, LoadingIndicator
from textual.containers import Vertical, Horizontal, Center
from textual.worker import Worker, WorkerState

from fdi_tui.lib.bindings import ScreenBindingsMixin, COMMON_BINDINGS


class DiscoveryScreen(ScreenBindingsMixin, Screen):
    BINDINGS = COMMON_BINDINGS

    CSS_PATH = "styles.css"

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
        try:
            url = self.query_one("#foreman-url", Input).value.strip().rstrip("/")
            if not url:
                self._set_status("Please enter a URL", "error")
                self.notify("Please enter a URL first", severity="warning")
                return

            self._set_status("Detecting server type...", "info")
            self.query_one("#loading", LoadingIndicator).display = True
            self.run_worker(self._detect_server_worker(url), name="detect_server", exit_on_error=False)
        except Exception as e:
            self._set_status(f"Failed to detect server: {e}", "error")
            self.notify(f"Failed to detect server: {e}", severity="error")
            self.query_one("#loading", LoadingIndicator).display = False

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
                f"{url}/status",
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
                f"{url}/features",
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
                error_msg = str(event.worker.error)
                self._set_status(f"Detection failed: {error_msg}", "error")
                self.notify(f"Detection failed: {error_msg}", severity="error")

        elif event.worker.name == "submit_facts":
            if event.state == WorkerState.SUCCESS:
                result = event.worker.result
                if result["success"]:
                    self._set_status("Facts submitted successfully!", "success")
                    self.notify("Discovery completed successfully!", severity="information")
                else:
                    # Parse error message from response
                    error_msg = self._parse_error_message(result["response_text"])
                    self._set_status(f"Error: {error_msg}", "error")
                    self.notify(f"Submission failed: {error_msg}", severity="error")
            elif event.state == WorkerState.ERROR:
                error_msg = str(event.worker.error)
                self._set_status(f"Submission failed: {error_msg}", "error")
                self.notify(f"Error: {error_msg}", severity="error")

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
        self.run_worker(self._submit_facts_worker(), name="submit_facts", exit_on_error=False)

    async def _submit_facts_worker(self) -> dict:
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

        # Return result dict instead of raising exception
        # This allows the UI to handle errors gracefully
        return {
            "success": response.status_code in (200, 201),
            "status_code": response.status_code,
            "response_text": response.text,
            "facts": facts
        }

    def _set_status(self, message: str, status_type: str = "info") -> None:
        """Set status message."""
        status = self.query_one("#status", Static)
        status.update(message)
        status.remove_class("success", "error", "info")
        status.add_class(status_type)

    def _parse_error_message(self, response_text: str) -> str:
        """Parse error message from server response."""
        try:
            import json
            data = json.loads(response_text)
            if isinstance(data, dict):
                # Try common error message fields
                if "message" in data:
                    return data["message"]
                if "error" in data:
                    if isinstance(data["error"], dict):
                        return data["error"].get("message", str(data["error"]))
                    return str(data["error"])
                if "errors" in data:
                    errors = data["errors"]
                    if isinstance(errors, list):
                        return "; ".join(str(e) for e in errors)
                    return str(errors)
            return response_text
        except (json.JSONDecodeError, ValueError):
            # If not JSON, return as-is (truncated if too long)
            if len(response_text) > 200:
                return response_text[:200] + "..."
            return response_text

