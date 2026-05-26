import sys
from pathlib import Path

import pyperclip
from textual import events
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Input, Markdown, TextArea

NOTES_DIR = Path("~/notes").expanduser()
AUTOSAVE_SECONDS = 30

THEMES = {
    "light": {"bg": "#e6e3dd", "panel": "#f3f0ea", "text": "#33332e",
              "border": "#bdb9b1", "editor": "github_light"},
    "grey":  {"bg": "#4a4a4a", "panel": "#585858", "text": "#dcdcdc",
              "border": "#6a6a6a", "editor": "monokai"},
    "dark":  {"bg": "#1e1e1e", "panel": "#2a2a2a", "text": "#c8c4bc",
              "border": "#3a3a3a", "editor": "monokai"},
}
MODE_ORDER = ["light", "grey", "dark"]

HELP_TEXT = """# notes-tui — Help

Type a command in the bar at the bottom and press **Enter**.

## Shortcuts

| Key | What it does |
| --- | --- |
| **F1** | Show this help screen |
| **Shift+Tab** | Toggle focus between NOTES editor and CMD bar |

## Commands

| Command | What it does | Example |
| --- | --- | --- |
| `folder <path>` | Change which folder your notes live in | `folder D:/my-notes` |
| `open <name>` | Load a note from the current folder | `open ideas` |
| `save` | Save the current buffer | `save` |
| `save <name>` | Save as a new filename | `save draft2` |
| `new <name>` | Create a blank note and load it | `new meeting` |
| `list` | Show every note in this panel | `list` |
| `copy` | Copy the whole buffer to clipboard | `copy` |
| `copy <section>` | Copy one section by heading text | `copy Setup` |
| `preview` | Force-refresh this panel | `preview` |
| `clear` | Empty the editor | `clear` |
| `mode` | Cycle theme: light → grey → dark | `mode` |
| `mode <name>` | Jump to a specific theme | `mode dark` |
| `help` | Show this screen | `help` |

## Tips

- Notes live in the folder you passed on the command line
  (or `~/notes/` if you didn't pass one) as `.md` files.
- The `.md` extension is optional in every command.
- The preview updates live as you type in the left panel.
- The current file auto-saves every 30 seconds once you've run `new` or `open`.
- `copy <section>` matches any heading containing the text you give it
  (case-insensitive) and copies until the next heading of equal or higher level.
"""


def resolve_path(name: str) -> Path:
    """Return the .md path for a note name, adding extension if missing."""
    name = name.strip()
    if not name.endswith(".md"):
        name += ".md"
    return NOTES_DIR / name


def load_file(name: str) -> str:
    """Read a note from disk, returning its text."""
    path = resolve_path(name)
    return path.read_text(encoding="utf-8")


def save_file(name: str, content: str) -> Path:
    """Write content to a note and return the path written."""
    path = resolve_path(name)
    path.write_text(content, encoding="utf-8")
    return path


def list_notes() -> str:
    """Return a markdown listing of every .md file in the notes dir."""
    files = sorted(NOTES_DIR.glob("*.md"))
    if not files:
        return "# Notes\n\n_(none yet)_"
    lines = ["# Notes", ""] + [f"- {file.stem}" for file in files]
    return "\n".join(lines)


def extract_section(content: str, heading: str) -> str:
    """Return the markdown section whose heading contains the given text."""
    lines = content.splitlines()
    needle = heading.strip().lower()
    start = -1
    start_level = 0
    for index, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("#") and needle in stripped.lower():
            start = index
            start_level = len(stripped) - len(stripped.lstrip("#"))
            break
    if start == -1:
        return content
    end = len(lines)
    for index in range(start + 1, len(lines)):
        stripped = lines[index].lstrip()
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            if level <= start_level:
                end = index
                break
    return "\n".join(lines[start:end])


def copy_to_clipboard(text: str) -> None:
    """Push text to the system clipboard."""
    pyperclip.copy(text)


