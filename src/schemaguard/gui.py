"""Optional Tkinter desktop interface for SchemaGuard."""

from __future__ import annotations

import json
import tkinter as tk
from dataclasses import asdict
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .inspector import DatabaseInspector, InspectionError


class SchemaGuardApp(ttk.Frame):
    """Read-only desktop presentation of SchemaGuard inspection results."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, padding=12)
        self.master = master
        self.master.title("SchemaGuard - SQLite Inspector")
        self.master.minsize(900, 600)
        self._result = None
        self._build_widgets()

    def _build_widgets(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        path_frame = ttk.Frame(self)
        path_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        path_frame.columnconfigure(0, weight=1)
        self.path_var = tk.StringVar()
        ttk.Entry(path_frame, textvariable=self.path_var).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(path_frame, text="Choose SQLite file...", command=self._choose_file).grid(
            row=0, column=1, padx=(0, 6)
        )
        ttk.Button(path_frame, text="Inspect", command=self._inspect).grid(row=0, column=2)

        action_frame = ttk.Frame(self)
        action_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.status_var = tk.StringVar(value="Choose a SQLite database to begin.")
        ttk.Label(action_frame, textvariable=self.status_var).pack(side="left")
        self.export_button = ttk.Button(
            action_frame, text="Export JSON", command=self._export_json, state="disabled"
        )
        self.export_button.pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=2, column=0, sticky="nsew")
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

    def _make_tree_tab(self, title: str, columns: tuple[str, ...]) -> ttk.Treeview:
        frame = ttk.Frame(self.notebook, padding=8)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for column in columns:
            tree.heading(column, text=column.replace("_", " ").title())
            tree.column(column, width=180, anchor="w")
        tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)
        self.notebook.add(frame, text=title)
        return tree

    def _make_details_tab(self) -> tk.Text:
        frame = ttk.Frame(self.notebook, padding=8)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        details = tk.Text(frame, wrap="word", state="disabled", height=12)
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
            self.status_var.set("Inspection failed")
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
        if self._result.integrity.passed and not self._result.findings:
            self.status_var.set("Inspection complete - no findings")
        elif self._result.integrity.passed:
            self.status_var.set(f"Inspection complete - {len(self._result.findings)} finding(s)")
        else:
            self.status_var.set("Inspection complete - integrity issues found")
        self.export_button.configure(state="normal")

    @staticmethod
    def _refresh_tree(tree: ttk.Treeview, rows: list[tuple[object, ...]]) -> None:
        tree.delete(*tree.get_children())
        for row in rows:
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

