import json
import os
import random
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

ROLES = ("Prosecutor", "Attorney", "Juror")
NON_JUROR_ROLES = ("Prosecutor", "Attorney")


def get_state_file() -> Path:
    if getattr(sys, "frozen", False):
        base_dir = Path(sys.executable).resolve().parent
    else:
        base_dir = Path(__file__).resolve().parent
    return base_dir / "roles_state.json"


STATE_FILE = get_state_file()

DEFAULT_PLAYERS = [
    "Kraken",
    "Crayscent",
    "Derppudding",
    "Zoruichi",
    "Scizorian",
    "Mewvally",
    "Saber",
    "Darkside",
    "Bobross",
    "Sourlich",
    "Goobah",
    "Yaoigrave",
]

ROLE_COLORS = {
    "Prosecutor": ("#FEE2E2", "#991B1B"),
    "Attorney": ("#DBEAFE", "#1E40AF"),
    "Juror": ("#FEF3C7", "#92400E"),
}


class RoleRandomizerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("EiLL Role Randomizer")
        self.root.geometry("500x480")
        self.root.resizable(False, False)

        self.turn = 0
        self.players: list[str] = list(DEFAULT_PLAYERS)
        self.roles: dict[str, str] = {}

        self._load_state()
        self._build_ui()

        if self.turn == 0 or not self.roles:
            self.randomize_roles()
        else:
            self._refresh_view()

    def _load_state(self) -> None:
        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.turn = int(data.get("turn", 0))
                loaded_players = data.get("players")
                if isinstance(loaded_players, list) and loaded_players:
                    self.players = [str(p) for p in loaded_players]
                loaded_roles = data.get("roles")
                if isinstance(loaded_roles, dict):
                    self.roles = {str(k): str(v) for k, v in loaded_roles.items()}
                return
            except (OSError, ValueError, TypeError) as exc:
                messagebox.showwarning(
                    "Save File Warning",
                    f"Could not read {STATE_FILE.name} ({exc}). Starting fresh.",
                )

        self._save_state()

    def _save_state(self) -> None:
        payload = json.dumps(
            {
                "turn": self.turn,
                "players": self.players,
                "roles": self.roles,
            },
            indent=2,
        )
        tmp_path = STATE_FILE.with_suffix(".json.tmp")
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, STATE_FILE)
        except OSError as exc:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
            messagebox.showerror(
                "Save Failed",
                f"Could not save {STATE_FILE.name}:\n{exc}",
            )

    def _build_ui(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 8))

        self.turn_label = ttk.Label(
            header, text="Turn 0", font=("Segoe UI", 14, "bold")
        )
        self.turn_label.pack(side=tk.LEFT)

        btn_frame = ttk.Frame(header)
        btn_frame.pack(side=tk.RIGHT)

        ttk.Button(
            btn_frame, text="Next Turn", command=self.randomize_roles
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            btn_frame, text="Eliminate", command=self.eliminate_selected
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            btn_frame, text="Reset", command=self.reset_game
        ).pack(side=tk.LEFT)

        self.counts_var = tk.StringVar()
        ttk.Label(
            outer, textvariable=self.counts_var, font=("Segoe UI", 9, "bold")
        ).pack(anchor=tk.W, pady=(0, 8))

        self.tree = ttk.Treeview(
            outer, columns=("player", "role"), show="headings", height=12
        )
        self.tree.heading("player", text="Player")
        self.tree.heading("role", text="Role")
        self.tree.column("player", width=210, anchor=tk.W)
        self.tree.column("role", width=170, anchor=tk.CENTER)

        for role, (bg, fg) in ROLE_COLORS.items():
            self.tree.tag_configure(role, background=bg, foreground=fg)

        self.tree.pack(fill=tk.BOTH, expand=True)

    def randomize_roles(self) -> None:
        new_roles: dict[str, str] = {}
        for player in self.players:
            if self.turn > 0 and self.roles.get(player) == "Juror":
                new_roles[player] = random.choice(NON_JUROR_ROLES)
            else:
                new_roles[player] = random.choice(ROLES)

        self.roles = new_roles
        self.turn += 1
        self._save_state()
        self._refresh_view()

    def eliminate_selected(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Eliminate Player", "Select a player row first.")
            return

        to_remove = [self.tree.item(item, "values")[0] for item in selected]
        if len(self.players) - len(to_remove) < 1:
            messagebox.showwarning("Eliminate Player", "At least one player must remain.")
            return

        confirm = messagebox.askyesno(
            "Eliminate Player",
            f"Eliminate {', '.join(to_remove)}?",
        )
        if not confirm:
            return

        remove_set = set(to_remove)
        self.players = [p for p in self.players if p not in remove_set]
        for player in remove_set:
            self.roles.pop(player, None)

        self._save_state()
        self._refresh_view()

    def reset_game(self) -> None:
        self.turn = 0
        self.players = list(DEFAULT_PLAYERS)
        self.roles = {}
        self.randomize_roles()

    def _refresh_view(self) -> None:
        self.turn_label.config(text=f"Turn {self.turn}")

        counts = {role: 0 for role in ROLES}
        for player in self.players:
            role = self.roles.get(player, "")
            if role in counts:
                counts[role] += 1

        self.counts_var.set(
            f"Players: {len(self.players)}  |  "
            f"Prosecutor: {counts['Prosecutor']}  |  "
            f"Attorney: {counts['Attorney']}  |  "
            f"Juror: {counts['Juror']}"
        )

        for row in self.tree.get_children():
            self.tree.delete(row)

        for player in self.players:
            role = self.roles.get(player, "")
            self.tree.insert("", tk.END, values=(player, role), tags=(role,))


def main() -> None:
    root = tk.Tk()
    RoleRandomizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()