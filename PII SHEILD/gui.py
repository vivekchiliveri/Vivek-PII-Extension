"""
PII Shield Launcher v7.0 - Minimal Control Panel
Simple start/stop and reset history buttons
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import os
import logging
import sys

# Logging
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
log = logging.getLogger('Launcher').info

log("PII Shield Launcher v7.0")


class PIIShieldLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("PII Shield")
        self.root.geometry("280x140")
        self.root.resizable(False, False)

        # Center on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 280) // 2
        y = (self.root.winfo_screenheight() - 140) // 2
        self.root.geometry(f"280x140+{x}+{y}")

        # State
        self.is_running = False
        self.api_server = None

        self._build_ui()
        log("Launcher ready")

    def _build_ui(self):
        # Main frame with padding
        main = ttk.Frame(self.root, padding=15)
        main.pack(fill=tk.BOTH, expand=True)

        # Title
        title = ttk.Label(main, text="PII Shield", font=('Helvetica', 16, 'bold'))
        title.pack(pady=(0, 10))

        # Status
        self.status_frame = ttk.Frame(main)
        self.status_frame.pack(fill=tk.X, pady=(0, 10))

        self.status_dot = tk.Label(self.status_frame, text="●", fg="gray", font=('Helvetica', 12))
        self.status_dot.pack(side=tk.LEFT)

        self.status_label = ttk.Label(self.status_frame, text="Stopped", font=('Helvetica', 11))
        self.status_label.pack(side=tk.LEFT, padx=(5, 0))

        # Buttons frame
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill=tk.X)

        # Start/Stop button
        self.toggle_btn = ttk.Button(btn_frame, text="Start", command=self.toggle_server, width=12)
        self.toggle_btn.pack(side=tk.LEFT, padx=(0, 10))

        # Reset History button (smaller)
        self.reset_btn = ttk.Button(btn_frame, text="Reset History", command=self.reset_history, width=12)
        self.reset_btn.pack(side=tk.LEFT)

    def toggle_server(self):
        if self.is_running:
            self.stop_server()
        else:
            self.start_server()

    def start_server(self):
        log("Starting API server...")
        self.status_dot.config(fg="orange")
        self.status_label.config(text="Starting...")
        self.toggle_btn.config(state=tk.DISABLED)
        self.root.update()

        def start():
            try:
                # Import and start the API server
                from api_server import app, initialize_model

                # Initialize model
                initialize_model()

                # Start Flask in thread
                self.api_server = threading.Thread(
                    target=lambda: app.run(host='127.0.0.1', port=5001, debug=False, use_reloader=False),
                    daemon=True
                )
                self.api_server.start()

                self.root.after(0, self._on_started)
            except Exception as e:
                log(f"Start failed: {e}")
                self.root.after(0, lambda: self._on_error(str(e)))

        threading.Thread(target=start, daemon=True).start()

    def _on_started(self):
        self.is_running = True
        self.status_dot.config(fg="green")
        self.status_label.config(text="Running on :5001")
        self.toggle_btn.config(text="Stop", state=tk.NORMAL)
        log("API server running on http://127.0.0.1:5001")

    def _on_error(self, error):
        self.status_dot.config(fg="red")
        self.status_label.config(text="Error")
        self.toggle_btn.config(state=tk.NORMAL)
        messagebox.showerror("Error", f"Failed to start:\n{error}")

    def stop_server(self):
        log("Stopping server...")
        # Note: Flask doesn't have a clean stop - we'll just update UI
        # The server will stop when the app exits
        self.is_running = False
        self.status_dot.config(fg="gray")
        self.status_label.config(text="Stopped")
        self.toggle_btn.config(text="Start")
        log("Server stopped (will fully stop on exit)")
        messagebox.showinfo("Info", "Server will fully stop when you close the app.\nRestart the app to start fresh.")

    def reset_history(self):
        result = messagebox.askyesno("Reset History", "Delete all anonymization sessions?\n\nThis cannot be undone.")
        if result:
            try:
                sessions_file = 'sessions.json'
                if os.path.exists(sessions_file):
                    os.remove(sessions_file)
                    log("Sessions cleared")
                    messagebox.showinfo("Success", "History cleared successfully.")
                else:
                    messagebox.showinfo("Info", "No history to clear.")
            except Exception as e:
                log(f"Reset failed: {e}")
                messagebox.showerror("Error", f"Failed to reset:\n{e}")


class ModernPIIDetectorGUI:
    """Compatibility wrapper for main.py"""
    def __init__(self, root):
        self.launcher = PIIShieldLauncher(root)
        # Auto-start the server
        root.after(500, self.launcher.start_server)


def main():
    log("Starting launcher...")
    root = tk.Tk()
    PIIShieldLauncher(root)
    root.mainloop()
    log("Launcher closed")


if __name__ == "__main__":
    main()
