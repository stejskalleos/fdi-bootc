#!/usr/bin/env python3
import sys
import os

# Allow running directly (python app.py) or as a module (python -m fdi_tui.app)
if __name__ == "__main__" and __package__ is None:
    # Add the parent of fdi_tui to sys.path so absolute imports work
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from textual.app import App
from fdi_tui.screens import MainScreen, NetworkScreen, DiscoveryScreen, SSHScreen

class FDIApp(App):
    TITLE = "Foreman Discovery Image"
    SUB_TITLE = "Bootc Edition"

    SCREENS = {
        "main": MainScreen,
        "network": NetworkScreen,
        "discovery": DiscoveryScreen,
        "ssh": SSHScreen,
    }

    def on_mount(self) -> None:
        self.push_screen("main")


def main() -> None:
    app = FDIApp()
    app.run()


if __name__ == "__main__":
    main()
