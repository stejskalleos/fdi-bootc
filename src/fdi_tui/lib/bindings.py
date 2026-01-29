from textual.binding import Binding

COMMON_BINDINGS = [
    Binding("escape", "go_back", "Back"),
    Binding("q", "quit", "Quit"),
]

GO_BACK_BINDING = [
    Binding("escape", "go_back", "Back"),
]

QUIT_BINDING = [
    Binding("q", "quit", "Quit"),
]


class ScreenBindingsMixin:
    def action_go_back(self) -> None:
        self.app.pop_screen()

    def action_quit(self) -> None:
        self.app.exit()
