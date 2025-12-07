#!/usr/bin/env python3
"""
launcher.py
A small GTK3 command palette / launcher with styled UI, suggestions, and frequency ranking.

How to use:
- Run: python3 launcher.py
- Type a command, e.g. "spotify" or "connect warp"
- Use Up/Down to move through suggestions, Enter to run, Esc to close.
- Usage counts persist to ~/.local/share/mini_launcher/history.json
"""

import gi
import json
import os
import subprocess
from pathlib import Path
import webbrowser

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

# --- Customize your commands here ---
# Map user-visible keywords to shell commands.
COMMANDS = {
    "spotify": "xdg-open https://www.spotify.com/",
    "connect warp": "sudo warp-cli connect",
    "disconnect warp": "sudo warp-cli disconnect",
    "status warp": "sudo warp-cli status",
    "code": "code",
    "files": "nautilus ~",
    "terminal": "gnome-terminal",
    "reboot": "systemctl reboot",
    "youtube": "xdg-open https://www.youtube.com/",
    "leetcode": "xdg-open https://www.leetcode.com/",
    "codeforces": "xdg-open https://codeforces.com/",
    "codechef": "xdg-open https://www.codechef.com/",
    "chatgpt": "xdg-open https://www.chatgpt.com/",
    "movies": "nautilus /home/vishwa/movies",   
    # add more commands/aliases as needed
}

# Path for usage history
HISTORY_PATH = Path.home() / ".local" / "share" / "mini_launcher" / "history.json"
HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)