class NotesApp(App):
    """Three-panel markdown notes TUI."""

    BINDINGS = [("f1", "show_help", "Help")]

    CSS = """
    $accent: #f5d22b;

    #panels { height: 1fr; }
    TextArea, Markdown { width: 50%; height: 100%; }
    Markdown { padding: 1 2; overflow-y: auto; }
    Input { dock: bottom; height: 3; }
    TextArea, Markdown, Input {
        border-title-color: $accent;
        border-title-style: bold;
    }
    """

    def __init__(self) -> None:
        super().__init__()
        self.current_file: str | None = None
        self.mode_name = "dark"

    def compose(self) -> ComposeResult:
        """Build the three-panel layout."""
        with Vertical():
            with Horizontal(id="panels"):
                editor = TextArea.code_editor("", language="markdown")
                editor.border_title = "▸ NOTES"
                yield editor
                preview = Markdown("")
                preview.border_title = "▸ PREVIEW"
                preview.can_focus = True
                yield preview
            command_bar = Input(placeholder="> type a command and press Enter (try: help, or press F1)")
            command_bar.border_title = "▸ CMD"
            yield command_bar

    def on_mount(self) -> None:
        """Show the welcome screen, apply the default theme, start autosave."""
        self.show_welcome()
        self.apply_theme(self.mode_name)
        self.set_interval(AUTOSAVE_SECONDS, self.autosave)

    def show_welcome(self) -> None:
        """Render a short orientation screen pointing at the current folder."""
        notes = sorted(p.stem for p in NOTES_DIR.glob("*.md"))
        listing = "\n".join(f"- `{name}`" for name in notes) if notes else "_(no notes yet)_"
        welcome = (
            f"# notes-tui\n\n"
            f"**Current folder:** `{NOTES_DIR}`\n\n"
            f"## Get started\n\n"
            f"1. `folder <path>` — pick a different notes folder (optional)\n"
            f"2. `new <name>` — create a fresh note\n"
            f"3. `open <name>` — load an existing note\n\n"
            f"## Notes in this folder\n\n{listing}\n\n"
            f"_Press **F1** or type `help` for the full command list._\n"
        )
        self.query_one(Markdown).update(welcome)

    def apply_theme(self, name: str) -> None:
        """Recolor every panel using the named palette."""
        theme = THEMES[name]
        self.mode_name = name
        self.screen.styles.background = theme["bg"]
        for widget in self.query("TextArea, Markdown, Input"):
            widget.styles.background = theme["panel"]
            widget.styles.color = theme["text"]
            widget.styles.border = ("solid", theme["border"])
        self.query_one(TextArea).theme = theme["editor"]

    def autosave(self) -> None:
        """Quietly persist the current buffer if a file is selected."""
        if self.current_file:
            save_file(self.current_file, self.query_one(TextArea).text)

    def action_show_help(self) -> None:
        """F1 binding — render the help screen in the preview."""
        self.cmd_help()

    def action_toggle_focus(self) -> None:
        """Bounce focus between the CMD bar and the notes editor."""
        command_bar = self.query_one(Input)
        editor = self.query_one(TextArea)
        if self.focused is command_bar:
            editor.focus()
        else:
            command_bar.focus()

    def on_key(self, event: events.Key) -> None:
        """Shift+Tab from anywhere toggles NOTES ↔ CMD."""
        if event.key == "shift+tab":
            event.stop()
            event.prevent_default()
            self.action_toggle_focus()

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Refresh the preview on every keystroke."""
        self.query_one(Markdown).update(event.text_area.text)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Run the submitted command and clear the input."""
        raw = event.value
        event.input.value = ""
        if raw.strip():
            self.handle_command(raw)

    def handle_command(self, raw: str) -> None:
        """Dispatch a command line to the matching handler."""
        parts = raw.strip().split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""
        actions = {
            "folder": self.cmd_folder,
            "open": self.cmd_open,
            "save": self.cmd_save,
            "new": self.cmd_new,
            "list": lambda _: self.cmd_list(),
            "copy": self.cmd_copy,
            "preview": lambda _: self.cmd_preview(),
            "clear": lambda _: self.cmd_clear(),
            "mode": self.cmd_mode,
            "help": lambda _: self.cmd_help(),
        }
        action = actions.get(cmd)
        if action is None:
            self.notify(f"Unknown command: {cmd}", severity="error")
            return
        action(arg)

    def cmd_folder(self, path: str) -> None:
        """Switch the active notes folder, creating it if needed."""
        global NOTES_DIR
        if not path:
            self.notify(f"Folder is {NOTES_DIR}", severity="information")
            return
        target = Path(path).expanduser().resolve()
        target.mkdir(parents=True, exist_ok=True)
        NOTES_DIR = target
        self.current_file = None
        self.query_one(TextArea).text = ""
        self.show_welcome()
        self.notify(f"Folder: {NOTES_DIR}")

    def cmd_open(self, name: str) -> None:
        """Load a note into the editor."""
        if not name:
            self.notify("open needs a filename", severity="error")
            return
        try:
            content = load_file(name)
        except FileNotFoundError:
            self.notify(f"No such note: {name}", severity="error")
            return
        self.query_one(TextArea).text = content
        self.current_file = name
        self.notify(f"Opened {name}")

    def cmd_save(self, name: str) -> None:
        """Save the current buffer, optionally under a new name."""
        target = name or self.current_file
        if not target:
            self.notify("save needs a filename the first time", severity="error")
            return
        content = self.query_one(TextArea).text
        path = save_file(target, content)
        self.current_file = target
        self.notify(f"Saved {path.name}")

    def cmd_new(self, name: str) -> None:
        """Create a blank note and load it."""
        if not name:
            self.notify("new needs a filename", severity="error")
            return
        save_file(name, "")
        self.query_one(TextArea).text = ""
        self.current_file = name
        self.notify(f"Created {name}")

    def cmd_list(self) -> None:
        """Show every note in the preview panel."""
        self.query_one(Markdown).update(list_notes())

    def cmd_copy(self, section: str) -> None:
        """Copy the buffer (or one section of it) to the clipboard."""
        content = self.query_one(TextArea).text
        payload = extract_section(content, section) if section else content
        copy_to_clipboard(payload)
        self.notify("Copied to clipboard" if not section else f"Copied section: {section}")

    def cmd_preview(self) -> None:
        """Force the preview to re-render the current buffer."""
        self.query_one(Markdown).update(self.query_one(TextArea).text)

    def cmd_clear(self) -> None:
        """Empty the editor buffer."""
        self.query_one(TextArea).text = ""

    def cmd_mode(self, name: str) -> None:
        """Switch theme. No arg cycles light → grey → dark."""
        name = name.strip().lower()
        if not name:
            name = MODE_ORDER[(MODE_ORDER.index(self.mode_name) + 1) % len(MODE_ORDER)]
        if name not in THEMES:
            self.notify(f"Unknown mode: {name} (try light, grey, dark)", severity="error")
            return
        self.apply_theme(name)
        self.notify(f"Mode: {name}")

    def cmd_help(self) -> None:
        """Render the command reference in the preview."""
        self.query_one(Markdown).update(HELP_TEXT)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        NOTES_DIR = Path(sys.argv[1]).expanduser().resolve()
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    NotesApp().run()
