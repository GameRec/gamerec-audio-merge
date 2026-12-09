import os
import sys
import json
import shutil
import ctypes
import subprocess
import threading
import webbrowser
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image
import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

# Konfiguracja wyglądu GameRec
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

ACCENT_COLOR = "#FF5500"
ACCENT_HOVER = "#E04800"
BG_DARK = "#121316"
TITLEBAR_BG = "#0D0E11"
CARD_BG = "#1B1D22"
ITEM_BG = "#23262E"
TEXT_MUTED = "#8E929F"
SUCCESS_COLOR = "#2ECC71"
ERROR_COLOR = "#E74C3C"

# Linki społecznościowe i wsparcia
URL_WEBSITE = "https://gamerec.org"
URL_GITHUB = "https://github.com/gamerec"
URL_COFFEE = "https://ko-fi.com/gamerec"

TRANSLATIONS = {
    "EN": {
        "queue_title": "File queue (drag & drop files here)",
        "btn_clear": "Clear list",
        "btn_add": "+ Add files",
        "placeholder": "\n\n📥\nDrag & drop recordings (.mkv, .mp4, .mov) here\nor click '+ Add files'",
        "out_label": "Output folder (optional — empty = source folder + '_merged' suffix):",
        "out_placeholder": "Default: same folder as input file...",
        "btn_browse": "Browse folder",
        "status_ready": "Ready.",
        "status_missing_ffmpeg": "⚠️ Missing ffmpeg.exe / ffprobe.exe! Place them in the app folder.",
        "status_queued": "In queue: {count} file(s)",
        "status_cleared": "List cleared.",
        "status_processing": "Processing: {filename}",
        "status_done_all": "Queue processing finished.",
        "btn_start": "MERGE AUDIO TRACKS",
        "btn_processing": "PROCESSING...",
        "btn_coffee": "☕ Like it? Buy me a coffee!",
        "item_pending": "Pending",
        "item_analyzing": "Analyzing...",
        "item_merging": "Merging ({count} tr.)...",
        "item_done": "Done ({count} → 1)",
        "item_error": "Error: {msg}",
        "err_no_audio": "No audio tracks found",
        "err_ffmpeg_missing": "Missing ffmpeg.exe / ffprobe.exe in app folder",
        "err_ffmpeg_fail": "FFmpeg error",
        "dlg_select_files": "Select video files",
        "dlg_video_files": "Video files",
        "dlg_all_files": "All files",
        "dlg_select_folder": "Select output folder",
        "dlg_no_files": "No pending files to process.",
        "dlg_exit_title": "Processing in progress",
        "dlg_exit_msg": "Audio merging is still running. Are you sure you want to quit?"
    },
    "PL": {
        "queue_title": "Kolejka plików (przeciągnij i upuść pliki tutaj)",
        "btn_clear": "Wyczyść listę",
        "btn_add": "+ Dodaj pliki",
        "placeholder": "\n\n📥\nPrzeciągnij nagrania (.mkv, .mp4, .mov) tutaj\nlub kliknij '+ Dodaj pliki'",
        "out_label": "Folder zapisu (opcjonalnie — puste = folder źródłowy + dopisek '_merged'):",
        "out_placeholder": "Domyślnie: ten sam folder co plik wejściowy...",
        "btn_browse": "Wybierz folder",
        "status_ready": "Gotowy do pracy.",
        "status_missing_ffmpeg": "⚠️ Brak ffmpeg.exe / ffprobe.exe! Wrzuć je do folderu z programem.",
        "status_queued": "W kolejce: {count} plików",
        "status_cleared": "Wyczyszczono listę.",
        "status_processing": "Przetwarzanie: {filename}",
        "status_done_all": "Zakończono przetwarzanie kolejki.",
        "btn_start": "SCAL ŚCIEŻKI AUDIO",
        "btn_processing": "PRZETWARZANIE...",
        "btn_coffee": "☕ Podoba się? Postaw mi kawę!",
        "item_pending": "Oczekuje",
        "item_analyzing": "Analiza...",
        "item_merging": "Scalanie ({count} ś.)...",
        "item_done": "Gotowe ({count} → 1)",
        "item_error": "Błąd: {msg}",
        "err_no_audio": "Brak ścieżek audio w pliku",
        "err_ffmpeg_missing": "Brak ffmpeg.exe / ffprobe.exe w folderze programu",
        "err_ffmpeg_fail": "Błąd FFmpeg",
        "dlg_select_files": "Wybierz pliki wideo",
        "dlg_video_files": "Pliki wideo",
        "dlg_all_files": "Wszystkie pliki",
        "dlg_select_folder": "Wybierz folder docelowy",
        "dlg_no_files": "Brak nowych plików do przetworzenia.",
        "dlg_exit_title": "Przetwarzanie w toku",
        "dlg_exit_msg": "Trwa scalanie plików. Czy na pewno zamknąć program?"
    }
}


