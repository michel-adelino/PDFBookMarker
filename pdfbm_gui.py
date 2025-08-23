
# pdfbm_gui.py - Minimal GUI wrapper for pdfbm.py
# - Defers importing pdfbm until run time (so the app starts even if import fails)
# - Designed to be frozen with PyInstaller; include --hidden-import=pdfbm when building
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_TITLE = "PDF Bookmark Builder"

def _chdir_when_frozen():
    # When frozen with PyInstaller, ensure CWD is the exe dir for friendlier file dialogs
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        try:
            os.chdir(os.path.dirname(sys.executable))
        except Exception:
            pass

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        _chdir_when_frozen()
        self.title(APP_TITLE)
        self.geometry("700x400")
        self.resizable(False, False)

        self.in_pdf = tk.StringVar()
        self.out_pdf = tk.StringVar()
        self.csv_path = tk.StringVar()
        self.offset = tk.StringVar(value="0")
        self.page_base = tk.StringVar(value="1")
        self.auto_offset = tk.BooleanVar(value=False)
        self.no_infer_parent = tk.BooleanVar(value=False)
        self.dry_run = tk.BooleanVar(value=False)

        pad = {'padx': 10, 'pady': 6}
        frm = ttk.Frame(self)
        frm.pack(fill="both", expand=True, **pad)

        ttk.Label(frm, text="Input PDF").grid(row=0, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.in_pdf, width=70).grid(row=0, column=1, sticky="we")
        ttk.Button(frm, text="Browse...", command=self.browse_in_pdf).grid(row=0, column=2)

        ttk.Label(frm, text="Output PDF").grid(row=1, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.out_pdf, width=70).grid(row=1, column=1, sticky="we")
        ttk.Button(frm, text="Browse...", command=self.browse_out_pdf).grid(row=1, column=2)

        ttk.Label(frm, text="Bookmarks CSV").grid(row=2, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.csv_path, width=70).grid(row=2, column=1, sticky="we")
        ttk.Button(frm, text="Browse...", command=self.browse_csv).grid(row=2, column=2)

        opt = ttk.LabelFrame(frm, text="Options")
        opt.grid(row=3, column=0, columnspan=3, sticky="we", pady=(8, 0))

        ttk.Label(opt, text="Offset").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(opt, textvariable=self.offset, width=8).grid(row=0, column=1, sticky="w", pady=6)

        ttk.Label(opt, text="Page base").grid(row=0, column=2, sticky="e", padx=(24, 4))
        ttk.Combobox(opt, textvariable=self.page_base, values=["1", "0"], state="readonly", width=6).grid(row=0, column=3, sticky="w")
        ttk.Label(opt, text="(1=printed numbers, 0=PDF index)").grid(row=0, column=4, sticky="w", padx=(6,0))

        ttk.Checkbutton(opt, text="Auto-detect offset (--auto-offset)", variable=self.auto_offset).grid(row=1, column=0, columnspan=5, sticky="w", padx=8)
        ttk.Checkbutton(opt, text="Don't infer parent page (--no-infer-parent-page)", variable=self.no_infer_parent).grid(row=2, column=0, columnspan=5, sticky="w", padx=8)
        ttk.Checkbutton(opt, text="Dry run (no output)", variable=self.dry_run).grid(row=3, column=0, columnspan=5, sticky="w", padx=8)

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=3, sticky="e", pady=(12,0))
        self.run_btn = ttk.Button(btns, text="Run", command=self.run_clicked)
        self.run_btn.grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="Quit", command=self.destroy).grid(row=0, column=1)

        self.log = tk.Text(frm, height=10, width=90, state="disabled")
        self.log.grid(row=5, column=0, columnspan=3, sticky="we", pady=(8,0))

        frm.grid_columnconfigure(1, weight=1)

    def browse_in_pdf(self):
        path = filedialog.askopenfilename(filetypes=[("PDF files","*.pdf"), ("All files","*.*")])
        if path:
            self.in_pdf.set(path)
            base, _ = os.path.splitext(path)
            if not self.out_pdf.get():
                self.out_pdf.set(base + "_bookmarked.pdf")

    def browse_out_pdf(self):
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files","*.pdf")])
        if path:
            self.out_pdf.set(path)

    def browse_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files","*.csv"), ("All files","*.*")])
        if path:
            self.csv_path.set(path)

    def append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def validate(self):
        if not os.path.isfile(self.in_pdf.get()):
            messagebox.showerror("Error","Input PDF not found."); return False
        if not self.dry_run.get() and not self.out_pdf.get():
            messagebox.showerror("Error","Please choose an output path."); return False
        if not os.path.isfile(self.csv_path.get()):
            messagebox.showerror("Error","CSV not found."); return False
        try:
            int(self.offset.get())
        except ValueError:
            messagebox.showerror("Error","Offset must be integer."); return False
        if self.page_base.get() not in ("0","1"):
            messagebox.showerror("Error","Page base must be 0 or 1."); return False
        return True

    def run_clicked(self):
        if not self.validate(): return
        self.run_btn.configure(text="Running...", state="disabled")
        self.append_log("Starting…")
        t = threading.Thread(target=self._worker, daemon=True)
        t.start()

    def _worker(self):
        try:
            # Defer import to runtime. PyInstaller: pass --hidden-import=pdfbm to bundle it.
            try:
                import pdfbm  # noqa: F401
            except Exception as e:
                messagebox.showerror("Import error", f"Could not import bundled 'pdfbm' module: {e}")
                self.append_log(f"ERROR: Could not import pdfbm: {e}")
                return

            argv = ["pdfbm.py",
                    self.in_pdf.get(),
                    self.out_pdf.get() if not self.dry_run.get() else "_dryrun_output.pdf",
                    self.csv_path.get(),
                    "--offset", self.offset.get(),
                    "--page-base", self.page_base.get()]
            if self.auto_offset.get():
                argv.append("--auto-offset")
            if self.no_infer_parent.get():
                argv.append("--no-infer-parent-page")
            if self.dry_run.get():
                argv.append("--dry-run")

            old = sys.argv[:]
            sys.argv = argv
            import io, contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                try:
                    # Import here again so mypy doesn't complain; we need pdfbm.main()
                    import pdfbm  # type: ignore
                    pdfbm.main()
                except SystemExit:
                    pass  # argparse uses sys.exit
            for line in buf.getvalue().splitlines():
                self.append_log(line)
            self.append_log("Done.")
            if not self.dry_run.get():
                messagebox.showinfo("Success", f"Saved: {self.out_pdf.get()}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.append_log(f"ERROR: {e}")
        finally:
            sys.argv = old
            self.run_btn.configure(text="Run", state="normal")

if __name__ == "__main__":
    app = App()
    app.mainloop()
