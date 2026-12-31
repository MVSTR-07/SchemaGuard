"""Optional Tkinter desktop interface for SchemaGuard."""

from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .inspector import DatabaseInspector, InspectionError


class SchemaGuardApp(ttk.Frame):
    """Read-only desktop presentation of SchemaGuard inspection results."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, padding=12)
        self.master = master
        self.master.title("SchemaGuard - SQLite Inspector")
        self.master.geometry("980x680")
        self.master.minsize(640, 460)
        self.master.resizable(True, True)
        self.master.configure(background="#d9dde2")
        self._result = None
        self._configure_style()
        self._build_widgets()

    def _configure_style(self) -> None:
        style = ttk.Style(self.master)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "clam" in style.theme_names():
            style.theme_use("clam")
        background = "#d9dde2"
        surface = "#f5f6f7"
        header = "#3f4b56"
        text = "#1f2937"
        muted = "#5f6368"
        style.configure("App.TFrame", background=background)
        style.configure("Header.TFrame", background=header)
        style.configure("Header.TLabel", background=header, foreground="#ffffff", font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", background=header, foreground="#dbe3ea")
        style.configure("Surface.TFrame", background=surface)
        style.configure("Status.TLabel", background=background, foreground=text, padding=(8, 5))
        style.configure("Success.Status.TLabel", background=background, foreground="#137333", padding=(8, 5))
        style.configure("Warning.Status.TLabel", background=background, foreground="#9a6700", padding=(8, 5))
        style.configure("Error.Status.TLabel", background=background, foreground="#b3261e", padding=(8, 5))
        style.configure("TButton", padding=(10, 5))
        style.configure("TNotebook", background=surface, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 7))
        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff", foreground=text, rowheight=28)
        style.map("Treeview", background=[("selected", "#c7d2fe")], foreground=[("selected", text)])
        style.configure("Treeview.Heading", background="#e2e6ea", foreground=text, font=("Segoe UI", 10, "bold"))
        style.configure("TLabelframe", background=background)
        style.configure("TLabelframe.Label", background=background, foreground=text, font=("Segoe UI", 9, "bold"))

    def _build_widgets(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        self.configure(style="App.TFrame")
        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 12))
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="SchemaGuard", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Read-only SQLite schema inspection and diagnostics",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        path_frame = ttk.LabelFrame(self, text="Database", padding=(10, 8))
        path_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        path_frame.columnconfigure(0, weight=1, minsize=120)
        self.path_var = tk.StringVar()
        ttk.Entry(path_frame, textvariable=self.path_var).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(path_frame, text="Choose SQLite file...", command=self._choose_file).grid(
            row=0, column=1, padx=(0, 6)
        )
        ttk.Button(path_frame, text="Inspect", command=self._inspect).grid(row=0, column=2)

        action_frame = ttk.Frame(self, style="App.TFrame")
        action_frame.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        action_frame.columnconfigure(0, weight=1)
        self.status_var = tk.StringVar(value="Choose a SQLite database to begin.")
        self.status_label = ttk.Label(
            action_frame, textvariable=self.status_var, style="Status.TLabel"
        )
        self.status_label.grid(row=0, column=0, sticky="ew")
        self.export_button = ttk.Button(
            action_frame, text="Export JSON", command=self._export_json, state="disabled"
        )
        self.export_button.grid(row=0, column=1, sticky="e", padx=(8, 0))

        results_frame = ttk.LabelFrame(self, text="Inspection results", padding=(6, 6))
        results_frame.grid(row=3, column=0, sticky="nsew")
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        self.notebook = ttk.Notebook(results_frame)
        self.notebook.grid(row=0, column=0, sticky="nsew")
        self.tables_tree = self._make_tree_tab("Tables", ("name", "columns", "indexes"))
        self.views_tree = self._make_tree_tab("Views", ("name",))
        self.findings_tree = self._make_tree_tab(
            "Findings", ("severity", "code", "table", "message")
        )
        self.integrity_tree = self._make_tree_tab(
            "Integrity", ("category", "table", "details")
        )
        self.details_text = self._make_details_tab()
        self.tables_tree.bind("<<TreeviewSelect>>", self._show_table_details)
        self._refresh_tree(self.tables_tree, [], "Choose a database and click Inspect.")
        self._refresh_tree(self.views_tree, [], "No views to display yet.")
        self._refresh_tree(self.findings_tree, [], "No findings to display yet.")
        self._refresh_tree(self.integrity_tree, [], "Run an inspection to check integrity.")

    def _make_tree_tab(self, title: str, columns: tuple[str, ...]) -> ttk.Treeview:
        frame = ttk.Frame(self.notebook, padding=8, style="Surface.TFrame")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        frame.rowconfigure(1, weight=0)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for column in columns:
            tree.heading(column, text=column.replace("_", " ").title())
            tree.column(column, width=150, minwidth=70, anchor="w", stretch=True)
        tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)
        self.notebook.add(frame, text=title)
        return tree

    def _make_details_tab(self) -> tk.Text:
        frame = ttk.Frame(self.notebook, padding=8, style="Surface.TFrame")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        details = tk.Text(
            frame,
            wrap="word",
            state="disabled",
            height=12,
            padx=10,
            pady=10,
            font=("Segoe UI", 10),
            background="#f9fafb",
            foreground="#1f2937",
            insertbackground="#1f2937",
        )
        details.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=details.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        details.configure(yscrollcommand=scrollbar.set)
        self.notebook.add(frame, text="Details")
        return details

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose SQLite database",
            filetypes=[("SQLite databases", "*.sqlite *.sqlite3 *.db"), ("All files", "*.*")],
        )
        if path:
            self.path_var.set(path)

    def _inspect(self) -> None:
        if not self.path_var.get().strip():
            messagebox.showwarning("No database selected", "Choose a SQLite database first.")
            return
        try:
            self._result = DatabaseInspector(self.path_var.get()).inspect()
        except InspectionError as exc:
            self._set_status("Inspection failed", "error")
            messagebox.showerror("SchemaGuard inspection failed", str(exc))
            return

        self._refresh_tree(self.tables_tree, [
            (table.name, len(table.columns), len(table.indexes))
            for table in self._result.tables
        ])
        self._refresh_tree(self.views_tree, [(view.name,) for view in self._result.views])
        self._refresh_tree(self.findings_tree, [
            (finding.severity, finding.code, finding.table, finding.message)
            for finding in self._result.findings
        ])
        integrity_rows = [
            ("Integrity check", "", message)
            for message in self._result.integrity.integrity_check
        ]
        integrity_rows.extend(
            (
                "Foreign key violation",
                violation.table,
                f"references {violation.referenced_table} (rowid {violation.rowid})",
            )
            for violation in self._result.integrity.foreign_key_violations
        )
        self._refresh_tree(self.integrity_tree, integrity_rows)
        table_rows = self.tables_tree.get_children()
        if table_rows:
            self.tables_tree.selection_set(table_rows[0])
            self.tables_tree.focus(table_rows[0])
            self._show_table_details(None)
        if self._result.integrity.passed and not self._result.findings:
            self._set_status("Inspection complete - no findings", "success")
        elif self._result.integrity.passed:
            self._set_status(
                f"Inspection complete - {len(self._result.findings)} finding(s)", "warning"
            )
        else:
            self._set_status("Inspection complete - integrity issues found", "error")
        self.export_button.configure(state="normal")

    def _set_status(self, message: str, tone: str = "default") -> None:
        self.status_var.set(message)
        style = {
            "success": "Success.Status.TLabel",
            "warning": "Warning.Status.TLabel",
            "error": "Error.Status.TLabel",
        }.get(tone, "Status.TLabel")
        self.status_label.configure(style=style)

    @staticmethod
    def _refresh_tree(
        tree: ttk.Treeview,
        rows: list[tuple[object, ...]],
        empty_message: str = "No results.",
    ) -> None:
        tree.delete(*tree.get_children())
        display_rows = rows or [(empty_message, *([""] * (len(tree["columns"]) - 1)))]
        for row in display_rows:
            tree.insert("", "end", values=row)

    def _show_table_details(self, _event: tk.Event) -> None:
        if self._result is None:
            return
        selected = self.tables_tree.selection()
        if not selected:
            return
        table_name = self.tables_tree.item(selected[0], "values")[0]
        table = next((item for item in self._result.tables if item.name == table_name), None)
        if table is None:
            return

        lines = [f"Table: {table.name}", "", "Columns:"]
        for column in table.columns:
            primary_key = (
                f", primary key position {column.primary_key_position}"
                if column.primary_key_position
                else ""
            )
            nullability = "NOT NULL" if column.not_null else "nullable"
            lines.append(f"  - {column.name}: {column.data_type or 'unspecified'} ({nullability}{primary_key})")
        lines.append("")
        lines.append("Foreign keys:")
        if table.foreign_keys:
            for foreign_key in table.foreign_keys:
                lines.append(
                    f"  - {foreign_key.column} -> "
                    f"{foreign_key.referenced_table}({foreign_key.referenced_column or '*'})"
                )
        else:
            lines.append("  - None")
        lines.append("")
        lines.append("Indexes:")
        if table.indexes:
            for index in table.indexes:
                columns = ", ".join(index.columns) or "expression"
                lines.append(f"  - {index.name}: {columns}")
        else:
            lines.append("  - None")

        self.details_text.configure(state="normal")
        self.details_text.delete("1.0", "end")
        self.details_text.insert("1.0", "\n".join(lines))
        self.details_text.configure(state="disabled")

    def _export_json(self) -> None:
        if self._result is None:
            return
        path = filedialog.asksaveasfilename(
            title="Export inspection JSON",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        Path(path).write_text(json.dumps(self._result.to_dict(), indent=2), encoding="utf-8")
        messagebox.showinfo("Export complete", f"Inspection JSON saved to:\n{path}")


def main() -> int:
    root = tk.Tk()
    SchemaGuardApp(root).pack(fill="both", expand=True)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