def resource_path(relative_path):
    """Zwraca ścieżkę do zasobów spakowanych w PyInstallerze (_MEIPASS) lub obok skryptu."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def app_dir_path(filename):
    """Zwraca ścieżkę obok pliku .exe (lub .py) dla zewnętrznych binarek jak ffmpeg.exe."""
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, filename)


def resolve_tool(tool_name):
    """Szuka narzędzia obok programu (.exe), a jeśli nie ma — w systemowym PATH."""
    exe_name = f"{tool_name}.exe" if os.name == "nt" else tool_name
    local_candidate = app_dir_path(exe_name)
    if os.path.isfile(local_candidate):
        return local_candidate
    return shutil.which(exe_name)


class TkDnDWrapper(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.TkdndVersion = TkinterDnD._require(self)


class GameRecAudioMerger(TkDnDWrapper):
    def __init__(self):
        super().__init__()

        self.lang = "EN"  # Domyślny język startowy: Angielski
        self.title("GameRec Audio Merger")
        self.geometry("780x610")
        self.configure(fg_color=BG_DARK)

        # Okno bezramkowe
        self.overrideredirect(True)
        self._center_window(780, 610)
        self._setup_window_icon_and_taskbar()

        self.file_queue = []
        self.is_processing = False
        self._drag_x = 0
        self._drag_y = 0

        self._build_ui()
        self._setup_dnd()
        self._check_ffmpeg_on_startup()

    def t(self, key, **kwargs):
        text = TRANSLATIONS[self.lang].get(key, key)
        return text.format(**kwargs) if kwargs else text

    def _center_window(self, width, height):
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _setup_window_icon_and_taskbar(self):
        ico_path = resource_path("icon.ico")
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass

        if os.name == "nt":
            self.after(10, self._apply_windows_appwindow_style)

    def _apply_windows_appwindow_style(self):
        GWL_EXSTYLE = -20
        WS_EX_APPWINDOW = 0x00040000
        WS_EX_TOOLWINDOW = 0x00000080
        hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        self.wm_withdraw()
        self.after(10, self.wm_deiconify)

    def minimize_window(self):
        if os.name == "nt":
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            ctypes.windll.user32.ShowWindow(hwnd, 6)
        else:
            self.iconify()

    def close_window(self):
        if self.is_processing:
            if not messagebox.askyesno(self.t("dlg_exit_title"), self.t("dlg_exit_msg")):
                return
        self.destroy()

    def _start_move(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_move(self, event):
        x = self.winfo_x() + (event.x - self._drag_x)
        y = self.winfo_y() + (event.y - self._drag_y)
        self.geometry(f"+{x}+{y}")

    def _check_ffmpeg_on_startup(self):
        if not resolve_tool("ffmpeg") or not resolve_tool("ffprobe"):
            self.status_label.configure(text=self.t("status_missing_ffmpeg"), text_color=ERROR_COLOR)
        else:
            self.status_label.configure(text=self.t("status_ready"), text_color=TEXT_MUTED)

    def change_language(self, new_lang):
        if new_lang == self.lang:
            return
        self.lang = new_lang

        # Aktualizacja etykiet UI
        self.lbl_queue_title.configure(text=self.t("queue_title"))
        self.btn_clear.configure(text=self.t("btn_clear"))
        self.btn_add.configure(text=self.t("btn_add"))
        self.lbl_out_title.configure(text=self.t("out_label"))
        self.entry_output.configure(placeholder_text=self.t("out_placeholder"))
        self.btn_browse.configure(text=self.t("btn_browse"))
        self.btn_coffee.configure(text=self.t("btn_coffee"))

        if self.empty_placeholder and self.empty_placeholder.winfo_exists():
            self.empty_placeholder.configure(text=self.t("placeholder"))

        if self.is_processing:
            self.btn_start.configure(text=self.t("btn_processing"))
        else:
            self.btn_start.configure(text=self.t("btn_start"))
            if not resolve_tool("ffmpeg") or not resolve_tool("ffprobe"):
                self.status_label.configure(text=self.t("status_missing_ffmpeg"), text_color=ERROR_COLOR)
            elif self.file_queue:
                self.status_label.configure(text=self.t("status_queued", count=len(self.file_queue)), text_color=TEXT_MUTED)
            else:
                self.status_label.configure(text=self.t("status_ready"), text_color=TEXT_MUTED)

        # Odświeżenie statusów elementów już znajdujących się na liście
        for item in self.file_queue:
            st = item["status"]
            if st == "pending":
                item["status_lbl"].configure(text=self.t("item_pending"))
            elif st == "done":
                item["status_lbl"].configure(text=self.t("item_done", count=item.get("tracks", "?")))

    def _build_ui(self):
        outer_border = ctk.CTkFrame(
            self,
            fg_color=BG_DARK,
            corner_radius=0,
            border_width=1,
            border_color="#2C303A"
        )
        outer_border.pack(fill="both", expand=True)

        # --- WŁASNY PASEK TYTUŁU ---
        titlebar = ctk.CTkFrame(outer_border, fg_color=TITLEBAR_BG, height=48, corner_radius=0)
        titlebar.pack(fill="x", side="top", padx=1, pady=(1, 0))
        titlebar.pack_propagate(False)

        logo_path = resource_path("icon.png")
        if os.path.exists(logo_path):
            pil_img = Image.open(logo_path)
            self.logo_image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(28, 28))
            logo_lbl = ctk.CTkLabel(titlebar, image=self.logo_image, text="")
            logo_lbl.pack(side="left", padx=(14, 8))
            logo_lbl.bind("<Button-1>", self._start_move)
            logo_lbl.bind("<B1-Motion>", self._do_move)

        lbl_brand = ctk.CTkLabel(
            titlebar,
            text="GAMEREC",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=ACCENT_COLOR
        )
        lbl_brand.pack(side="left", padx=(4 if not os.path.exists(logo_path) else 0, 0))

        lbl_sub = ctk.CTkLabel(
            titlebar,
            text=" // AUDIO TRACK MERGER",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#FFFFFF"
        )
        lbl_sub.pack(side="left")

        for widget in (titlebar, lbl_brand, lbl_sub):
            widget.bind("<Button-1>", self._start_move)
            widget.bind("<B1-Motion>", self._do_move)

        # Przyciski kontrolne okna (prawy górny róg)
        btn_close = ctk.CTkButton(
            titlebar,
            text="✕",
            width=42,
            height=36,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#C0392B",
            text_color="#D0D4DC",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.close_window
        )
        btn_close.pack(side="right", padx=(2, 8))

        btn_min = ctk.CTkButton(
            titlebar,
            text="—",
            width=42,
            height=36,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#252932",
            text_color="#D0D4DC",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.minimize_window
        )
        btn_min.pack(side="right", padx=2)

        # Przełącznik języka EN / PL
        self.lang_switch = ctk.CTkSegmentedButton(
            titlebar,
            values=["EN", "PL"],
            width=76,
            height=26,
            font=ctk.CTkFont(size=11, weight="bold"),
            selected_color=ACCENT_COLOR,
            selected_hover_color=ACCENT_HOVER,
            unselected_color="#1D2027",
            unselected_hover_color="#2A2E38",
            command=self.change_language
        )
        self.lang_switch.set("EN")
        self.lang_switch.pack(side="right", padx=(0, 12))

        # --- STREFA DRAG & DROP / LISTA PLIKÓW ---
        list_container = ctk.CTkFrame(outer_border, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#2D313B")
        list_container.pack(fill="both", expand=True, padx=20, pady=(16, 10))

        list_toolbar = ctk.CTkFrame(list_container, fg_color="transparent")
        list_toolbar.pack(fill="x", padx=14, pady=(12, 6))

        self.lbl_queue_title = ctk.CTkLabel(
            list_toolbar,
            text=self.t("queue_title"),
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#D0D4DC"
        )
        self.lbl_queue_title.pack(side="left")

        self.btn_clear = ctk.CTkButton(
            list_toolbar,
            text=self.t("btn_clear"),
            width=105,
            height=28,
            fg_color="#2A2E37",
            hover_color="#383D49",
            font=ctk.CTkFont(size=12),
            command=self.clear_list
        )
        self.btn_clear.pack(side="right", padx=(6, 0))

        self.btn_add = ctk.CTkButton(
            list_toolbar,
            text=self.t("btn_add"),
            width=105,
            height=28,
            fg_color="#2A2E37",
            hover_color="#383D49",
            font=ctk.CTkFont(size=12),
            command=self.browse_files
        )
        self.btn_add.pack(side="right")

        self.scroll_frame = ctk.CTkScrollableFrame(list_container, fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.empty_placeholder = ctk.CTkLabel(
            self.scroll_frame,
            text=self.t("placeholder"),
            font=ctk.CTkFont(size=14),
            text_color=TEXT_MUTED,
            justify="center"
        )
        self.empty_placeholder.pack(expand=True, pady=35)

        # --- ŚCIEŻKA ZAPISU ---
        out_frame = ctk.CTkFrame(outer_border, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#2D313B")
        out_frame.pack(fill="x", padx=20, pady=(2, 10))

        self.lbl_out_title = ctk.CTkLabel(
            out_frame,
            text=self.t("out_label"),
            font=ctk.CTkFont(size=12),
            text_color="#D0D4DC"
        )
        self.lbl_out_title.pack(anchor="w", padx=14, pady=(10, 4))

        path_row = ctk.CTkFrame(out_frame, fg_color="transparent")
        path_row.pack(fill="x", padx=14, pady=(0, 12))

        self.output_dir_var = tk.StringVar()
        self.entry_output = ctk.CTkEntry(
            path_row,
            textvariable=self.output_dir_var,
            placeholder_text=self.t("out_placeholder"),
            height=34,
            fg_color=ITEM_BG,
            border_color="#353A46"
        )
        self.entry_output.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_browse = ctk.CTkButton(
            path_row,
            text=self.t("btn_browse"),
            width=120,
            height=34,
            fg_color="#2A2E37",
            hover_color="#383D49",
            command=self.browse_output_dir
        )
        self.btn_browse.pack(side="left")

        # --- PASEK AKCJI ---
        action_bar = ctk.CTkFrame(outer_border, fg_color="transparent")
        action_bar.pack(fill="x", padx=20, pady=(2, 10))

        self.status_label = ctk.CTkLabel(
            action_bar,
            text=self.t("status_ready"),
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED
        )
        self.status_label.pack(side="left")

        self.btn_start = ctk.CTkButton(
            action_bar,
            text=self.t("btn_start"),
            width=215,
            height=42,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_processing
        )
        self.btn_start.pack(side="right")

        # --- STOPKA Z LINKAMI I "POSTAW KAWĘ" ---
        footer_links = ctk.CTkFrame(outer_border, fg_color=TITLEBAR_BG, height=42, corner_radius=0)
        footer_links.pack(fill="x", side="bottom", padx=1, pady=(0, 1))
        footer_links.pack_propagate(False)

        self._create_link_label(footer_links, "🌐 gamerec.org", URL_WEBSITE).pack(side="left", padx=(16, 12))
        self._create_link_label(footer_links, "💻 GitHub", URL_GITHUB).pack(side="left", padx=8)

        self.btn_coffee = ctk.CTkButton(
            footer_links,
            text=self.t("btn_coffee"),
            height=28,
            corner_radius=6,
            fg_color="#292218",
            hover_color="#3D3121",
            border_width=1,
            border_color="#FF9F1C",
            text_color="#FFB84D",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: webbrowser.open(URL_COFFEE)
        )
        self.btn_coffee.pack(side="right", padx=14, pady=6)

    def _create_link_label(self, parent, text, url):
        lbl = ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
            cursor="hand2"
        )
        lbl.bind("<Button-1>", lambda e: webbrowser.open(url))
        lbl.bind("<Enter>", lambda e: lbl.configure(text_color="#FFFFFF"))
        lbl.bind("<Leave>", lambda e: lbl.configure(text_color=TEXT_MUTED))
        return lbl

    def _setup_dnd(self):
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drop(self, event):
        raw_files = self.tk.splitlist(event.data)
        self.add_files(raw_files)

    def browse_files(self):
        files = filedialog.askopenfilenames(
            title=self.t("dlg_select_files"),
            filetypes=[
                (self.t("dlg_video_files"), "*.mkv *.mp4 *.mov *.avi *.ts *.webm"),
                (self.t("dlg_all_files"), "*.*")
            ]
        )
        if files:
            self.add_files(files)

    def browse_output_dir(self):
        folder = filedialog.askdirectory(title=self.t("dlg_select_folder"))
        if folder:
            self.output_dir_var.set(folder)

    def add_files(self, paths):
        added = 0
        existing_paths = {item["path"] for item in self.file_queue}

        for p in paths:
            p = os.path.normpath(p)
            if os.path.isfile(p) and p not in existing_paths:
                if self.empty_placeholder and self.empty_placeholder.winfo_exists():
                    self.empty_placeholder.destroy()

                row = ctk.CTkFrame(self.scroll_frame, fg_color=ITEM_BG, corner_radius=8)
                row.pack(fill="x", pady=3, padx=2)

                name_lbl = ctk.CTkLabel(
                    row,
                    text=os.path.basename(p),
                    font=ctk.CTkFont(size=13),
                    anchor="w"
                )
                name_lbl.pack(side="left", padx=12, pady=8, fill="x", expand=True)

                status_lbl = ctk.CTkLabel(
                    row,
                    text=self.t("item_pending"),
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color=TEXT_MUTED
                )
                status_lbl.pack(side="right", padx=12)

                self.file_queue.append({
                    "path": p,
                    "status": "pending",
                    "row": row,
                    "status_lbl": status_lbl
                })
                added += 1

        if added:
            self.status_label.configure(text=self.t("status_queued", count=len(self.file_queue)), text_color=TEXT_MUTED)

    def clear_list(self):
        if self.is_processing:
            return
        for item in self.file_queue:
            item["row"].destroy()
        self.file_queue.clear()

        self.empty_placeholder = ctk.CTkLabel(
            self.scroll_frame,
            text=self.t("placeholder"),
            font=ctk.CTkFont(size=14),
            text_color=TEXT_MUTED,
            justify="center"
        )
        self.empty_placeholder.pack(expand=True, pady=35)
        self._check_ffmpeg_on_startup()

    def _get_audio_stream_count(self, ffprobe_bin, filepath):
        cmd = [
            ffprobe_bin, "-v", "error",
            "-select_streams", "a",
            "-show_entries", "stream=index",
            "-of", "json",
            filepath
        ]
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        res = subprocess.run(cmd, capture_output=True, text=True, creationflags=creationflags)
        data = json.loads(res.stdout or "{}")
        return len(data.get("streams", []))

    def _build_safe_output_path(self, input_path):
        custom_dir = self.output_dir_var.get().strip()
        base_dir = custom_dir if custom_dir else os.path.dirname(input_path)
        os.makedirs(base_dir, exist_ok=True)

        stem, ext = os.path.splitext(os.path.basename(input_path))
        candidate = os.path.join(base_dir, f"{stem}_merged{ext}")

        counter = 1
        while os.path.exists(candidate):
            candidate = os.path.join(base_dir, f"{stem}_merged_{counter}{ext}")
            counter += 1

        return candidate

    def start_processing(self):
        if self.is_processing:
            return
        pending = [i for i in self.file_queue if i["status"] == "pending"]
        if not pending:
            messagebox.showinfo("GameRec Audio Merger", self.t("dlg_no_files"))
            return

        self.is_processing = True
        self.btn_start.configure(state="disabled", text=self.t("btn_processing"))
        threading.Thread(target=self._process_worker, daemon=True).start()

    def _process_worker(self):
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        ffmpeg_bin = resolve_tool("ffmpeg")
        ffprobe_bin = resolve_tool("ffprobe")

        for item in self.file_queue:
            if item["status"] != "pending":
                continue

            filepath = item["path"]
            self.after(0, lambda lbl=item["status_lbl"]: lbl.configure(text=self.t("item_analyzing"), text_color="#F1C40F"))
            self.after(0, lambda f=filepath: self.status_label.configure(
                text=self.t("status_processing", filename=os.path.basename(f)),
                text_color=TEXT_MUTED
            ))

            try:
                if not ffmpeg_bin or not ffprobe_bin:
                    raise RuntimeError(self.t("err_ffmpeg_missing"))

                track_count = self._get_audio_stream_count(ffprobe_bin, filepath)
                output_path = self._build_safe_output_path(filepath)

                if track_count <= 0:
                    raise RuntimeError(self.t("err_no_audio"))

                item["tracks"] = track_count
                self.after(0, lambda lbl=item["status_lbl"], tc=track_count: lbl.configure(
                    text=self.t("item_merging", count=tc), text_color=ACCENT_COLOR
                ))

                if track_count == 1:
                    cmd = [
                        ffmpeg_bin, "-y", "-i", filepath,
                        "-map", "0:v?", "-map", "0:a:0",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        output_path
                    ]
                else:
                    inputs_tag = "".join(f"[0:a:{i}]" for i in range(track_count))
                    filter_str = f"{inputs_tag}amix=inputs={track_count}:duration=longest:normalize=0[aout]"
                    cmd = [
                        ffmpeg_bin, "-y", "-i", filepath,
                        "-filter_complex", filter_str,
                        "-map", "0:v?", "-map", "[aout]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                        output_path
                    ]

                proc = subprocess.run(cmd, capture_output=True, text=True, creationflags=creationflags)
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr.splitlines()[-1] if proc.stderr else self.t("err_ffmpeg_fail"))

                item["status"] = "done"
                self.after(0, lambda lbl=item["status_lbl"], tc=track_count: lbl.configure(
                    text=self.t("item_done", count=tc), text_color=SUCCESS_COLOR
                ))

            except Exception as e:
                item["status"] = "error"
                err_msg = str(e)[:42]
                self.after(0, lambda lbl=item["status_lbl"], m=err_msg: lbl.configure(
                    text=self.t("item_error", msg=m), text_color=ERROR_COLOR
                ))

        self.is_processing = False
        self.after(0, lambda: self.btn_start.configure(state="normal", text=self.t("btn_start")))
        self.after(0, lambda: self.status_label.configure(text=self.t("status_done_all"), text_color=TEXT_MUTED))


if __name__ == "__main__":
    app = GameRecAudioMerger()
    app.mainloop()
