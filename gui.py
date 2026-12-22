"""Desktop version of TriageFlow (Tkinter).

Left side: work with patients and the waiting queue.
Right side: the data structures, redrawn after every operation.
"""

import tkinter as tk
from tkinter import messagebox, ttk

import storage
from hospital import Hospital, HospitalError
from models import BLOOD_GROUPS, GENDERS, LEVELS
from sample_data import build_sample_hospital
from structure_view import INK, LEVEL_COLOURS, LINE, MUTED, StructureView

BACKGROUND = "#F3F6F8"
LEVEL_CHOICES = tuple(f"{level} - {name}" for level, name in LEVELS.items())


class FormDialog(tk.Toplevel):
    """A small form. It stays open and shows the message if the input is wrong.

    fields: list of (label, starting value, choices or None)
    on_submit: function that receives the list of values typed by the user
    """

    def __init__(self, parent, title, fields, on_submit, note=""):
        super().__init__(parent, bg=BACKGROUND, padx=18, pady=14)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.on_submit = on_submit
        self.inputs = []

        if note:
            ttk.Label(self, text=note, wraplength=340).grid(
                row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        for row, (label, value, choices) in enumerate(fields, start=1):
            ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
            if choices:
                widget = ttk.Combobox(self, values=choices, state="readonly", width=30)
                widget.set(value)
            else:
                widget = ttk.Entry(self, width=32)
                widget.insert(0, value)
            widget.grid(row=row, column=1, sticky="ew", pady=4)
            self.inputs.append(widget)

        self.error = ttk.Label(self, foreground=LEVEL_COLOURS[1], wraplength=340)
        self.error.grid(row=98, column=0, columnspan=2, sticky="w", pady=(6, 0))
        buttons = ttk.Frame(self)
        buttons.grid(row=99, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=6)
        ttk.Button(buttons, text="Save", style="Main.TButton",
                   command=self.submit).pack(side="left")

        self.bind("<Return>", lambda event: self.submit())
        self.bind("<Escape>", lambda event: self.destroy())
        self.geometry(f"+{parent.winfo_rootx() + 120}+{parent.winfo_rooty() + 90}")
        self.inputs[0].focus_set()
        self.wait_visibility()
        self.grab_set()

    def submit(self):
        try:
            self.on_submit([widget.get() for widget in self.inputs])
        except HospitalError as error:
            self.error.configure(text=str(error))
        else:
            self.destroy()


class App(tk.Tk):
    def __init__(self, hospital):
        super().__init__()
        self.hospital = hospital
        self.selected_id = None
        self.title("TriageFlow - Smart Healthcare and Patient Management System")
        self.geometry("1280x660")
        self.minsize(1080, 640)
        self.configure(bg=BACKGROUND)
        self._set_styles()
        self._build_menu()
        self._build_header()

        body = ttk.Frame(self, padding=(14, 10, 14, 14))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1, uniform="half")
        body.columnconfigure(1, weight=1, uniform="half")
        body.rowconfigure(0, weight=1)
        self.tabs = ttk.Notebook(body)
        self.tabs.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self._build_patients_tab()
        self._build_queue_tab()
        self.view = StructureView(body)
        self.view.grid(row=0, column=1, sticky="nsew")

        self.refresh()
        self.view.tree_canvas.bind("<Configure>", lambda event: self.redraw_structures())

    # ----- layout -----

    def _set_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=BACKGROUND, foreground=INK)
        style.configure("Section.TLabel", font="TkHeadingFont")
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Treeview", background="white", fieldbackground="white", rowheight=25)
        style.map("Treeview", background=[("selected", INK)], foreground=[("selected", "white")])
        style.configure("Main.TButton", background=INK, foreground="white")
        style.map("Main.TButton", background=[("active", "#27506F"), ("disabled", LINE)])
        style.configure("TNotebook.Tab", padding=(14, 6), background="#D9E2E9")
        style.map("TNotebook.Tab", background=[("selected", INK)],
                  foreground=[("selected", "white")], padding=[("selected", (14, 6))])

    def _build_menu(self):
        menu = tk.Menu(self)
        data = tk.Menu(menu, tearoff=False)
        data.add_command(label="Load sample data...", command=self.load_sample)
        data.add_command(label="Clear all data...", command=self.clear_all)
        data.add_separator()
        data.add_command(label="Exit", command=self.destroy)
        menu.add_cascade(label="Data", menu=data)
        self.configure(menu=menu)

    def _build_header(self):
        header = tk.Frame(self, bg=INK, padx=16, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="TriageFlow", bg=INK, fg="white",
                 font=("TkDefaultFont", 16, "bold")).pack(side="left")
        self.summary = tk.Label(header, bg=INK, fg="#D5E3EC")
        self.summary.pack(side="right")

    def _build_patients_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Patients")

        search = ttk.Frame(tab)
        search.pack(fill="x", pady=(0, 8))
        ttk.Label(search, text="ID or name").pack(side="left")
        self.search_box = ttk.Entry(search)
        self.search_box.pack(side="left", fill="x", expand=True, padx=8)
        self.search_box.bind("<Return>", lambda event: self.search())
        ttk.Button(search, text="Search", command=self.search).pack(side="left")
        ttk.Button(search, text="Show all", command=self.show_all).pack(side="left", padx=(6, 0))

        self.patient_table = self._table(tab, 7, (
            ("ID", 50), ("Name", 150), ("Age", 40), ("Gender", 65),
            ("Phone", 110), ("Blood", 70)))
        self.patient_table.bind("<<TreeviewSelect>>", self.on_patient_selected)
        self._buttons(tab, (("Register patient", self.register_patient, "Main.TButton"),
                            ("Edit", self.edit_patient, "TButton"),
                            ("Delete", self.delete_patient, "TButton"),
                            ("Add to waiting queue", self.add_to_queue, "TButton")))

        self.history_title = ttk.Label(tab, style="Section.TLabel")
        self.history_title.pack(anchor="w", pady=(14, 4))
        self.history_table = self._table(tab, 4, (
            ("Visit", 45), ("Date", 85), ("Doctor", 95), ("Diagnosis", 135), ("Treatment", 135)))
        self._buttons(tab, (("Add visit", self.add_visit, "TButton"),
                            ("Edit visit", self.edit_visit, "TButton"),
                            ("Delete visit", self.delete_visit, "TButton")))

    def _build_queue_tab(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Waiting queue")
        self.next_label = ttk.Label(tab, style="Section.TLabel")
        self.next_label.pack(anchor="w")
        ttk.Label(tab, style="Muted.TLabel", wraplength=520,
                  text="Most urgent first. Patients with the same level are served "
                       "in order of arrival.").pack(anchor="w", pady=(2, 8))
        self.queue_table = self._table(tab, 14, (
            ("No.", 40), ("ID", 50), ("Name", 140), ("Level", 120), ("Reason", 180)))
        for level, colour in LEVEL_COLOURS.items():
            self.queue_table.tag_configure(f"level{level}", foreground=colour)
        self.queue_table.bind("<<TreeviewSelect>>", self.on_queue_selected)
        self._buttons(tab, (("Treat next patient", self.treat_next, "Main.TButton"),
                            ("Change level", self.change_level, "TButton"),
                            ("Remove from queue", self.leave_queue, "TButton")))

    def _table(self, parent, height, columns):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        names = [name for name, _ in columns]
        table = ttk.Treeview(frame, columns=names, show="headings",
                             height=height, selectmode="browse")
        for name, width in columns:
            table.heading(name, text=name, anchor="w")
            table.column(name, width=width, minwidth=width)
        bar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True)
        return table

    def _buttons(self, parent, buttons):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(8, 0))
        for text, command, style in buttons:
            ttk.Button(row, text=text, command=command, style=style).pack(
                side="left", padx=(0, 6))

    # ----- keep the screen equal to the data -----

    def refresh(self, patients=None, path=()):
        """Fill the tables again from the data structures and redraw them."""
        if patients is None:
            patients = self.hospital.patients   # iterating the tree sorts by ID
        self._fill(self.patient_table, (
            (p.patient_id, (p.patient_id, p.name, p.age, p.gender, p.phone, p.blood_group), "")
            for p in patients))
        if self.selected_id and self.patient_table.exists(str(self.selected_id)):
            self.patient_table.selection_set(str(self.selected_id))
            self.patient_table.see(str(self.selected_id))
        else:
            self.selected_id = None

        rows = []
        for number, entry in enumerate(self.hospital.waiting.in_order(), start=1):
            patient = self.hospital.get_patient(entry.patient_id)
            rows.append((entry.patient_id,
                         (number, entry.patient_id, patient.name,
                          f"{entry.level} - {LEVELS[entry.level]}", entry.reason),
                         f"level{entry.level}"))
        self._fill(self.queue_table, rows)

        next_patient = self.hospital.next_in_queue()
        self.next_label.configure(text=f"Next: {next_patient.name} ({next_patient.patient_id})"
                                  if next_patient else "Nobody is waiting")
        self.summary.configure(text=f"{len(self.hospital.patients)} patients registered     "
                                    f"{len(self.hospital.waiting)} waiting")
        self.show_history()
        self.redraw_structures(path)

    def show_history(self):
        if self.selected_id is None:
            self.history_title.configure(text="Medical history (select a patient)")
            self._fill(self.history_table, ())
            return
        patient = self.hospital.get_patient(self.selected_id)
        self.history_title.configure(text=f"Medical history of {patient.name}")
        self._fill(self.history_table, (
            (v.number, (v.number, v.date, v.doctor, v.diagnosis, v.treatment), "")
            for v in patient.history))

    def redraw_structures(self, path=()):
        self.view.draw(self.hospital, self.selected_id, path)

    def _fill(self, table, rows):
        table.delete(*table.get_children())
        for row_id, values, tag in rows:
            table.insert("", "end", iid=str(row_id), values=values, tags=(tag,))

    def changed(self):
        """Call after every change: refresh the screen and save to disk."""
        self.search_box.delete(0, "end")   # the table shows all patients again
        self.refresh()
        try:
            storage.save(self.hospital)
        except OSError as error:
            messagebox.showerror("Not saved", f"The change could not be saved to disk.\n{error}")

    # ----- selection -----

    def on_patient_selected(self, event):
        selection = self.patient_table.selection()
        if selection and int(selection[0]) != self.selected_id:
            self.selected_id = int(selection[0])
            self.show_history()
            self.redraw_structures()

    def on_queue_selected(self, event):
        selection = self.queue_table.selection()
        if selection:
            self.selected_id = int(selection[0])
            if self.patient_table.exists(selection[0]):
                self.patient_table.selection_set(selection[0])
            self.show_history()
            self.redraw_structures()

    def require(self, table, message):
        """Return the ID of the selected row, or show a message and return None."""
        selection = table.selection()
        if selection:
            return int(selection[0])
        messagebox.showinfo("Nothing selected", message)
        return None

    # ----- patient actions -----

    def search(self):
        text = self.search_box.get().strip()
        if not text:
            self.show_all()
            return
        if text.isdecimal():
            patient_id = int(text)
            path = self.hospital.patients.search_path(patient_id)
            try:
                results = [self.hospital.find_by_id(patient_id)]
                self.selected_id = patient_id
            except HospitalError:
                results = []
        else:
            path = ()
            results = self.hospital.find_by_name(text)
        self.refresh(results, path)

    def show_all(self):
        self.search_box.delete(0, "end")
        self.hospital.trace = ["TREE  in-order traversal gives the patients sorted by ID"]
        self.refresh()

    def register_patient(self):
        def submit(values):
            self.selected_id = self.hospital.register_patient(*values).patient_id
            self.changed()
        self._patient_form("Register patient", ("", "", GENDERS[0], "", BLOOD_GROUPS[0]), submit)

    def edit_patient(self):
        patient_id = self.require(self.patient_table, "Select a patient first.")
        if patient_id is None:
            return
        p = self.hospital.get_patient(patient_id)

        def submit(values):
            self.hospital.update_patient(patient_id, *values)
            self.changed()
        self._patient_form(f"Edit patient {patient_id}",
                           (p.name, p.age, p.gender, p.phone, p.blood_group), submit)

    def _patient_form(self, title, values, submit):
        labels = ("Name", "Age", "Gender", "Phone", "Blood group")
        choices = (None, None, GENDERS, None, BLOOD_GROUPS)
        FormDialog(self, title, list(zip(labels, values, choices)), submit)

    def delete_patient(self):
        patient_id = self.require(self.patient_table, "Select a patient first.")
        if patient_id is None:
            return
        name = self.hospital.get_patient(patient_id).name
        if messagebox.askyesno("Delete patient",
                               f"Delete {name} and their medical history?\n"
                               "This cannot be undone."):
            self.hospital.delete_patient(patient_id)
            self.changed()

    # ----- history actions -----

    def add_visit(self):
        patient_id = self.require(self.patient_table, "Select a patient first.")
        if patient_id is None:
            return

        def submit(values):
            self.hospital.add_visit(patient_id, *values)
            self.changed()
        self._visit_form("Add visit", ("", "", ""), submit)

    def edit_visit(self):
        number = self.require(self.history_table, "Select a visit first.")
        if number is None:
            return
        patient_id = self.selected_id
        visit = self.hospital.get_visit(patient_id, number)

        def submit(values):
            self.hospital.update_visit(patient_id, number, *values)
            self.changed()
        self._visit_form(f"Edit visit {number}",
                         (visit.doctor, visit.diagnosis, visit.treatment), submit)

    def delete_visit(self):
        number = self.require(self.history_table, "Select a visit first.")
        if number is not None and messagebox.askyesno(
                "Delete visit", f"Delete visit {number}? This cannot be undone."):
            self.hospital.delete_visit(self.selected_id, number)
            self.changed()

    def _visit_form(self, title, values, submit, note=""):
        labels = ("Doctor", "Diagnosis", "Treatment")
        FormDialog(self, title, [(label, value, None) for label, value in zip(labels, values)],
                   submit, note)

    # ----- queue actions -----

    def add_to_queue(self):
        patient_id = self.require(self.patient_table, "Select a patient first.")
        if patient_id is None:
            return

        def submit(values):
            self.hospital.add_to_queue(patient_id, int(values[0][0]), values[1])
            self.changed()
        FormDialog(self, "Add to waiting queue",
                   [("Level", LEVEL_CHOICES[2], LEVEL_CHOICES), ("Reason", "", None)],
                   submit, note=self.hospital.get_patient(patient_id).name)

    def treat_next(self):
        patient = self.hospital.next_in_queue()
        if patient is None:
            messagebox.showinfo("Waiting queue", "Nobody is waiting.")
            return

        def submit(values):
            treated, _ = self.hospital.treat_next(*values)
            self.selected_id = treated.patient_id
            self.changed()
        self._visit_form("Treat next patient", ("", "", ""), submit,
                         note=f"{patient.name} ({patient.patient_id}), "
                              f"{self.hospital.queue_entry(patient.patient_id).reason}")

    def change_level(self):
        patient_id = self.require(self.queue_table, "Select a waiting patient first.")
        if patient_id is None:
            return
        entry = self.hospital.queue_entry(patient_id)

        def submit(values):
            self.hospital.change_level(patient_id, int(values[0][0]))
            self.changed()
        FormDialog(self, "Change level",
                   [("New level", LEVEL_CHOICES[entry.level - 1], LEVEL_CHOICES)],
                   submit, note=self.hospital.get_patient(patient_id).name)

    def leave_queue(self):
        patient_id = self.require(self.queue_table, "Select a waiting patient first.")
        if patient_id is not None:
            self.hospital.leave_queue(patient_id)
            self.changed()

    # ----- data menu -----

    def load_sample(self):
        if messagebox.askyesno("Load sample data", "Replace all current data with sample data?"):
            self._replace(build_sample_hospital())

    def clear_all(self):
        if messagebox.askyesno("Clear all data", "Delete every patient, visit and queue entry?\n"
                                                 "This cannot be undone."):
            self._replace(Hospital())

    def _replace(self, hospital):
        self.hospital = hospital
        self.selected_id = None
        self.changed()


def run(hospital):
    App(hospital).mainloop()