# --- History utilities ---
def load_history():
    if HISTORY_PATH.exists():
        try:
            with open(HISTORY_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_history(history):
    try:
        with open(HISTORY_PATH, "w") as f:
            json.dump(history, f, indent=2)
    except Exception as e:
        print("Failed to save history:", e)


def increment_usage(keyword):
    history = load_history()
    history[keyword] = history.get(keyword, 0) + 1
    save_history(history)


# --- UI classes ---
class SuggestionRow(Gtk.ListBoxRow):
    def __init__(self, label_text, color="#6C7A89"):
        super().__init__()
        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hbox.set_margin_top(6)
        hbox.set_margin_bottom(6)
        hbox.set_margin_start(6)
        hbox.set_margin_end(6)

        # colored bar
        color_box = Gtk.EventBox()
        color_box.set_size_request(8, 36)
        color_box.get_style_context().add_class("color-bar")
        color_box.override_background_color(
            Gtk.StateFlags.NORMAL, Gdk.RGBA(*hex_to_rgba(color))
        )

        lbl = Gtk.Label(label=label_text, xalign=0)
        lbl.get_style_context().add_class("suggestion-label")
        hbox.pack_start(color_box, False, False, 0)
        hbox.pack_start(lbl, True, True, 0)
        self.add(hbox)
        self.keyword = label_text


def hex_to_rgba(hex_color):
    """Return (r,g,b,a) where each is float 0..1"""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 6:
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0
        return (r, g, b, 1.0)
    return (0.4, 0.4, 0.4, 1.0)

import subprocess

def open_spotify_browser():
    # check if a window with spotify already exists
    result = subprocess.run("wmctrl -l | grep -i spotify", shell=True, stdout=subprocess.PIPE)

    if result.stdout:  # window exists
        # extract window id
        window_id = result.stdout.decode().split()[0]
        # activate that window
        subprocess.run(["xdotool", "windowactivate", window_id])
    else:  # open new tab
        subprocess.Popen(["xdg-open", "https://open.spotify.com"])


class LauncherWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Fire")
        self.set_default_size(1024, 512)  # window size
        self.set_resizable(False)
        self.set_border_width(8)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)

        # CSS styling
        self.apply_css()

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        vbox.set_homogeneous(False)
        vbox.get_style_context().add_class("main-box")
        self.add(vbox)

        # # top header with colored gradient bar
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        header.set_size_request(-1, 48)
        header.get_style_context().add_class("header")
        header.set_margin_bottom(4)
        # title = Gtk.Label(label="⎇  Mini Launcher — type to search")
        # title.set_xalign(0)
        # title.get_style_context().add_class("title-label")
        # header.pack_start(title, True, True, 12)
        # vbox.pack_start(header, False, False, 0) 

        # search entry area
        entry_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        entry_box.set_margin_top(6)
        entry_box.set_margin_bottom(4)
        entry_box.get_style_context().add_class("entry-box")

        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("Type here")
        self.entry.set_activates_default(True)
        self.entry.get_style_context().add_class("search-entry")
        self.entry.connect("changed", self.on_entry_changed)
        self.entry.connect("key-press-event", self.on_key_press)

        entry_box.pack_start(self.entry, True, True, 6)
        vbox.pack_start(entry_box, False, False, 0)

        # suggestion list
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-activated", self.on_row_activated)
        self.listbox.set_activate_on_single_click(False)
        self.listbox.set_margin_bottom(6)
        self.listbox.get_style_context().add_class("suggestion-list")

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_min_content_height(120)
        scrolled.add(self.listbox)
        vbox.pack_start(scrolled, True, True, 0)

        self.commands = COMMANDS
        self.history = load_history()

        self.populate_suggestions("")  # initial populate (all)

        self.connect("delete-event", Gtk.main_quit)
        self.show_all()
        self.entry.grab_focus()

    def apply_css(self):
        style_provider = Gtk.CssProvider()

        # Load external CSS file
        css_path = "/home/vishwa/Project/UILauncher/style.css"  # update if placed in another directory
        style_provider.load_from_path(css_path)

        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )



    def on_entry_changed(self, widget):
        text = widget.get_text().strip()
        self.populate_suggestions(text)

    def populate_suggestions(self, text):
        # Clear existing
        for child in self.listbox.get_children():
            self.listbox.remove(child)

        text_l = text.lower()
        candidates = []

        for key in self.commands.keys():
            key_l = key.lower()
            if text_l == "":
                match_score = 0
                matched = True
            else:
                if key_l.startswith(text_l):
                    match_score = 2
                    matched = True
                elif text_l in key_l:
                    match_score = 1
                    matched = True
                else:
                    matched = False
            if matched:
                freq = self.history.get(key, 0)
                candidates.append((key, freq, match_score))

        # sort: match_score desc, freq desc, key asc
        candidates.sort(key=lambda x: (-x[2], -x[1], x[0]))

        top = candidates[:8]
        color_palette = [
            "#6C5CE7",
            "#00B894",
            "#0984E3",
            "#E17055",
            "#FD79A8",
            "#00CEC9",
            "#EAB543",
            "#7678ED",
        ]

        for i, (k, freq, ms) in enumerate(top):
            row = SuggestionRow(k, color=color_palette[i % len(color_palette)])
            self.listbox.add(row)

        self.listbox.show_all()

        # auto-select first row
        children = self.listbox.get_children()
        if children:
            self.listbox.select_row(children[0])

    def get_selected_keyword(self):
        row = self.listbox.get_selected_row()
        if row:
            return getattr(row, "keyword", None)
        return None

    def on_row_activated(self, listbox, row):
        keyword = getattr(row, "keyword", None)
        if keyword:
            self.run_keyword(keyword)

    def on_key_press(self, widget, event):
        key = Gdk.keyval_name(event.keyval)

        if key == "Escape":
            Gtk.main_quit()
            return True

        elif key in ("Down", "ISO_Left_Tab", "Tab"):
            children = self.listbox.get_children()
            if not children:
                return False
            cur = self.listbox.get_selected_row()
            try:
                idx = children.index(cur) if cur else -1
            except ValueError:
                idx = -1
            idx = min(idx + 1, len(children) - 1)
            self.listbox.select_row(children[idx])
            return True

        elif key == "Up":
            children = self.listbox.get_children()
            if not children:
                return False
            cur = self.listbox.get_selected_row()
            try:
                idx = children.index(cur) if cur else 0
            except ValueError:
                idx = 0
            idx = max(idx - 1, 0)
            self.listbox.select_row(children[idx])
            return True

        elif key == "Return":
            sel = self.get_selected_keyword()
            typed = self.entry.get_text().strip()
            if sel:
                self.run_keyword(sel)
            elif typed:
                if typed in self.commands:
                    self.run_keyword(typed)
                else:
                    webbrowser.open(f"https://www.google.com/search?q={typed}")
                    Gtk.main_quit()
            return True

        return False

    def run_keyword(self, keyword):
        cmd = self.commands.get(keyword)
        if not cmd:
            return 
        increment_usage(keyword)
        self.run_shell(cmd)
        Gtk.main_quit()

    def run_shell(self, cmd):
        try:
            subprocess.Popen(
                ["bash", "-c", cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as e:
            print("Failed to run command:", e)


def main():
    win = LauncherWindow()
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()

