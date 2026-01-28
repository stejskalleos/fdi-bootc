#!/usr/bin/env python3
"""Foreman Discovery Image TUI Application."""

import os
import sys

from textual.app import App
from textual.binding import Binding

from screens import MainScreen, NetworkScreen, DiscoveryScreen, SSHScreen


class FDIApp(App):
    """Foreman Discovery Image TUI Application."""

    TITLE = "Foreman Discovery Image"
    SUB_TITLE = "Bootc Edition"

    CSS = """
    Screen {
        background: $surface;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit", show=False),
        Binding("ctrl+q", "quit", "Quit", show=False),
    ]

    SCREENS = {
        "main": MainScreen,
        "network": NetworkScreen,
        "discovery": DiscoveryScreen,
        "ssh": SSHScreen,
    }

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.push_screen("main")


def main() -> None:
    """Main entry point."""
    # Suppress SSL warnings for self-signed certificates
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    app = FDIApp()
    app.run()


if __name__ == "__main__":
    main()
