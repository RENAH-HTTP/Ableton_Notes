# Notes-tui

A 3-panel terminal markdown notepad written for demostration purposes. It has an Editor (Editor), noted  on the left a Live preview (Preview) on the right, and Command bar (CMD) at the bottom.

## Run

You can run this app by double-clicking this file on your Windows machine

```
notes-tui\run.bat [folder]
```

If no argument is present, the notes will default to this directory: `~/notes`. You have the option to select your own directory by executing the "folder" comand in the CMD, followed by the path.

## Commands

| Command | What it does |
| --- | --- |
| `folder <path>` | Switch the active notes folder |
| `open <name>` | Load a note |
| `new <name>` | Create a blank note and open it |
| `save` / `save <name>` | Save the buffer |
| `list` | Show every note in the current folder |
| `copy` / `copy <section>` | Copy buffer (or one heading section) to clipboard |
| `preview` | Force-refresh the preview pane |
| `clear` | Empty the editor |
| `mode` / `mode <name>` | Cycle or set theme (`light` / `grey` / `dark`) |
| `help` | Show the help screen |

## Shortcuts

| Key | What it does |
| --- | --- |
| **F1** | Show help |
| **Shift+Tab** | Toggle focus between NOTES and CMD |

## Autosave

Once you've opened or created a file, the buffer is silently saved every 30 seconds.
