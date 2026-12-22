"""Draws the three data structures from their real nodes, never from copies."""

import tkinter as tk
from tkinter import ttk

INK = "#17324D"
MUTED = "#5C7080"
LINE = "#A9B8C4"
PAPER = "#FFFFFF"
NODE = "#E4EEF5"
SELECTED = "#17324D"
PATH = "#F2B134"

LEVEL_COLOURS = {1: "#C62F2F", 2: "#D9660B", 3: "#B58900", 4: "#2E8B57", 5: "#3A76B0"}


class StructureView(ttk.Frame):
    """Three canvases (tree, heap, list) and the steps of the last operation."""

    def __init__(self, parent):
        super().__init__(parent, padding=(6, 0, 0, 0))
        self.columnconfigure(0, weight=1)
        self.tree_title, self.tree_canvas = self._add_canvas(0, 210, weight=3)
        self.heap_title, self.heap_canvas = self._add_canvas(3, 160, weight=2)
        self.list_title, self.list_canvas = self._add_canvas(6, 84, weight=0)

        ttk.Label(self, text="What happened in the last operation",
                  style="Section.TLabel").grid(row=9, column=0, sticky="w", pady=(8, 2))
        self.steps = tk.Text(self, height=5, wrap="word", state="disabled", bg=INK,
                             fg="#EAF2F8", font="TkFixedFont", relief="flat", padx=10, pady=6)
        self.steps.grid(row=10, column=0, sticky="ew")

    def _add_canvas(self, row, height, weight):
        title = ttk.Label(self, style="Section.TLabel")
        title.grid(row=row, column=0, sticky="w", pady=(8 if row else 0, 2))
        canvas = tk.Canvas(self, height=height, width=560, bg=PAPER,
                           highlightthickness=1, highlightbackground=LINE)
        canvas.grid(row=row + 1, column=0, sticky="nsew")
        self.rowconfigure(row + 1, weight=weight)
        bar = ttk.Scrollbar(self, orient="horizontal", command=canvas.xview)
        bar.grid(row=row + 2, column=0, sticky="ew")

        def show_bar_only_when_needed(first, last):
            bar.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                bar.grid_remove()
            else:
                bar.grid()

        canvas.configure(xscrollcommand=show_bar_only_when_needed)
        # A very large heap is taller than its canvas; the mouse wheel moves it.
        canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(
            -1 if event.delta > 0 else 1, "units"))
        return title, canvas

    def draw(self, hospital, selected_id=None, path=()):
        self._draw_tree(hospital.patients, selected_id, path)
        self._draw_heap(hospital.waiting, selected_id)
        self._draw_list(hospital.patients.search(selected_id) if selected_id else None)
        self.steps.configure(state="normal")
        self.steps.delete("1.0", "end")
        self.steps.insert("1.0", "\n".join(hospital.trace))
        self.steps.configure(state="disabled")

    # ----- AVL tree -----

    def _draw_tree(self, tree, selected_id, path):
        canvas = self.tree_canvas
        canvas.delete("all")
        self.tree_title.configure(
            text=f"AVL tree: patient register ({len(tree)} nodes, height {tree.height()})")
        if tree.root is None:
            self._empty(canvas, "The tree is empty")
            return

        width, height = self._size(canvas)
        column = max(50, (width - 20) / len(tree))
        row = min(62, (height - 50) / max(1, tree.height() - 1))
        next_column = 0

        def place(node, depth):
            """In-order traversal, so keys appear sorted from left to right."""
            nonlocal next_column
            if node is None:
                return None
            left = place(node.left, depth + 1)
            x, y = 10 + column * (next_column + 0.5), 25 + depth * row
            next_column += 1
            right = place(node.right, depth + 1)
            for child in (left, right):
                if child is not None:
                    canvas.create_line(x, y, *child, fill=LINE, width=2, tags="edge")
            if node.key == selected_id:
                fill, text = SELECTED, "white"
            elif node.key in path:
                fill, text = PATH, INK
            else:
                fill, text = NODE, INK
            canvas.create_rectangle(x - 22, y - 12, x + 22, y + 12, fill=fill, outline=INK)
            canvas.create_text(x, y, text=node.key, fill=text)
            return x, y

        place(tree.root, 0)
        canvas.tag_lower("edge")
        self._fit_scroll(canvas)

    # ----- heap -----

    def _draw_heap(self, queue, selected_id):
        canvas = self.heap_canvas
        canvas.delete("all")
        self.heap_title.configure(
            text=f"Priority queue: min-heap of waiting patients ({len(queue)} items)   [index]  L = level")
        if len(queue) == 0:
            self._empty(canvas, "Nobody is waiting")
            return

        width, height = self._size(canvas)
        depth_count = len(queue).bit_length()
        width = max(width, 62 * 2 ** (depth_count - 1))
        row = max(40, min(56, (height - 45) / max(1, depth_count - 1)))

        def position(index):
            depth = (index + 1).bit_length() - 1
            place_in_row = index + 1 - 2 ** depth
            return width * (place_in_row + 0.5) / 2 ** depth, 22 + depth * row

        for index in range(1, len(queue)):
            canvas.create_line(*position(index), *position((index - 1) // 2),
                               fill=LINE, width=2)
        for index, entry in enumerate(queue):
            x, y = position(index)
            border = 3 if entry.patient_id == selected_id else 0
            canvas.create_rectangle(x - 28, y - 16, x + 28, y + 16, width=border,
                                    fill=LEVEL_COLOURS[entry.level], outline=INK)
            canvas.create_text(x, y - 6, text=entry.patient_id, fill="white")
            canvas.create_text(x, y + 8, text=f"[{index}]  L{entry.level}", fill="white",
                               font="TkSmallCaptionFont")
        self._fit_scroll(canvas)

    # ----- linked list -----

    def _draw_list(self, patient):
        canvas = self.list_canvas
        canvas.delete("all")
        if patient is None:
            self.list_title.configure(text="Linked list: medical history")
            self._empty(canvas, "Select a patient to see their history")
            return
        self.list_title.configure(
            text=f"Linked list: history of {patient.name} ({len(patient.history)} nodes)")

        x, y = 10, 40
        node = patient.history.head
        while node is not None:
            canvas.create_rectangle(x, y - 20, x + 130, y + 20, fill=NODE, outline=INK)
            canvas.create_text(x + 8, y - 8, anchor="w", text=f"Visit {node.data.number}",
                               fill=MUTED, font="TkSmallCaptionFont")
            canvas.create_text(x + 8, y + 7, anchor="w", fill=INK,
                               text=self._shorten(node.data.diagnosis, 15))
            labels = [name for name, end in (("head", patient.history.head),
                                             ("tail", patient.history.tail)) if node is end]
            canvas.create_text(x + 65, y - 29, text=", ".join(labels), fill=MUTED,
                               font="TkSmallCaptionFont")
            canvas.create_line(x + 130, y, x + 160, y, arrow="last", fill=INK, width=2)
            x += 160
            node = node.next
        canvas.create_text(x + 6, y, anchor="w", text="None", fill=MUTED)
        self._fit_scroll(canvas)

    # ----- helpers -----

    def _size(self, canvas):
        """Real size on screen, or the requested size before the first display."""
        if canvas.winfo_width() > 1:
            return canvas.winfo_width(), canvas.winfo_height()
        return canvas.winfo_reqwidth(), canvas.winfo_reqheight()

    def _empty(self, canvas, message):
        width, height = self._size(canvas)
        canvas.create_text(width / 2, height / 2, text=message, fill=MUTED)
        self._fit_scroll(canvas)

    def _fit_scroll(self, canvas):
        _, _, right, bottom = canvas.bbox("all")
        width, height = self._size(canvas)
        canvas.configure(scrollregion=(0, 0, max(right + 10, width - 4),
                                       max(bottom + 6, height - 4)))

    def _shorten(self, text, length):
        return text if len(text) <= length else text[:length - 1] + "\u2026"
