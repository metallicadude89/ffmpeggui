#!/usr/bin/env python3
"""
Context-aware FFmpeg GUI with file dialog filters
Shows only video files when a video format is selected and only audio files when an audio format is selected.
Requires ffmpeg in PATH.
"""

import os
import shutil
import subprocess
import threading
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Supported formats
VIDEO_FORMATS = ["mp4", "mkv", "webm", "avi", "mov"]
AUDIO_FORMATS = ["mp3", "wav", "aac", "m4a"]
SUPPORTED_FORMATS = VIDEO_FORMATS + AUDIO_FORMATS

def ffmpeg_exists():
    return shutil.which("ffmpeg") is not None

def run_ffmpeg(cmd, on_output=None, on_done=None):
    def worker():
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1,
            )
            for line in proc.stdout:
                if on_output:
                    on_output(line.rstrip())
            proc.wait()
            if on_done:
                on_done(proc.returncode)
        except Exception as e:
            if on_output:
                on_output(f"Error running ffmpeg: {e}")
            if on_done:
                on_done(-1)
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    return t

def filetypes_for_format(fmt, for_output=False, op="convert"):
    """
    Return a list of (label, pattern) tuples for filedialog based on format and operation.
    for_output: if True, return filetypes suitable for saving (includes 'All files').
    op: 'convert', 'trim', 'extract'
    """
    fmt = (fmt or "").lower()
    if fmt in VIDEO_FORMATS:
        types = [("Video files", "*.mp4 *.mkv *.webm *.avi *.mov"), ("All files", "*.*")]
    elif fmt in AUDIO_FORMATS:
        types = [("Audio files", "*.mp3 *.wav *.aac *.m4a"), ("All files", "*.*")]
    else:
        # fallback: show both
        types = [("Video files", "*.mp4 *.mkv *.webm *.avi *.mov"), ("Audio files", "*.mp3 *.wav *.aac *.m4a"), ("All files", "*.*")]
    if for_output:
        # for save dialogs, prefer the specific extension first
        return types
    return types

class FFmpegGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FFmpeg GUI")
        self.geometry("820x520")
        self.resizable(True, True)
        self.create_widgets()
        if not ffmpeg_exists():
            messagebox.showwarning("FFmpeg not found", "FFmpeg is not in PATH. Install FFmpeg and restart.")

    def create_widgets(self):
        pad = 8
        frm = ttk.Frame(self, padding=pad)
        frm.pack(fill="both", expand=True)

        # Input file
        row = ttk.Frame(frm)
        row.pack(fill="x", pady=(0,6))
        ttk.Label(row, text="Input file:", width=12).pack(side="left")
        self.input_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.input_var, width=64).pack(side="left", padx=6)
        ttk.Button(row, text="Browse", command=self.browse_input).pack(side="left")

        # Operation selection
        op_row = ttk.Frame(frm)
        op_row.pack(fill="x", pady=(0,6))
        ttk.Label(op_row, text="Operation:", width=12).pack(side="left")
        self.op_var = tk.StringVar(value="convert")
        ops = [("Convert", "convert"), ("Trim", "trim"), ("Extract audio", "extract")]
        for text, val in ops:
            ttk.Radiobutton(op_row, text=text, variable=self.op_var, value=val, command=self.on_op_change).pack(side="left", padx=6)

        # Convert options (frame)
        self.conv_frame = ttk.Frame(frm)
        self.conv_frame.pack(fill="x", pady=(0,6))
        ttk.Label(self.conv_frame, text="Output format:", width=12).pack(side="left")
        self.format_var = tk.StringVar(value="mp4")
        self.fmt_menu = ttk.Combobox(self.conv_frame, textvariable=self.format_var, values=SUPPORTED_FORMATS, width=12, state="readonly")
        self.fmt_menu.pack(side="left", padx=6)
        self.fmt_menu.bind("<<ComboboxSelected>>", lambda e: self.on_format_change())
        ttk.Label(self.conv_frame, text="Codec options:", width=12).pack(side="left", padx=(12,0))
        self.codec_var = tk.StringVar(value="-c:v copy -c:a copy")
        self.codec_entry = ttk.Entry(self.conv_frame, textvariable=self.codec_var, width=36)
        self.codec_entry.pack(side="left", padx=6)

        # Trim options (frame)
        self.trim_frame = ttk.Frame(frm)
        self.trim_frame.pack(fill="x", pady=(0,6))
        ttk.Label(self.trim_frame, text="Start (hh:mm:ss):", width=12).pack(side="left")
        self.start_var = tk.StringVar()
        self.start_entry = ttk.Entry(self.trim_frame, textvariable=self.start_var, width=12)
        self.start_entry.pack(side="left", padx=6)
        ttk.Label(self.trim_frame, text="Duration (seconds):", width=16).pack(side="left", padx=(12,0))
        self.duration_var = tk.StringVar()
        self.duration_entry = ttk.Entry(self.trim_frame, textvariable=self.duration_var, width=10)
        self.duration_entry.pack(side="left", padx=6)

        # Extract options (frame)
        self.extract_frame = ttk.Frame(frm)
        self.extract_frame.pack(fill="x", pady=(0,6))
        ttk.Label(self.extract_frame, text="Audio format:", width=12).pack(side="left")
        self.audio_fmt_var = tk.StringVar(value="mp3")
        self.audio_menu = ttk.Combobox(self.extract_frame, textvariable=self.audio_fmt_var, values=AUDIO_FORMATS, width=12, state="readonly")
        self.audio_menu.pack(side="left", padx=6)
        ttk.Label(self.extract_frame, text="Force re-encode:", width=14).pack(side="left", padx=(12,0))
        self.reencode_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.extract_frame, variable=self.reencode_var).pack(side="left", padx=6)

        # Output file
        out_row = ttk.Frame(frm)
        out_row.pack(fill="x", pady=(0,6))
        ttk.Label(out_row, text="Output file:", width=12).pack(side="left")
        self.output_var = tk.StringVar()
        ttk.Entry(out_row, textvariable=self.output_var, width=64).pack(side="left", padx=6)
        ttk.Button(out_row, text="Choose", command=self.choose_output).pack(side="left")

        # Buttons
        btn_row = ttk.Frame(frm)
        btn_row.pack(fill="x", pady=(6,6))
        self.run_btn = ttk.Button(btn_row, text="Run", command=self.on_run)
        self.run_btn.pack(side="left")
        ttk.Button(btn_row, text="Stop", command=self.on_stop).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Clear log", command=self.clear_log).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Open output folder", command=self.open_output_folder).pack(side="left", padx=6)

        # Log
        log_frame = ttk.LabelFrame(frm, text="FFmpeg Output")
        log_frame.pack(fill="both", expand=True, pady=(6,0))
        self.log = tk.Text(log_frame, wrap="none", height=14)
        self.log.pack(fill="both", expand=True, side="left")
        vsb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        vsb.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=vsb.set)

        # Status bar
        status_row = ttk.Frame(self)
        status_row.pack(fill="x")
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(status_row, textvariable=self.status_var, anchor="w").pack(fill="x", padx=6, pady=4)

        self.proc_thread = None
        self.current_cmd = None
        self.on_op_change()  # initialize UI state

    def browse_input(self):
        # Show only relevant files based on selected operation and format
        op = self.op_var.get()
        if op == "extract":
            fmt = self.audio_fmt_var.get()
        else:
            fmt = self.format_var.get()
        types = filetypes_for_format(fmt, for_output=False, op=op)
        path = filedialog.askopenfilename(filetypes=types)
        if path:
            self.input_var.set(path)
            self.auto_fill_output()

    def choose_output(self):
        # Suggest extension and show save dialog filtered by chosen format
        op = self.op_var.get()
        if op == "extract":
            fmt = self.audio_fmt_var.get()
        else:
            fmt = self.format_var.get()
        ext = fmt or self.suggest_extension()
        types = filetypes_for_format(fmt, for_output=True, op=op)
        path = filedialog.asksaveasfilename(defaultextension=f".{ext}", filetypes=types)
        if path:
            self.output_var.set(path)

    def suggest_extension(self):
        op = self.op_var.get()
        if op == "convert":
            return self.format_var.get() or "mp4"
        if op == "extract":
            return self.audio_fmt_var.get() or "mp3"
        return "mp4"

    def auto_fill_output(self):
        inp = self.input_var.get().strip()
        if not inp:
            return
        base, _ = os.path.splitext(os.path.basename(inp))
        ext = self.suggest_extension()
        out = os.path.join(os.path.dirname(inp), f"{base}_out.{ext}")
        self.output_var.set(out)

    def on_op_change(self):
        op = self.op_var.get()
        if op == "convert":
            self.conv_frame.pack(fill="x", pady=(0,6))
            self.trim_frame.forget()
            self.extract_frame.forget()
            self.codec_entry.config(state="normal")
            self.fmt_menu.config(state="readonly")
            self.status_var.set("Operation: Convert")
        elif op == "trim":
            self.conv_frame.forget()
            self.trim_frame.pack(fill="x", pady=(0,6))
            self.extract_frame.forget()
            self.start_entry.config(state="normal")
            self.duration_entry.config(state="normal")
            self.status_var.set("Operation: Trim")
        else:  # extract
            self.conv_frame.forget()
            self.trim_frame.forget()
            self.extract_frame.pack(fill="x", pady=(0,6))
            self.audio_menu.config(state="readonly")
            self.status_var.set("Operation: Extract audio")
        if self.input_var.get().strip():
            self.auto_fill_output()

    def on_format_change(self):
        # When format changes, update suggested output extension and keep dialogs in sync
        if self.input_var.get().strip():
            self.auto_fill_output()

    def build_command(self):
        inp = self.input_var.get().strip()
        out = self.output_var.get().strip()
        if not inp:
            raise ValueError("Input file required")
        if not out:
            base, _ = os.path.splitext(os.path.basename(inp))
            out = os.path.join(os.path.dirname(inp), f"{base}_out.{self.suggest_extension()}")
            self.output_var.set(out)
        op = self.op_var.get()
        if op == "convert":
            fmt = self.format_var.get().strip()
            codec_opts = self.codec_var.get().strip()
            cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "info", "-i", inp]
            if codec_opts:
                cmd += codec_opts.split()
            if fmt and not out.lower().endswith(f".{fmt}"):
                out = out + f".{fmt}"
        elif op == "trim":
            start = self.start_var.get().strip()
            dur = self.duration_var.get().strip()
            cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "info"]
            if start:
                cmd += ["-ss", start]
            cmd += ["-i", inp]
            if dur:
                cmd += ["-t", dur]
            cmd += ["-c", "copy"]
        else:  # extract
            fmt = self.audio_fmt_var.get().strip() or "mp3"
            cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "info", "-i", inp, "-vn"]
            if self.reencode_var.get():
                if fmt in ("mp3",):
                    cmd += ["-acodec", "libmp3lame"]
                elif fmt in ("aac","m4a"):
                    cmd += ["-acodec", "aac"]
                elif fmt in ("wav",):
                    cmd += ["-acodec", "pcm_s16le"]
                else:
                    cmd += ["-acodec", "copy"]
            else:
                cmd += ["-acodec", "copy"]
            if not out.lower().endswith(f".{fmt}"):
                out = out + f".{fmt}"
        cmd.append(out)
        return cmd, out

    def on_run(self):
        if not ffmpeg_exists():
            messagebox.showerror("FFmpeg missing", "FFmpeg is not found in PATH. Install FFmpeg first.")
            return
        try:
            cmd, out = self.build_command()
        except ValueError as e:
            messagebox.showerror("Missing input", str(e))
            return
        self.log_insert(f"Running: {' '.join(cmd)}\n")
        self.status_var.set("Running")
        self.run_btn.config(state="disabled")
        self.current_cmd = cmd
        def on_output(line):
            self.log_insert(line + "\n")
        def on_done(code):
            self.run_btn.config(state="normal")
            if code == 0:
                self.status_var.set(f"Done — output: {out}")
                self.log_insert("FFmpeg finished successfully\n")
            else:
                self.status_var.set(f"Failed (code {code})")
                self.log_insert(f"FFmpeg exited with code {code}\n")
            self.current_cmd = None
        self.proc_thread = run_ffmpeg(cmd, on_output=on_output, on_done=on_done)

    def on_stop(self):
        if self.current_cmd:
            self.log_insert("Attempting to stop ffmpeg\n")
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/IM", "ffmpeg.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["pkill", "-f", "ffmpeg"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.status_var.set("Stop requested")
        else:
            self.status_var.set("No running ffmpeg process")

    def clear_log(self):
        self.log.delete("1.0", "end")

    def log_insert(self, text):
        self.log.insert("end", text)
        self.log.see("end")

    def open_output_folder(self):
        out = self.output_var.get().strip()
        if not out:
            messagebox.showinfo("No output", "No output file set")
            return
        folder = os.path.dirname(os.path.abspath(out)) or "."
        try:
            if os.name == "nt":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.run(["open", folder])
            else:
                subprocess.run(["xdg-open", folder])
        except Exception:
            messagebox.showinfo("Open folder", f"Output folder: {folder}")

if __name__ == "__main__":
    app = FFmpegGUI()
    app.mainloop()
