import os
import sys
import shutil
import hashlib
import threading
import queue
import ctypes
import socket
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

APP_NAME = "Respaldo Multimedia"
DEST_FOLDER = "Respaldo_Multimedia"

MEDIA_EXTENSIONS = {
    "Fotos": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff",
        ".webp", ".heic", ".heif", ".raw", ".dng", ".cr2", ".nef",
        ".arw", ".orf", ".rw2"
    },
    "Videos": {
        ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm",
        ".m4v", ".mpg", ".mpeg", ".3gp", ".mts", ".m2ts"
    },
    "Audio": {
        ".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".wma",
        ".aiff", ".alac", ".opus", ".mid", ".midi"
    }
}

SKIP_DIR_NAMES = {
    "appdata", "$recycle.bin", "system volume information",
    "windows", "program files", "program files (x86)"
}

def app_location():
    # In a PyInstaller executable, use the location of the EXE on the USB.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

def is_removable_drive(path):
    if os.name != "nt":
        return False
    drive = str(Path(path).resolve())[:3]
    try:
        return ctypes.windll.kernel32.GetDriveTypeW(drive) == 2
    except Exception:
        return False

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def source_folders():
    home = Path.home()
    candidates = [
        home / "Pictures", home / "Videos", home / "Music",
        home / "Downloads", home / "Desktop", home / "Documents",
        home / "OneDrive" / "Pictures", home / "OneDrive" / "Videos",
        home / "OneDrive" / "Music", home / "OneDrive" / "Downloads",
        home / "OneDrive" / "Desktop", home / "OneDrive" / "Documents",
    ]
    result = []
    seen = set()
    for p in candidates:
        try:
            rp = str(p.resolve()).lower()
            if p.is_dir() and rp not in seen:
                result.append(p)
                seen.add(rp)
        except OSError:
            pass
    return result

def classify(path):
    ext = path.suffix.lower()
    for category, extensions in MEDIA_EXTENSIONS.items():
        if ext in extensions:
            return category
    return None

class BackupApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("620x440")
        self.root.minsize(560, 400)
        self.events = queue.Queue()
        self.running = False
        self.cancel_requested = False
        self.usb_root = app_location().anchor

        self.build_ui()
        self.root.after(150, self.process_events)

    def build_ui(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Respaldo Multimedia", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="Copia fotos, vídeos y audio del usuario actual a esta memoria USB.",
            wraplength=570
        ).pack(anchor="w", pady=(5, 14))

        info = ttk.LabelFrame(outer, text="Destino", padding=10)
        info.pack(fill="x")
        ttk.Label(info, text=f"Memoria detectada: {self.usb_root or 'No identificada'}").pack(anchor="w")
        ttk.Label(info, text=f"Carpeta: {DEST_FOLDER}").pack(anchor="w", pady=(3, 0))

        self.status = tk.StringVar(value="Listo para comenzar.")
        ttk.Label(outer, textvariable=self.status, wraplength=570).pack(anchor="w", pady=(18, 7))

        self.progress = ttk.Progressbar(outer, mode="indeterminate")
        self.progress.pack(fill="x")

        self.log = tk.Text(outer, height=10, wrap="word", state="disabled", font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, pady=(12, 10))

        buttons = ttk.Frame(outer)
        buttons.pack(fill="x")
        self.start_btn = ttk.Button(buttons, text="Iniciar respaldo", command=self.start_backup)
        self.start_btn.pack(side="left")
        self.cancel_btn = ttk.Button(buttons, text="Cancelar", command=self.cancel_backup, state="disabled")
        self.cancel_btn.pack(side="left", padx=8)
        ttk.Button(buttons, text="Salir", command=self.root.destroy).pack(side="right")

        if os.name != "nt":
            self.write_log("Aviso: esta versión está diseñada para Windows.")
        elif not is_removable_drive(app_location()):
            self.write_log("Aviso: el programa no parece ejecutarse desde una unidad extraíble.")
            self.write_log("El respaldo se guardará junto al programa. Comprueba el destino antes de continuar.")

    def write_log(self, message):
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start_backup(self):
        if self.running:
            return
        if os.name != "nt":
            messagebox.showerror("Sistema no compatible", "Esta versión está diseñada para Windows.")
            return
        dest_root = Path(self.usb_root) / DEST_FOLDER
        if not self.usb_root or not Path(self.usb_root).exists():
            messagebox.showerror("Destino no disponible", "No se pudo identificar la memoria USB.")
            return
        if not is_removable_drive(app_location()):
            ok = messagebox.askyesno(
                "Confirmar destino",
                f"El programa no detectó una unidad extraíble.\nSe guardará en:\n{dest_root}\n\n¿Deseas continuar?"
            )
            if not ok:
                return
        folders = source_folders()
        if not folders:
            messagebox.showwarning("No hay carpetas", "No se encontraron las carpetas habituales del usuario.")
            return
        self.running = True
        self.cancel_requested = False
        self.start_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress.start(12)
        self.status.set("Buscando archivos multimedia...")
        self.write_log("Inicio: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        threading.Thread(target=self.worker, args=(folders, dest_root), daemon=True).start()

    def cancel_backup(self):
        self.cancel_requested = True
        self.status.set("Solicitando cancelación...")

    def worker(self, folders, dest_root):
        counts = {"Fotos": 0, "Videos": 0, "Audio": 0, "Omitidos": 0, "Errores": 0}
        total_bytes = 0
        computer = socket.gethostname()
        user = os.environ.get("USERNAME", "Usuario")
        target_base = dest_root / computer / user

        try:
            dest_root.mkdir(parents=True, exist_ok=True)
            target_base.mkdir(parents=True, exist_ok=True)
            self.events.put(("log", f"Equipo: {computer} | Usuario: {user}"))
            self.events.put(("log", "Carpetas examinadas: " + ", ".join(str(p) for p in folders)))

            for source_root in folders:
                for current, dirs, files in os.walk(source_root):
                    if self.cancel_requested:
                        raise InterruptedError("Respaldo cancelado por el usuario.")
                    dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIR_NAMES and not d.startswith(".")]
                    current_path = Path(current)
                    for filename in files:
                        if self.cancel_requested:
                            raise InterruptedError("Respaldo cancelado por el usuario.")
                        src = current_path / filename
                        category = classify(src)
                        if not category:
                            continue
                        try:
                            rel = src.relative_to(source_root)
                            dest_dir = target_base / category / source_root.name / rel.parent
                            dest_dir.mkdir(parents=True, exist_ok=True)
                            dest = dest_dir / src.name

                            if dest.exists():
                                # Avoid duplicate copying when destination content is identical.
                                if dest.stat().st_size == src.stat().st_size and sha256_file(dest) == sha256_file(src):
                                    counts["Omitidos"] += 1
                                    continue
                                # Preserve both versions rather than overwrite.
                                stamp = datetime.fromtimestamp(src.stat().st_mtime).strftime("%Y%m%d_%H%M%S")
                                dest = dest.with_name(f"{dest.stem}_{stamp}{dest.suffix}")
                                if dest.exists():
                                    counts["Omitidos"] += 1
                                    continue

                            shutil.copy2(src, dest)
                            # Verify the copy before counting it as successful.
                            if src.stat().st_size != dest.stat().st_size or sha256_file(src) != sha256_file(dest):
                                raise IOError("La verificación del archivo no coincidió.")
                            counts[category] += 1
                            total_bytes += dest.stat().st_size
                            self.events.put(("status", f"Copiando: {src.name}"))
                        except (PermissionError, OSError) as e:
                            counts["Errores"] += 1
                            self.events.put(("log", f"ERROR: {src} — {e}"))

            summary = (
                f"Finalizado. Fotos: {counts['Fotos']} | Vídeos: {counts['Videos']} | "
                f"Audio: {counts['Audio']} | Omitidos: {counts['Omitidos']} | "
                f"Errores: {counts['Errores']} | Copiado: {total_bytes / (1024**3):.2f} GB"
            )
            self.events.put(("done", summary))
        except InterruptedError as e:
            self.events.put(("done", str(e)))
        except Exception as e:
            self.events.put(("fatal", f"Error inesperado: {e}"))

    def process_events(self):
        try:
            while True:
                kind, message = self.events.get_nowait()
                if kind == "log":
                    self.write_log(message)
                elif kind == "status":
                    self.status.set(message)
                elif kind == "done":
                    self.progress.stop()
                    self.running = False
                    self.start_btn.configure(state="normal")
                    self.cancel_btn.configure(state="disabled")
                    self.status.set(message)
                    self.write_log(message)
                elif kind == "fatal":
                    self.progress.stop()
                    self.running = False
                    self.start_btn.configure(state="normal")
                    self.cancel_btn.configure(state="disabled")
                    self.status.set("El respaldo terminó con un error.")
                    self.write_log(message)
                    messagebox.showerror("Error", message)
        except queue.Empty:
            pass
        self.root.after(150, self.process_events)

if __name__ == "__main__":
    root = tk.Tk()
    app = BackupApp(root)
    root.mainloop()
