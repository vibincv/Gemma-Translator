import os
import json
import threading
import time
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import pyperclip
import ollama
from deep_translator import GoogleTranslator
from langdetect import detect, DetectorFactory
from PIL import Image, ImageTk
import sys
import pystray
from pystray import MenuItem as item
import subprocess
import shutil
import socket

def get_ollama_path():
    """ Find the Ollama executable on Windows """
    if shutil.which("ollama"):
        return "ollama"
    
    # Common Windows install paths
    possible_paths = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "Ollama", "ollama.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Ollama", "ollama.exe"),
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None

def start_ollama():
    """ Try to start Ollama background service """
    path = get_ollama_path()
    if path:
        try:
            # Check if port 11434 is already in use
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(('localhost', 11434)) == 0:
                    print("DEBUG: Ollama service is already running.")
                    return True
            
            print(f"DEBUG: Starting Ollama service from {path}")
            if os.name == 'nt':
                # Use subprocess.Popen with creationflags to hide the window
                subprocess.Popen([path, "serve"], creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                subprocess.Popen([path, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # Give it a moment to start
            time.sleep(2)
            return True
        except Exception as e:
            print(f"ERROR starting Ollama: {e}")
    return False

def stop_ollama_service():
    """ Stop Ollama service on Windows """
    if os.name == 'nt':
        try:
            subprocess.run(["taskkill", "/F", "/IM", "ollama.exe", "/T"], 
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("DEBUG: Ollama service stopped.")
        except:
            pass

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        if hasattr(sys, '_MEIPASS'):
            return os.path.join(sys._MEIPASS, relative_path)
        base_path = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# Ensure consistent results from langdetect
DetectorFactory.seed = 0

class SettingsManager:
    def __init__(self, config_path="config.json"):
        self.config_path = config_path
        self.settings = self.load_settings()

    def load_settings(self):
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                return json.load(f)
        defaults = {"target_language": "English", "local_model": "gemma3:1b", "bubble_duration": 5, "theme": "dark"}
        self.settings = defaults
        self.save_settings()
        return defaults

    def save_settings(self):
        with open(self.config_path, 'w') as f:
            json.dump(self.settings, f, indent=4)

    def get(self, key):
        return self.settings.get(key)

    def set(self, key, value):
        self.settings[key] = value
        self.save_settings()

class TranslationEngine:
    def __init__(self, settings):
        self.settings = settings
        self.online_enabled = False

    def translate(self, text):
        if not text.strip():
            return "Clipboard is empty or contains non-text data."

        # Try Local Ollama first
        try:
            model = self.settings.get("local_model")
            prompt = f"Translate the following text to {self.settings.get('target_language')}. Only return the translation, no extra text:\n\n{text}"
            response = ollama.generate(model=model, prompt=prompt)
            return response['response'].strip()
        except Exception as e:
            print(f"Ollama Error: {e}")
            if not self.online_enabled:
                if messagebox.askyesno("Local model offline", "Local model offline. Connect to online translation?"):
                    self.online_enabled = True
                else:
                    return "Local model offline. Online translation declined."
            
            # Fallback to Online
            try:
                target = self.settings.get("target_language").lower()
                # Simple mapping for deep-translator if needed, though GoogleTranslator handles many names
                translated = GoogleTranslator(source='auto', target=target).translate(text)
                return translated
            except Exception as online_err:
                return f"Error: Both local and online translation failed. ({online_err})"

class TranslationBubble(ctk.CTkToplevel):
    def __init__(self, master, text, duration=5):
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0) # Start transparent for fade-in
        self.attributes("-transparentcolor", "#010101")
        self.configure(fg_color="#010101")
        
        # UI Styling
        self.frame = ctk.CTkFrame(self, corner_radius=15, fg_color=("#F0F0F0", "#1A1A1A"), border_width=2, border_color="#3B8ED0")
        self.frame.pack(padx=10, pady=10, fill="both", expand=True)

        self.label = ctk.CTkLabel(self.frame, text=text, wraplength=250, font=("Inter", 13), padx=15, pady=15)
        self.label.pack()

        # Position near mouse
        x = self.winfo_pointerx() + 10
        y = self.winfo_pointery() + 10
        self.geometry(f"+{x}+{y}")

        # Fade in
        self.fade_in()
        
        # Auto-dismiss
        self.after(duration * 1000, self.start_fade_out)
        self.bind("<Button-1>", lambda e: self.start_fade_out())

    def fade_in(self):
        alpha = self.attributes("-alpha")
        if alpha < 0.95:
            alpha += 0.1
            self.attributes("-alpha", alpha)
            self.after(20, self.fade_in)

    def start_fade_out(self):
        self.fade_out()

    def fade_out(self):
        alpha = self.attributes("-alpha")
        if alpha > 0:
            alpha -= 0.1
            self.attributes("-alpha", alpha)
            self.after(20, self.fade_out)
        else:
            self.destroy()

class FloatingActionButton(ctk.CTk):
    def __init__(self, app_controller):
        super().__init__()
        self.app_controller = app_controller
        self.title("Gemma-Flow")
        
        # Modern FAB Setup
        self.width = 60
        self.height = 60
        # Use a more standard transparency approach for Windows
        self.attributes("-topmost", True)
        self.overrideredirect(True)
        
        # Transparent background for the window
        # Use a color that is unlikely to be used elsewhere
        self.bg_key = "#000001" 
        self.attributes("-transparentcolor", self.bg_key)
        self.configure(fg_color=self.bg_key)

        # Position at bottom right
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        self.geometry(f"{self.width}x{self.height}+{screen_width - 80}+{screen_height - 120}")

        # Load Icon
        try:
            icon_path = resource_path("icon.png")
            print(f"DEBUG: Attempting to load icon from: {icon_path}")
            
            if not os.path.exists(icon_path):
                print(f"DEBUG: Icon not found at {icon_path}. Checking local directory...")
                icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")

            # Open with PIL
            pil_img = Image.open(icon_path).convert("RGBA")
            # Pre-resize for stability
            pil_img = pil_img.resize((self.width, self.height), Image.Resampling.LANCZOS)
            
            self.icon_image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(self.width - 2, self.height - 2))
            print(f"DEBUG: Icon loaded successfully. Size: {pil_img.size}")
        except Exception as e:
            print(f"ERROR: Failed to load icon: {e}")
            self.icon_image = None

        self.button = ctk.CTkButton(
            self, 
            text="GF" if not self.icon_image else "", 
            width=self.width, 
            height=self.height, 
            corner_radius=self.width // 2,
            fg_color="#3B8ED0",
            border_width=0,
            hover_color="#2A6CA6",
            command=self.on_click
        )
        self.button.pack()
        
        # Place icon inside button for better reliability
        if self.icon_image:
            self.icon_label = ctk.CTkLabel(self.button, text="", image=self.icon_image)
            self.icon_label.place(relx=0.5, rely=0.5, anchor="center")
            # Ensure clicks on the label also trigger the button
            self.icon_label.bind("<Button-1>", lambda e: self.on_click())
            self.icon_label.bind("<B1-Motion>", self.on_drag) # Allow dragging via label
            self.icon_label.bind("<Button-3>", self.show_context_menu) # Context menu via label
            
        self.update_idletasks()
        print("DEBUG: FAB Button initialized with internal icon label.")

        # Draggable
        self.button.bind("<B1-Motion>", self.on_drag)
        self.button.bind("<Button-3>", self.show_context_menu)

    def on_drag(self, event):
        x = self.winfo_pointerx() - self.width // 2
        y = self.winfo_pointery() - self.height // 2
        self.geometry(f"+{x}+{y}")

    def on_click(self):
        self.app_controller.trigger_translation()

    def show_context_menu(self, event):
        # Mini settings menu
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Settings", command=self.app_controller.open_settings)
        menu.add_separator()
        menu.add_command(label="Quit", command=self.app_controller.quit_app)
        menu.post(event.x_root, event.y_root)

class GemmaFlowApp:
    def __init__(self):
        self.settings = SettingsManager()
        self.engine = TranslationEngine(self.settings)
        
        ctk.set_appearance_mode(self.settings.get("theme") or "dark")
        ctk.set_default_color_theme("blue")

        self.fab = FloatingActionButton(self)
        
        # Try to ensure Ollama is running
        start_ollama()
        
        # Tray Icon Setup
        self.setup_tray()

    def setup_tray(self):
        try:
            icon_img = Image.open(resource_path("icon.png"))
        except:
            icon_img = Image.new('RGB', (64, 64), color=(59, 142, 208))
            
        menu = (item('Open', self.show_fab), item('Quit', self.quit_app))
        self.tray = pystray.Icon("GemmaFlow", icon_img, "Gemma-Flow Translator", menu)
        threading.Thread(target=self.tray.run, daemon=True).start()

    def show_fab(self):
        self.fab.deiconify()

    def trigger_translation(self):
        try:
            text = pyperclip.paste()
            # Run translation in thread to avoid UI freeze
            threading.Thread(target=self._process_translation, args=(text,), daemon=True).start()
        except Exception as e:
            self.show_bubble(f"Clipboard Error: {e}")

    def _process_translation(self, text):
        # Visual feedback: Change color to indicate processing
        self.fab.after(0, lambda: self.fab.button.configure(fg_color="#CC7722")) 
        
        result = self.engine.translate(text)
        
        # Reset color and show bubble
        self.fab.after(0, lambda: self.fab.button.configure(fg_color="#3B8ED0"))
        self.fab.after(0, lambda: self.show_bubble(result))

    def show_bubble(self, text):
        TranslationBubble(self.fab, text, duration=self.settings.get("bubble_duration"))

    def open_settings(self):
        # Small setting dialog to change target language
        dialog = ctk.CTkInputDialog(text="Enter Target Language (e.g. French, Spanish, Japanese):", title="Settings")
        new_lang = dialog.get_input()
        if new_lang:
            self.settings.set("target_language", new_lang)

    def quit_app(self):
        self.tray.stop()
        self.fab.destroy()
        stop_ollama_service()
        os._exit(0)

    def run(self):
        self.fab.mainloop()

if __name__ == "__main__":
    app = GemmaFlowApp()
    app.run()
