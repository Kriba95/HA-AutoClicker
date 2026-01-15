import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pyautogui
import json
import os
from datetime import datetime
from pynput import mouse, keyboard
import threading
import time
import random
import numpy as np
from license_system import LicenseValidator


class AutomationRecorder:
    def __init__(self, root):
        self.root = root
        self.root.title("HA AutoClicker 2026 - v1.0.2")
        self.root.geometry("800x600")
        self.is_recording = False
        self.is_playing = False
        self.events = []
        self.last_click_event = None
        self.recordings_dir = "recordings"
        os.makedirs(self.recordings_dir, exist_ok=True)
        self.mouse_listener = None
        self.keyboard_listener = None
        self.blink_state = False
        self.blink_job = None
        self.loop_count = tk.IntVar(value=1)
        self.is_looping = False
        self.sequences = []
        self.current_sequence = []
        self.sequences_dir = "sequences"
        os.makedirs(self.sequences_dir, exist_ok=True)

        # License system
        self.license_validator = LicenseValidator()
        self.config = self.load_config()

        if "first_launch" not in self.config:
            self.config["first_launch"] = datetime.now().isoformat()
            self.save_config()

        self.is_activated = self.license_validator.is_activated(self.config)
        self.trial_days_remaining = self.calculate_trial_days_remaining()

        self.setup_ui()
        self.setup_global_hotkeys()
        self.refresh_recordings_list()

    def load_config(self):
        """Load configuration from file"""
        config_file = "config.json"
        if os.path.exists(config_file):
            try:
                with open(config_file, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_config(self):
        """Save configuration to file"""
        config_file = "config.json"
        try:
            with open(config_file, "w") as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")

    def calculate_trial_days_remaining(self):
        """Calculate remaining trial days (30 days from first launch)"""
        if "first_launch" not in self.config:
            return 30

        try:
            first_launch = datetime.fromisoformat(self.config["first_launch"])
            days_elapsed = (datetime.now() - first_launch).days
            days_remaining = max(0, 30 - days_elapsed)
            return days_remaining
        except:
            return 30

    def create_activation_banner(self):
        """Create activation reminder banner"""
        if self.trial_days_remaining > 0:
            bg_color = "#FFF4E6"
            icon_text = "⚠"
            icon_color = "#FF6B00"
            info_text = "Please activate your copy to remove this reminder and unlock all features."
        else:
            bg_color = "#E8F5E9"
            icon_text = "✓"
            icon_color = "#4CAF50"
            info_text = "Thank you for using our application! You can continue using it without restrictions, but a donation of at least $1 (coffee money) is welcome. Plus, you'll get rid of this less annoying banner :) Thank you!"

        banner_frame = tk.Frame(self.root, bg=bg_color, relief="raised", bd=2)
        banner_frame.pack(fill="x", padx=0, pady=0)
        inner_frame = tk.Frame(banner_frame, bg=bg_color)
        inner_frame.pack(fill="x", padx=15, pady=10)

        icon_label = tk.Label(
            inner_frame,
            text=icon_text,
            font=("Segoe UI", 20, "bold"),
            bg=bg_color,
            fg=icon_color,
        )
        icon_label.pack(side="left", padx=(0, 15))
        text_frame = tk.Frame(inner_frame, bg=bg_color)
        text_frame.pack(side="left", fill="both", expand=True)
        title_label = tk.Label(
            text_frame,
            text="This is an UNREGISTERED copy of HA-AutoClicker",
            font=("Segoe UI", 11, "bold"),
            bg=bg_color,
            fg="#000000",
            anchor="w",
        )
        title_label.pack(anchor="w")
        info_label = tk.Label(
            text_frame,
            text=info_text,
            font=("Segoe UI", 9),
            bg=bg_color,
            fg="#333333",
            anchor="w",
        )
        info_label.pack(anchor="w", pady=(2, 0))
        purchase_label = tk.Label(
            text_frame,
            text="Get the full version for only $1 - click here",
            font=("Segoe UI", 9, "bold"),
            bg=bg_color,
            fg="#0066CC",
            anchor="w",
            cursor="hand2",
        )
        purchase_label.pack(anchor="w", pady=(2, 0))
        purchase_label = tk.Label(
            text_frame,
            text="or buy me a coffee ☕ :=)",
            font=("Segoe UI", 9, "bold"),
            bg=bg_color,
            fg="#0066CC",
            anchor="w",
            cursor="hand2",
        )
        purchase_label.pack(anchor="w", pady=(2, 0))

        def open_shop(event):
            import webbrowser

            webbrowser.open("http://nyxa.one/shop/autoclicker-2026")

        purchase_label.bind("<Button-1>", open_shop)

        days_left = self.trial_days_remaining
        trial_text = (
            f"Trial period: {days_left} days remaining"
            if days_left > 0
            else "Trial period: 0 days remaining"
        )
        trial_label = tk.Label(
            text_frame,
            text=trial_text,
            font=("Segoe UI", 9, "italic"),
            bg=bg_color,
            fg="#666666" if days_left > 0 else "#CC0000",
            anchor="w",
        )
        trial_label.pack(anchor="w", pady=(2, 0))
        button_frame = tk.Frame(inner_frame, bg=bg_color)
        button_frame.pack(side="right", padx=(15, 0))

        activate_btn = tk.Button(
            button_frame,
            text="Activate Now",
            font=("Segoe UI", 10, "bold"),
            bg="#FF6B00",
            fg="white",
            activebackground="#FF8C00",
            activeforeground="white",
            relief="raised",
            bd=2,
            padx=20,
            pady=8,
            cursor="hand2",
            command=self.go_to_activate_tab,
        )
        activate_btn.pack(side="top", pady=(0, 5))

        self.activation_banner = banner_frame

    def go_to_activate_tab(self):
        """Switch to the Activate tab"""
        for i in range(self.notebook.index("end")):
            if self.notebook.tab(i, "text") == "Activate":
                self.notebook.select(i)
                break

    def dismiss_banner(self):
        """Dismiss the activation banner (just for this session)"""
        if hasattr(self, "activation_banner"):
            self.activation_banner.destroy()

    def setup_ui(self):
        if not self.is_activated:
            self.create_activation_banner()

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.recording_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.recording_tab, text="Record")
        self.history_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.history_tab, text="History")
        self.sequence_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.sequence_tab, text="Sequence")
        self.settings_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_tab, text="Settings")
        self.activate_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.activate_tab, text="Activate")
        self.about_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.about_tab, text="More")
        self.root.bind("<Tab>", self.switch_to_next_tab)
        self.root.bind("<Shift-Tab>", self.switch_to_previous_tab)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        self.setup_recording_tab()
        self.setup_history_tab()
        self.setup_sequence_tab()
        self.setup_settings_tab()
        self.setup_activate_tab()
        self.setup_about_tab()

        if self.is_activated:
            self.hide_tabs_after_activation_silent()

    def setup_activate_tab(self):
        # Create canvas and scrollbar for scrolling
        canvas = tk.Canvas(self.activate_tab, bg="white", highlightthickness=0)
        scrollbar = tk.Scrollbar(self.activate_tab, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Enable mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        main_frame = tk.Frame(scrollable_frame, bg="white")
        main_frame.pack(fill="both", expand=True)
        header_frame = tk.Frame(main_frame, bg="#F0F0F0", relief="groove", bd=2)
        header_frame.pack(fill="x", padx=0, pady=0)

        header_content = tk.Frame(header_frame, bg="#F0F0F0")
        header_content.pack(fill="x", padx=30, pady=20)

        icon_frame = tk.Frame(header_content, bg="#F0F0F0")
        icon_frame.pack(side="left", padx=(0, 20))

        icon_label = tk.Label(
            icon_frame, text="🔑", font=("Segoe UI", 48), bg="#F0F0F0"
        )
        icon_label.pack()

        text_frame = tk.Frame(header_content, bg="#F0F0F0")
        text_frame.pack(side="left", fill="both", expand=True)

        title_label = tk.Label(
            text_frame,
            text="License Registration",
            font=("Segoe UI", 18, "bold"),
            bg="#F0F0F0",
            fg="#000000",
            anchor="w",
        )
        title_label.pack(anchor="w")

        subtitle_label = tk.Label(
            text_frame,
            text="Thank you for choosing HA-AutoClicker!",
            font=("Segoe UI", 10),
            bg="#F0F0F0",
            fg="#666666",
            anchor="w",
        )
        subtitle_label.pack(anchor="w", pady=(5, 0))
        content_frame = tk.Frame(main_frame, bg="white")
        content_frame.pack(fill="both", expand=True, padx=40, pady=30)
        info_box = tk.Frame(content_frame, bg="#FFFACD", relief="solid", bd=1)
        info_box.pack(fill="x", pady=(0, 20))
        info_inner = tk.Frame(info_box, bg="#FFFACD")
        info_inner.pack(fill="x", padx=15, pady=10)

        info_icon = tk.Label(
            info_inner,
            text="ℹ",
            font=("Segoe UI", 14, "bold"),
            bg="#FFFACD",
            fg="#0066CC",
        )
        info_icon.pack(side="left", padx=(0, 10))

        info_text = tk.Label(
            info_inner,
            text="Once you have a license key, enter it below to activate your copy.\nGet the full version for only $1! Remove all trial reminders and unlock premium features.",
            font=("Segoe UI", 9),
            bg="#FFFACD",
            fg="#000000",
            justify="left",
            anchor="w",
        )
        info_text.pack(side="left", fill="x", expand=True)

        license_section = tk.Frame(content_frame, bg="white")
        license_section.pack(fill="x", pady=(10, 0))

        tk.Label(
            license_section,
            text="Please enter your license key:",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            fg="#000000",
            anchor="w",
        ).pack(anchor="w", pady=(0, 10))

        entry_frame = tk.Frame(license_section, bg="white")
        entry_frame.pack(fill="x", pady=(0, 15))

        tk.Label(
            entry_frame,
            text="License Key:",
            font=("Segoe UI", 10),
            bg="white",
            anchor="w",
        ).pack(side="left", padx=(0, 10))

        self.license_entry = tk.Entry(
            entry_frame, font=("Consolas", 11), relief="solid", bd=1, bg="white"
        )
        self.license_entry.pack(side="left", fill="x", expand=True, ipady=8)

        activate_btn = tk.Button(
            entry_frame,
            text="Register",
            font=("Segoe UI", 10, "bold"),
            bg="#0066CC",
            fg="white",
            activebackground="#0052A3",
            activeforeground="white",
            relief="raised",
            bd=2,
            padx=30,
            pady=10,
            cursor="hand2",
            command=self.activate_license,
        )
        activate_btn.pack(side="left", padx=(10, 0))

        cancel_btn = tk.Button(
            entry_frame,
            text="Cancel",
            font=("Segoe UI", 10),
            bg="#E0E0E0",
            fg="#000000",
            activebackground="#D0D0D0",
            relief="raised",
            bd=2,
            padx=30,
            pady=10,
            cursor="hand2",
            command=lambda: self.notebook.select(0),
        )
        cancel_btn.pack(side="left")

        self.activation_status_label = tk.Label(
            content_frame,
            text="",
            font=("Segoe UI", 10, "bold"),
            bg="white",
            anchor="w",
        )
        self.activation_status_label.pack(anchor="w", pady=(15, 0))

        footer_frame = tk.Frame(content_frame, bg="white")
        footer_frame.pack(fill="x", pady=(20, 0), side="bottom")

        separator = tk.Frame(footer_frame, bg="#CCCCCC", height=1)
        separator.pack(fill="x", pady=(0, 10))

        help_label = tk.Label(
            footer_frame,
            text="Need help? Contact support at: support@nyxa.one",
            font=("Segoe UI", 9, "italic"),
            bg="white",
            fg="#666666",
            anchor="w",
        )
        help_label.pack(anchor="w")

    def activate_license(self):
        """Handle license activation"""
        license_key = self.license_entry.get().strip()

        if not license_key:
            self.activation_status_label.config(
                text="Please enter a license key", foreground="red"
            )
            return

        result = self.license_validator.validate_key(license_key)

        if result["valid"]:
            self.activation_status_label.config(
                text=result["message"], foreground="green"
            )
            self.config["license_key"] = license_key
            self.save_config()
            self.is_activated = True

            if hasattr(self, "activation_banner"):
                self.activation_banner.destroy()

            self.hide_tabs_after_activation()
        else:
            self.activation_status_label.config(
                text=result["message"], foreground="red"
            )

    def hide_tabs_after_activation(self):
        """Hide Activate and More tabs after successful activation"""
        try:
            for i in range(self.notebook.index("end")):
                tab_text = self.notebook.tab(i, "text")
                if tab_text in ["Activate", "More"]:
                    self.notebook.hide(i)

            messagebox.showinfo(
                "Success",
                "License activated successfully!\n\nActivate and More tabs have been hidden.",
            )
        except Exception as e:
            print(f"Error hiding tabs: {e}")

    def hide_tabs_after_activation_silent(self):
        """Hide Activate and More tabs silently (on startup)"""
        try:
            for i in range(self.notebook.index("end")):
                tab_text = self.notebook.tab(i, "text")
                if tab_text in ["Activate", "More"]:
                    self.notebook.hide(i)
        except Exception as e:
            print(f"Error hiding tabs: {e}")

    def setup_about_tab(self):
        canvas = tk.Canvas(self.about_tab, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            self.about_tab, orient="vertical", command=canvas.yview
        )
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        main_frame = ttk.Frame(scrollable_frame)
        main_frame.pack(fill="both", expand=True, padx=40, pady=40)

        title_label = ttk.Label(
            main_frame, text="Ha AutoClicker 2026", font=("Arial", 24, "bold")
        )
        title_label.pack(pady=(0, 5))

        version_label = ttk.Label(main_frame, text="Version 1.0.2", font=("Arial", 12))
        version_label.pack(pady=(0, 20))

        description_label = ttk.Label(
            main_frame,
            text="A lightweight Python GUI automation tool for recording\nand replaying mouse and keyboard actions.",
            font=("Arial", 11),
            justify="center",
        )
        description_label.pack(pady=(0, 30))

        separator1 = ttk.Separator(main_frame, orient="horizontal")
        separator1.pack(fill="x", pady=20)

        features_label = ttk.Label(
            main_frame, text="Features", font=("Arial", 14, "bold")
        )
        features_label.pack(pady=(0, 10))

        features_text = (
            "• Record & Replay mouse clicks, movements, and keyboard inputs\n"
            "• Create complex automation sequences\n"
            "• Loop support for repeated actions\n"
            "• Global hotkeys (F1-F5)\n"
            "• Save & Load recordings as JSON files"
        )
        features_content = ttk.Label(
            main_frame, text=features_text, font=("Arial", 10), justify="left"
        )
        features_content.pack(pady=(0, 20))

        separator2 = ttk.Separator(main_frame, orient="horizontal")
        separator2.pack(fill="x", pady=20)

        license_label = ttk.Label(
            main_frame, text="License", font=("Arial", 14, "bold")
        )
        license_label.pack(pady=(0, 10))

        license_text = (
            "Open Source - GNU General Public License v3.0\n"
            "Free to use, modify, and distribute"
        )
        license_content = ttk.Label(
            main_frame, text=license_text, font=("Arial", 10), justify="center"
        )
        license_content.pack(pady=(0, 20))

        separator3 = ttk.Separator(main_frame, orient="horizontal")
        separator3.pack(fill="x", pady=20)

        def open_website():
            import webbrowser

            webbrowser.open("https://nyxa.one/autoclicker-2026/")

        website_btn = ttk.Button(main_frame, text="Visit Website", command=open_website)
        website_btn.pack(pady=(0, 20))

        footer_label = ttk.Label(
            main_frame,
            text="© 2024 Harava - Use responsibly for legitimate automation tasks only",
            font=("Arial", 9),
            foreground="gray",
        )
        footer_label.pack(pady=(10, 0))

    def setup_recording_tab(self):
        canvas = tk.Canvas(self.recording_tab, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            self.recording_tab, orient="vertical", command=canvas.yview
        )
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        control_frame = ttk.Frame(scrollable_frame)
        control_frame.pack(pady=20)

        self.record_btn = ttk.Button(
            control_frame,
            text="Start Recording (F1)",
            command=self.start_recording,
            width=20,
        )
        self.record_btn.grid(row=0, column=0, padx=5)

        self.stop_btn_frame = tk.Frame(control_frame, highlightthickness=2)
        self.stop_btn_frame.grid(row=0, column=1, padx=5)

        self.stop_btn = tk.Button(
            self.stop_btn_frame,
            text="Stop Recording (F2)",
            command=self.stop_recording,
            width=18,
            state="disabled",
        )
        self.stop_btn.pack()

        self.play_btn = ttk.Button(
            control_frame,
            text="Play Recording (F3)",
            command=self.play_recording,
            width=20,
            state="disabled",
        )
        self.play_btn.grid(row=0, column=2, padx=5)

        self.clear_btn = ttk.Button(
            control_frame, text="Clear Events (F4)", command=self.clear_events, width=20
        )
        self.clear_btn.grid(row=1, column=0, padx=5, pady=(10, 0))

        loop_frame = ttk.Frame(control_frame)
        loop_frame.grid(row=2, column=0, columnspan=3, pady=(10, 0))

        ttk.Label(loop_frame, text="Loop Count:").pack(side="left", padx=(0, 5))

        loop_spinbox = ttk.Spinbox(
            loop_frame, from_=1, to=1000, textvariable=self.loop_count, width=10
        )
        loop_spinbox.pack(side="left", padx=5)

        self.loop_btn = ttk.Button(
            loop_frame, text="Play Loop Record", command=self.loop_recording, width=20
        )
        self.loop_btn.pack(side="left", padx=5)

        self.status_label = ttk.Label(
            scrollable_frame, text="Status: Ready", font=("Arial", 12, "bold")
        )
        self.status_label.pack(pady=10)

        events_frame = ttk.LabelFrame(scrollable_frame, text="Recorded Events")
        events_frame.pack(fill="both", expand=True, padx=20, pady=10)

        events_scrollbar = ttk.Scrollbar(events_frame)
        events_scrollbar.pack(side="right", fill="y")

        self.events_listbox = tk.Listbox(
            events_frame, yscrollcommand=events_scrollbar.set, font=("Courier", 9)
        )
        self.events_listbox.pack(fill="both", expand=True)
        events_scrollbar.config(command=self.events_listbox.yview)

        info_frame = ttk.LabelFrame(scrollable_frame, text="Global Hotkeys")
        info_frame.pack(fill="x", padx=20, pady=10)

        hotkeys_text = """
        F1: Start Recording
        F2: Stop Recording
        F3: Play Recording
        F4: Clear Events
        F5: Exit Application
        """
        ttk.Label(info_frame, text=hotkeys_text, justify="left").pack(padx=10, pady=5)

    def show_context_menu(self, event):
        """Show context menu on right-click in history tree"""
        context_menu = tk.Menu(self.root, tearoff=0)
        context_menu.add_command(
            label="Create New Recording", command=self.create_new_recording
        )
        context_menu.add_separator()
        item = self.recordings_tree.identify_row(event.y)
        if item:
            self.recordings_tree.selection_set(item)
            context_menu.add_command(
                label="Edit Recording", command=self.edit_selected_recording
            )
            context_menu.add_command(
                label="Load Recording", command=self.load_selected_recording
            )
            context_menu.add_command(
                label="Play Recording", command=self.play_selected_recording
            )
            context_menu.add_separator()
            context_menu.add_command(
                label="Duplicate Recording", command=self.duplicate_selected_recording
            )
            context_menu.add_separator()
            context_menu.add_command(
                label="Delete Recording", command=self.delete_selected_recording
            )

        context_menu.post(event.x_root, event.y_root)

    def setup_history_tab(self):
        canvas = tk.Canvas(self.history_tab, highlightthickness=0)
        scrollbar_main = ttk.Scrollbar(
            self.history_tab, orient="vertical", command=canvas.yview
        )
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar_main.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar_main.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        toolbar = ttk.Frame(scrollable_frame)
        toolbar.pack(fill="x", padx=10, pady=10)

        ttk.Button(toolbar, text="Create", command=self.create_new_recording).pack(
            side="left", padx=5
        )
        ttk.Button(toolbar, text="Refresh", command=self.refresh_recordings_list).pack(
            side="left", padx=5
        )
        ttk.Button(
            toolbar, text="Load Recording", command=self.load_selected_recording
        ).pack(side="left", padx=5)
        ttk.Button(
            toolbar, text="Play Selected", command=self.play_selected_recording
        ).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Edit", command=self.edit_selected_recording).pack(
            side="left", padx=5
        )
        ttk.Button(
            toolbar, text="Duplicate", command=self.duplicate_selected_recording
        ).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Delete", command=self.delete_selected_recording).pack(
            side="left", padx=5
        )

        list_frame = ttk.Frame(scrollable_frame)
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar_tree = ttk.Scrollbar(list_frame)
        scrollbar_tree.pack(side="right", fill="y")

        columns = ("Name", "Filename", "Date", "Events", "Duration")
        self.recordings_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            yscrollcommand=scrollbar_tree.set,
        )

        self.recordings_tree.heading("Name", text="Name")
        self.recordings_tree.heading("Filename", text="Filename")
        self.recordings_tree.heading("Date", text="Date Created")
        self.recordings_tree.heading("Events", text="Events")
        self.recordings_tree.heading("Duration", text="Duration (s)")
        self.recordings_tree.column("Name", width=200)
        self.recordings_tree.column("Filename", width=250)
        self.recordings_tree.column("Date", width=150)
        self.recordings_tree.column("Events", width=100)
        self.recordings_tree.column("Duration", width=100)
        self.recordings_tree.pack(fill="both", expand=True)
        scrollbar_tree.config(command=self.recordings_tree.yview)

        self.recordings_tree.bind(
            "<Double-1>", lambda _: self.load_selected_recording()
        )
        self.recordings_tree.bind("<Button-3>", self.show_context_menu)

    def setup_sequence_tab(self):
        """Setup the Sequence tab for creating and playing sequences of recordings"""
        main_frame = ttk.Frame(self.sequence_tab)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        title_label = ttk.Label(
            main_frame, text="Sequence Builder", font=("Arial", 14, "bold")
        )
        title_label.pack(pady=(0, 10))
        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill="both", expand=True)
        left_frame = ttk.LabelFrame(paned, text="Available Recordings")
        paned.add(left_frame, weight=1)
        available_frame = ttk.Frame(left_frame)
        available_frame.pack(fill="both", expand=True, padx=5, pady=5)

        available_scrollbar = ttk.Scrollbar(available_frame)
        available_scrollbar.pack(side="right", fill="y")

        self.available_recordings_listbox = tk.Listbox(
            available_frame,
            yscrollcommand=available_scrollbar.set,
            font=("Courier", 9),
            selectmode=tk.EXTENDED,
        )
        self.available_recordings_listbox.pack(fill="both", expand=True)
        available_scrollbar.config(command=self.available_recordings_listbox.yview)
        available_buttons = ttk.Frame(left_frame)
        available_buttons.pack(fill="x", padx=5, pady=5)

        ttk.Button(
            available_buttons, text="Refresh", command=self.refresh_available_recordings
        ).pack(side="left", padx=2)
        ttk.Button(
            available_buttons, text="Add to Sequence →", command=self.add_to_sequence
        ).pack(side="left", padx=2)

        right_frame = ttk.LabelFrame(paned, text="Current Sequence")
        paned.add(right_frame, weight=1)

        sequence_frame = ttk.Frame(right_frame)
        sequence_frame.pack(fill="both", expand=True, padx=5, pady=5)
        sequence_scrollbar = ttk.Scrollbar(sequence_frame)
        sequence_scrollbar.pack(side="right", fill="y")

        self.sequence_listbox = tk.Listbox(
            sequence_frame, yscrollcommand=sequence_scrollbar.set, font=("Courier", 9)
        )
        self.sequence_listbox.pack(fill="both", expand=True)
        sequence_scrollbar.config(command=self.sequence_listbox.yview)

        self.sequence_listbox.bind("<<ListboxSelect>>", self.on_sequence_select)

        sequence_buttons = ttk.Frame(right_frame)
        sequence_buttons.pack(fill="x", padx=5, pady=5)

        ttk.Button(
            sequence_buttons, text="Move Up", command=self.move_sequence_item_up
        ).pack(side="left", padx=2)
        ttk.Button(
            sequence_buttons, text="Move Down", command=self.move_sequence_item_down
        ).pack(side="left", padx=2)
        self.duplicate_btn = ttk.Button(
            sequence_buttons,
            text="Duplicate",
            command=self.duplicate_sequence_item,
            state="disabled",
        )
        self.duplicate_btn.pack(side="left", padx=2)
        ttk.Button(
            sequence_buttons, text="Remove", command=self.remove_from_sequence
        ).pack(side="left", padx=2)
        ttk.Button(
            sequence_buttons, text="Clear All", command=self.clear_sequence
        ).pack(side="left", padx=2)

        control_frame = ttk.LabelFrame(main_frame, text="Sequence Controls")
        control_frame.pack(fill="x", pady=(10, 0))
        control_inner = ttk.Frame(control_frame)
        control_inner.pack(padx=10, pady=10)
        name_frame = ttk.Frame(control_inner)
        name_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(name_frame, text="Sequence Name:").pack(side="left", padx=(0, 5))
        self.sequence_name_var = tk.StringVar(value="")
        self.sequence_name_entry = ttk.Entry(
            name_frame, textvariable=self.sequence_name_var, width=30
        )
        self.sequence_name_entry.pack(side="left", padx=5)
        playback_frame = ttk.Frame(control_inner)
        playback_frame.pack(fill="x")

        self.play_sequence_btn = ttk.Button(
            playback_frame, text="▶ Play Sequence", command=self.play_sequence, width=20
        )
        self.play_sequence_btn.pack(side="left", padx=5)

        ttk.Button(
            playback_frame,
            text="  Save Sequence ",
            command=self.save_sequence,
            width=20,
        ).pack(side="left", padx=5)

        ttk.Button(
            playback_frame,
            text="Load Sequence",
            command=self.load_sequence,
            width=20,
        ).pack(side="left", padx=5)

        # ttk.Button(
        #     playback_frame,
        #     text="� Delete Sequence",
        #     command=self.delete_sequence,
        #     width=20,
        # ).pack(side="left", padx=5)

        self.sequence_status_label = ttk.Label(
            control_frame, text="Ready to build sequence", font=("Arial", 10)
        )
        self.sequence_status_label.pack(pady=(0, 10))
        self.refresh_available_recordings()

    def refresh_available_recordings(self):
        """Refresh the list of available recordings"""
        self.available_recordings_listbox.delete(0, tk.END)

        if not os.path.exists(self.recordings_dir):
            return

        files = [f for f in os.listdir(self.recordings_dir) if f.endswith(".json")]
        files.sort(reverse=True)

        for filename in files:
            filepath = os.path.join(self.recordings_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)
                name = data.get("name", "")
                display = f"{name} ({filename})" if name else filename
                self.available_recordings_listbox.insert(tk.END, display)
            except:
                self.available_recordings_listbox.insert(tk.END, filename)

    def add_to_sequence(self):
        """Add selected recording(s) to the sequence"""
        selection = self.available_recordings_listbox.curselection()
        if not selection:
            messagebox.showwarning(
                "No Selection", "Please select one or more recordings to add"
            )
            return

        for idx in selection:
            item_text = self.available_recordings_listbox.get(idx)
            if "(" in item_text and item_text.endswith(")"):
                filename = item_text.split("(")[-1].rstrip(")")
            else:
                filename = item_text

            self.current_sequence.append(filename)
            self.sequence_listbox.insert(
                tk.END, f"{len(self.current_sequence)}. {item_text}"
            )

        self.sequence_status_label.config(
            text=f"Sequence has {len(self.current_sequence)} recording(s)",
            foreground="green",
        )

    def remove_from_sequence(self):
        """Remove selected item from sequence"""
        selection = self.sequence_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select an item to remove")
            return

        for idx in reversed(selection):
            del self.current_sequence[idx]

        self.refresh_sequence_display()

    def move_sequence_item_up(self):
        """Move selected sequence item up"""
        selection = self.sequence_listbox.curselection()
        if not selection or selection[0] == 0:
            return

        idx = selection[0]
        self.current_sequence[idx], self.current_sequence[idx - 1] = (
            self.current_sequence[idx - 1],
            self.current_sequence[idx],
        )

        self.refresh_sequence_display()
        self.sequence_listbox.selection_set(idx - 1)

    def move_sequence_item_down(self):
        """Move selected sequence item down"""
        selection = self.sequence_listbox.curselection()
        if not selection or selection[0] >= len(self.current_sequence) - 1:
            return

        idx = selection[0]
        self.current_sequence[idx], self.current_sequence[idx + 1] = (
            self.current_sequence[idx + 1],
            self.current_sequence[idx],
        )

        self.refresh_sequence_display()
        self.sequence_listbox.selection_set(idx + 1)

    def duplicate_sequence_item(self):
        """Duplicate selected sequence item"""
        selection = self.sequence_listbox.curselection()
        if not selection:
            return

        idx = selection[0]
        self.current_sequence.insert(idx + 1, self.current_sequence[idx])
        self.refresh_sequence_display()
        self.sequence_listbox.selection_set(idx + 1)
        self.sequence_status_label.config(
            text=f"Sequence has {len(self.current_sequence)} recording(s)",
            foreground="blue",
        )

    def on_sequence_select(self, _event):
        """Handle sequence listbox selection to enable/disable duplicate button"""
        selection = self.sequence_listbox.curselection()
        if selection:
            self.duplicate_btn.config(state="normal")
        else:
            self.duplicate_btn.config(state="disabled")

    def clear_sequence(self):
        """Clear the current sequence"""
        if not self.current_sequence:
            return

        if messagebox.askyesno("Clear Sequence", "Clear the current sequence?"):
            self.current_sequence = []
            self.refresh_sequence_display()
            self.sequence_status_label.config(
                text="Sequence cleared", foreground="orange"
            )

    def refresh_sequence_display(self):
        """Refresh the sequence listbox display"""
        self.sequence_listbox.delete(0, tk.END)

        for idx, filename in enumerate(self.current_sequence):
            filepath = os.path.join(self.recordings_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)
                name = data.get("name", "")
                display = f"{name} ({filename})" if name else filename
                self.sequence_listbox.insert(tk.END, f"{idx + 1}. {display}")
            except:
                self.sequence_listbox.insert(tk.END, f"{idx + 1}. {filename}")

        self.sequence_status_label.config(
            text=f"Sequence has {len(self.current_sequence)} recording(s)",
            foreground="blue",
        )

    def play_sequence(self):
        """Play all recordings in the sequence"""
        if not self.current_sequence:
            messagebox.showwarning(
                "Empty Sequence", "Please add recordings to the sequence first"
            )
            return

        if self.is_recording or self.is_playing:
            messagebox.showwarning(
                "Busy", "Please wait for current operation to complete"
            )
            return

        self.is_playing = True
        self.is_looping = False
        self.play_sequence_btn.config(state="disabled")
        self.record_btn.config(state="disabled")
        self.play_btn.config(state="disabled")
        self.clear_btn.config(state="disabled")
        self.loop_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

        thread = threading.Thread(target=self._play_sequence_thread)
        thread.start()

    def _play_sequence_thread(self):
        """Thread for playing sequence of recordings"""
        total = len(self.current_sequence)

        for idx, filename in enumerate(self.current_sequence):
            if not self.is_playing:
                break

            self.root.after(
                0,
                lambda i=idx, t=total, f=filename: self.sequence_status_label.config(
                    text=f"Playing {i + 1}/{t}: {f}", foreground="blue"
                ),
            )
            filepath = os.path.join(self.recordings_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)

                events = data.get("events", [])
                if not events:
                    continue
                pyautogui.PAUSE = 0
                start_time = None

                for event in events:
                    if not self.is_playing:
                        break

                    if event["type"] == "start":
                        start_time = event["timestamp"]
                        continue

                    if not start_time:
                        continue

                    if len(events) > 1:
                        sleep_time = 0.1 / self.playback_speed.get()
                        time.sleep(sleep_time)

                    if not self.is_playing:
                        break

                    if event["type"] == "click":
                        self.real_drag(event["x"], event["y"], 0.01)
                        if event["button"] == "left":
                            pyautogui.click()
                        elif event["button"] == "right":
                            pyautogui.rightClick()
                        elif event["button"] == "middle":
                            pyautogui.middleClick()

                    elif event["type"] == "drag":
                        adjusted_duration = (
                            event["duration"] / self.playback_speed.get()
                        )
                        self.real_drag(event["to_x"], event["to_y"], adjusted_duration)

                    elif event["type"] == "textpaste":
                        try:
                            import platform

                            text = event.get("text", "")
                            if text:
                                if platform.system() == "Linux":
                                    pyautogui.typewrite(text, interval=0.01)
                                else:
                                    import pyperclip

                                    pyperclip.copy(text)
                                    pyautogui.hotkey("ctrl", "v")
                                    time.sleep(0.05)
                        except Exception:
                            pass

                    elif event["type"] == "keypress":
                        try:
                            key = event["key"]
                            if isinstance(key, str):
                                key = key.replace("Key.", "")
                            modifier_keys = [
                                "shift",
                                "ctrl_l",
                                "ctrl_r",
                                "alt_l",
                                "alt_r",
                                "shift_l",
                                "shift_r",
                                "alt_gr",
                            ]
                            if key.lower() in modifier_keys:
                                continue

                            special_keys = [
                                "enter",
                                "tab",
                                "esc",
                                "escape",
                                "backspace",
                                "delete",
                                "insert",
                                "home",
                                "end",
                                "pageup",
                                "pagedown",
                                "up",
                                "down",
                                "left",
                                "right",
                                "f1",
                                "f2",
                                "f3",
                                "f4",
                                "f5",
                                "f6",
                                "f7",
                                "f8",
                                "f9",
                                "f10",
                                "f11",
                                "f12",
                                "ctrl",
                                "alt",
                                "win",
                                "command",
                                "space",
                                "capslock",
                            ]

                            import platform

                            if key == "command" and platform.system() == "Windows":
                                key = "win"
                            elif key == "win" and platform.system() == "Darwin":
                                key = "command"

                            if key.lower() in special_keys:
                                pyautogui.press(key)
                            else:
                                if platform.system() == "Linux":
                                    pyautogui.typewrite(key, interval=0.01)
                                else:
                                    import pyperclip

                                    pyperclip.copy(key)
                                    pyautogui.hotkey("ctrl", "v")
                                    time.sleep(0.01)
                        except:
                            try:
                                if platform.system() == "Linux":
                                    pyautogui.typewrite(event["key"], interval=0.01)
                                else:
                                    import pyperclip

                                    pyperclip.copy(event["key"])
                                    pyautogui.hotkey("ctrl", "v")
                                    time.sleep(0.01)
                            except:
                                pass

                if idx < total - 1 and self.is_playing:
                    time.sleep(0.5)

            except Exception as e:
                self.root.after(
                    0,
                    lambda err=str(e), f=filename: messagebox.showerror(
                        "Playback Error", f"Error playing {f}:\n{err}"
                    ),
                )

        self.root.after(0, self._sequence_playback_complete)

    def _sequence_playback_complete(self):
        """Called when sequence playback is complete"""
        self.is_playing = False
        self.play_sequence_btn.config(state="normal")
        self.record_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.play_btn.config(state="normal")
        self.clear_btn.config(state="normal")
        self.loop_btn.config(state="normal")
        self.sequence_status_label.config(
            text="Sequence playback complete", foreground="green"
        )

    def save_sequence(self):
        """Save current sequence to file"""
        if not self.current_sequence:
            messagebox.showwarning("Empty Sequence", "Cannot save an empty sequence")
            return

        sequence_name = self.sequence_name_var.get().strip()
        if not sequence_name:
            messagebox.showwarning("No Name", "Please enter a name for the sequence")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"sequence_{timestamp}.json"
        filepath = os.path.join(self.sequences_dir, filename)

        data = {
            "name": sequence_name,
            "recordings": self.current_sequence,
            "created": timestamp,
            "count": len(self.current_sequence),
        }

        try:
            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)

            messagebox.showinfo("Saved", f"Sequence saved as:\n{filename}")
            self.sequence_status_label.config(
                text=f"Sequence '{sequence_name}' saved", foreground="green"
            )
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to save sequence:\n{
        str(e)}",
            )

    def load_sequence(self):
        """Load a sequence from file"""
        if not os.path.exists(self.sequences_dir):
            messagebox.showinfo("No Sequences", "No saved sequences found")
            return

        files = [f for f in os.listdir(self.sequences_dir) if f.endswith(".json")]
        if not files:
            messagebox.showinfo("No Sequences", "No saved sequences found")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Load Sequence")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(
            dialog, text="Select a sequence to load:", font=("Arial", 12, "bold")
        ).pack(pady=10)

        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        columns = ("Name", "Filename", "Date", "Recordings")
        seq_tree = ttk.Treeview(
            list_frame, columns=columns, show="headings", yscrollcommand=scrollbar.set
        )

        seq_tree.heading("Name", text="Name")
        seq_tree.heading("Filename", text="Filename")
        seq_tree.heading("Date", text="Date Created")
        seq_tree.heading("Recordings", text="Recordings")

        seq_tree.column("Name", width=150)
        seq_tree.column("Filename", width=200)
        seq_tree.column("Date", width=120)
        seq_tree.column("Recordings", width=100)

        seq_tree.pack(fill="both", expand=True)
        scrollbar.config(command=seq_tree.yview)

        files.sort(reverse=True)
        for filename in files:
            filepath = os.path.join(self.sequences_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)

                name = data.get("name", "")
                created = data.get("created", "Unknown")
                count = data.get("count", len(data.get("recordings", [])))

                seq_tree.insert("", "end", values=(name, filename, created, count))
            except:
                pass
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)

        def load_selected():
            selection = seq_tree.selection()
            if not selection:
                messagebox.showwarning(
                    "No Selection", "Please select a sequence to load"
                )
                return

            item = seq_tree.item(selection[0])
            filename = item["values"][1]
            filepath = os.path.join(self.sequences_dir, filename)

            try:
                with open(filepath, "r") as f:
                    data = json.load(f)

                self.current_sequence = data.get("recordings", [])
                self.sequence_name_var.set(data.get("name", ""))
                self.refresh_sequence_display()

                dialog.destroy()
                messagebox.showinfo(
                    "Loaded",
                    f"Sequence loaded:\n{
        data.get(
            'name', filename)}",
                )
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load sequence:\n{str(e)}")

        def delete_selected():
            """Delete selected sequence(s) from the load dialog"""
            selection = seq_tree.selection()
            if not selection:
                messagebox.showwarning(
                    "No Selection", "Please select one or more sequences to delete"
                )
                return

            filenames = [seq_tree.item(item)["values"][1] for item in selection]

            if len(filenames) == 1:
                confirm_msg = f"Delete sequence:\n{filenames[0]}?"
            else:
                confirm_msg = f"Delete {len(filenames)} sequences?"

            if messagebox.askyesno("Confirm Delete", confirm_msg):
                deleted_count = 0
                for filename in filenames:
                    filepath = os.path.join(self.sequences_dir, filename)
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                    except:
                        pass

                for item in selection:
                    seq_tree.delete(item)

                if deleted_count > 0:
                    messagebox.showinfo(
                        "Deleted", f"{deleted_count} sequence(s) deleted"
                    )

        ttk.Button(button_frame, text="Load", command=load_selected, width=15).pack(
            side="left", padx=5
        )
        ttk.Button(button_frame, text="Delete", command=delete_selected, width=15).pack(
            side="left", padx=5
        )
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy, width=15).pack(
            side="left", padx=5
        )

    def delete_sequence(self):
        """Delete a saved sequence"""
        if not os.path.exists(self.sequences_dir):
            messagebox.showinfo("No Sequences", "No saved sequences found")
            return

        files = [f for f in os.listdir(self.sequences_dir) if f.endswith(".json")]
        if not files:
            messagebox.showinfo("No Sequences", "No saved sequences found")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Delete Sequence")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(
            dialog, text="Select sequence(s) to delete:", font=("Arial", 12, "bold")
        ).pack(pady=10)
        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        columns = ("Name", "Filename", "Date", "Recordings")
        seq_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            yscrollcommand=scrollbar.set,
            selectmode="extended",
        )

        seq_tree.heading("Name", text="Name")
        seq_tree.heading("Filename", text="Filename")
        seq_tree.heading("Date", text="Date Created")
        seq_tree.heading("Recordings", text="Recordings")

        seq_tree.column("Name", width=150)
        seq_tree.column("Filename", width=200)
        seq_tree.column("Date", width=120)
        seq_tree.column("Recordings", width=100)

        seq_tree.pack(fill="both", expand=True)
        scrollbar.config(command=seq_tree.yview)
        files.sort(reverse=True)
        for filename in files:
            filepath = os.path.join(self.sequences_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)

                name = data.get("name", "")
                created = data.get("created", "Unknown")
                count = data.get("count", len(data.get("recordings", [])))

                seq_tree.insert("", "end", values=(name, filename, created, count))
            except:
                pass

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)

        def delete_selected():
            selection = seq_tree.selection()
            if not selection:
                messagebox.showwarning(
                    "No Selection", "Please select one or more sequences to delete"
                )
                return

            filenames = [seq_tree.item(item)["values"][1] for item in selection]

            if len(filenames) == 1:
                confirm_msg = f"Delete sequence:\n{filenames[0]}?"
            else:
                confirm_msg = f"Delete {len(filenames)} sequences?"

            if messagebox.askyesno("Confirm Delete", confirm_msg):
                deleted_count = 0
                for filename in filenames:
                    filepath = os.path.join(self.sequences_dir, filename)
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                    except:
                        pass

                dialog.destroy()
                if deleted_count > 0:
                    messagebox.showinfo(
                        "Deleted", f"{deleted_count} sequence(s) deleted"
                    )

        ttk.Button(button_frame, text="Delete", command=delete_selected, width=15).pack(
            side="left", padx=5
        )
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy, width=15).pack(
            side="left", padx=5
        )

    def setup_settings_tab(self):
        canvas = tk.Canvas(self.settings_tab, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            self.settings_tab, orient="vertical", command=canvas.yview
        )
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        main_frame = ttk.Frame(scrollable_frame)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        title_label = ttk.Label(main_frame, text="Settings", font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        playback_frame = ttk.LabelFrame(main_frame, text="Playback Settings")
        playback_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(playback_frame, text="Playback Speed:").grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        self.playback_speed = tk.DoubleVar(value=1.0)
        speed_scale = ttk.Scale(
            playback_frame,
            from_=0.1,
            to=15.0,
            orient="horizontal",
            variable=self.playback_speed,
            length=300,
        )
        speed_scale.grid(row=0, column=1, padx=10, pady=10)
        self.speed_label = ttk.Label(playback_frame, text="1.0x")
        self.speed_label.grid(row=0, column=2, padx=10, pady=10)

        def update_speed_label(_=None):
            self.speed_label.config(text=f"{self.playback_speed.get():.1f}x")

        speed_scale.config(command=update_speed_label)

        recording_frame = ttk.LabelFrame(main_frame, text="Recording Settings")
        recording_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(recording_frame, text="Mouse Movement Smoothness:").grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        self.smoothness = tk.DoubleVar(value=0.2)
        smoothness_scale = ttk.Scale(
            recording_frame,
            from_=0.0,
            to=0.5,
            orient="horizontal",
            variable=self.smoothness,
            length=300,
        )
        smoothness_scale.grid(row=0, column=1, padx=10, pady=10)
        self.smoothness_label = ttk.Label(recording_frame, text="0.2")
        self.smoothness_label.grid(row=0, column=2, padx=10, pady=10)

        def update_smoothness_label(_=None):
            self.smoothness_label.config(text=f"{self.smoothness.get():.2f}")

        smoothness_scale.config(command=update_smoothness_label)

        autosave_frame = ttk.LabelFrame(main_frame, text="Auto-Save Settings")
        autosave_frame.pack(fill="x", pady=(0, 15))

        self.autosave_enabled = tk.BooleanVar(value=True)
        autosave_check = ttk.Checkbutton(
            autosave_frame,
            text="Enable auto-save after recording",
            variable=self.autosave_enabled,
        )
        autosave_check.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        dir_frame = ttk.LabelFrame(main_frame, text="Recordings Directory")
        dir_frame.pack(fill="x", pady=(0, 15))

        ttk.Label(dir_frame, text="Current directory:").grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        self.dir_label = ttk.Label(
            dir_frame, text=self.recordings_dir, foreground="blue"
        )
        self.dir_label.grid(row=0, column=1, padx=10, pady=10, sticky="w")

        ttk.Button(
            dir_frame, text="Open Folder", command=self.open_recordings_folder
        ).grid(row=1, column=0, padx=10, pady=(0, 10), sticky="w")

        hotkeys_frame = ttk.LabelFrame(main_frame, text="Global Hotkeys Reference")
        hotkeys_frame.pack(fill="x", pady=(0, 15))

        hotkeys_grid = ttk.Frame(hotkeys_frame)
        hotkeys_grid.pack(padx=10, pady=10)

        hotkeys = [
            ("F1", "Start Recording"),
            ("F2", "Stop Recording/Playback"),
            ("F3", "Play Recording"),
            ("F4", "Clear Events"),
            ("F5", "Exit Application"),
        ]

        for i, (key, desc) in enumerate(hotkeys):
            ttk.Label(hotkeys_grid, text=key, font=("Courier", 10, "bold")).grid(
                row=i, column=0, padx=10, pady=5, sticky="w"
            )
            ttk.Label(hotkeys_grid, text=desc).grid(
                row=i, column=1, padx=10, pady=5, sticky="w"
            )
        about_frame = ttk.LabelFrame(main_frame, text="About")
        about_frame.pack(fill="x", pady=(0, 15))

        about_text = (
            "Automation Recorder v1.0\n"
            "Harava\n\n"
            "Automation Recorder is an application for Windows and Linux\n"
            "that allows recording and replaying mouse and keyboard actions.\n\n"
            "License:\n"
            "This program is free software: you can redistribute it and/or modify\n"
            "it under the terms of the GNU General Public License as published by\n"
            "the Free Software Foundation, either version 3 of the License, or\n"
            "(at your option) any later version.\n\n"
            "This program is distributed in the hope that it will be useful,\n"
            "but WITHOUT ANY WARRANTY; without even the implied warranty of\n"
            "MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the\n"
            "GNU General Public License for more details.\n\n"
            "You should have received a copy of the GNU General Public License\n"
            "along with this program. If not, see <https://www.gnu.org/licenses/>."
        )

        ttk.Label(about_frame, text=about_text, justify="center").pack(padx=10, pady=10)

    def open_recordings_folder(self):
        """Open the recordings folder in file explorer"""
        import subprocess
        import platform

        folder_path = os.path.abspath(self.recordings_dir)
        if platform.system() == "Windows":
            os.startfile(folder_path)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", folder_path])
        else:
            subprocess.Popen(["xdg-open", folder_path])

    def setup_global_hotkeys(self):
        def on_press(key):
            try:
                if key == keyboard.Key.f1:
                    self.root.after(0, self.start_recording)
                elif key == keyboard.Key.f2:
                    self.root.after(0, self.stop_recording)
                elif key == keyboard.Key.f3:
                    self.root.after(0, self.play_recording)
                elif key == keyboard.Key.f4:
                    self.root.after(0, self.clear_events)
                elif key == keyboard.Key.f5:
                    self.root.after(0, self.exit_app)
            except AttributeError:
                pass

        self.global_listener = keyboard.Listener(on_press=on_press)
        self.global_listener.start()

    def start_recording(self):
        if self.is_recording or self.is_playing:
            return

        self.is_recording = True
        self.events = []
        self.last_click_event = None
        self.events_listbox.delete(0, tk.END)

        self.record_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.play_btn.config(state="disabled")
        self.clear_btn.config(state="disabled")
        self.status_label.config(text="Status: Recording...", foreground="red")

        self.start_blink_animation()

        self.mouse_listener = mouse.Listener(
            on_click=self.on_mouse_click, on_move=self.on_mouse_move
        )
        self.keyboard_listener = keyboard.Listener(on_press=self.on_key_press)

        self.mouse_listener.start()
        self.keyboard_listener.start()

        self.add_event({"type": "start", "timestamp": time.time()})

    def stop_recording(self):
        if not self.is_recording and not self.is_playing:
            return
        self.stop_blink_animation()

        if self.is_recording:
            self.is_recording = False
            if self.mouse_listener:
                self.mouse_listener.stop()
            if self.keyboard_listener:
                self.keyboard_listener.stop()

            self.auto_save_recording()
            self.status_label.config(
                text="Status: Recording stopped", foreground="green"
            )

        elif self.is_playing:
            self.is_playing = False
            self.status_label.config(
                text="Status: Playback stopped", foreground="orange"
            )

        self.record_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.play_btn.config(state="normal")
        self.clear_btn.config(state="normal")

    def on_mouse_click(self, x, y, button, pressed):
        if not self.is_recording:
            return

        if pressed:
            event = {
                "type": "click",
                "button": str(button).split(".")[1],
                "x": x,
                "y": y,
                "timestamp": time.time(),
            }

            if self.last_click_event:
                time_diff = event["timestamp"] - self.last_click_event["timestamp"]

                drag_event = {
                    "type": "drag",
                    "from_x": self.last_click_event["x"],
                    "from_y": self.last_click_event["y"],
                    "to_x": x,
                    "to_y": y,
                    "duration": time_diff,
                    "timestamp": event["timestamp"],
                }
                self.add_event(drag_event)

            self.last_click_event = event
            self.add_event(event)

    def on_mouse_move(self, x, y):
        pass

    def on_key_press(self, key):
        if not self.is_recording:
            return

        if hasattr(key, "name") and key.name in ["f1", "f2", "f3", "f4", "f5"]:
            return

        try:
            if hasattr(key, "char") and key.char is not None:
                key_char = key.char
            elif hasattr(key, "name"):
                key_char = key.name
                if key_char == "cmd":
                    key_char = "command"
                elif key_char == "cmd_r":
                    key_char = "command"
            else:
                key_char = str(key).replace("Key.", "")
        except:
            key_char = str(key).replace("Key.", "")

        event = {"type": "keypress", "key": key_char, "timestamp": time.time()}
        self.add_event(event)

    def add_event(self, event):
        self.events.append(event)

        if event["type"] == "click":
            display = f"Click [{
    event['button']}] at ({
        event['x']}, {
            event['y']})"
        elif event["type"] == "drag":
            display = f"Drag from ({
    event['from_x']}, {
        event['from_y']}) to ({
            event['to_x']}, {
                event['to_y']}) - {
                    event['duration']:.2f}s"
        elif event["type"] == "keypress":
            display = f"Key: {event['key']}"
        elif event["type"] == "start":
            display = "Recording started"
        else:
            display = str(event)

        self.events_listbox.insert(tk.END, display)
        self.events_listbox.see(tk.END)

    def auto_save_recording(self):
        if not self.events:
            return

        if not self.autosave_enabled.get():
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.json"
        filepath = os.path.join(self.recordings_dir, filename)

        data = {
            "events": self.events,
            "created": timestamp,
            "duration": (
                self.events[-1]["timestamp"] - self.events[0]["timestamp"]
                if len(self.events) > 1
                else 0
            ),
            "name": "",
        }

        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

        messagebox.showinfo("Saved", f"Recording saved as:\n{filename}")
        self.refresh_recordings_list()

    def play_recording(self):
        if self.is_recording or self.is_playing or not self.events:
            return

        self.is_playing = True
        self.is_looping = False
        self.record_btn.config(state="disabled")
        self.play_btn.config(state="disabled")
        self.clear_btn.config(state="disabled")
        self.loop_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_label.config(text="Status: Playing...", foreground="blue")
        self.start_blink_animation()
        thread = threading.Thread(target=self._playback_thread)
        thread.start()

    def loop_recording(self):
        if self.is_recording or self.is_playing or not self.events:
            return

        loop_count = self.loop_count.get()
        if loop_count < 1:
            messagebox.showwarning(
                "Invalid Loop Count", "Loop count must be at least 1"
            )
            return

        self.is_playing = True
        self.is_looping = True
        self.record_btn.config(state="disabled")
        self.play_btn.config(state="disabled")
        self.clear_btn.config(state="disabled")
        self.loop_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_label.config(
            text=f"Status: Looping ({loop_count}x)...", foreground="purple"
        )

        self.start_blink_animation()

        thread = threading.Thread(target=self._loop_playback_thread, args=(loop_count,))
        thread.start()

    def _playback_thread(self):
        pyautogui.PAUSE = 0

        start_time = None

        for event in self.events:
            if not self.is_playing:
                break

            if event["type"] == "start":
                start_time = event["timestamp"]
                continue

            if not start_time:
                continue

            if len(self.events) > 1:
                sleep_time = 0.1 / self.playback_speed.get()
                time.sleep(sleep_time)

            if not self.is_playing:
                break

            if event["type"] == "click":
                self.real_drag(event["x"], event["y"], 0.01)
                if event["button"] == "left":
                    pyautogui.click()
                elif event["button"] == "right":
                    pyautogui.rightClick()
                elif event["button"] == "middle":
                    pyautogui.middleClick()

            elif event["type"] == "drag":
                adjusted_duration = event["duration"] / self.playback_speed.get()
                self.real_drag(event["to_x"], event["to_y"], adjusted_duration)

            elif event["type"] == "textpaste":
                try:
                    import platform

                    text = event.get("text", "")
                    if text:
                        if platform.system() == "Linux":
                            pyautogui.typewrite(text, interval=0.01)
                        else:
                            import pyperclip

                            pyperclip.copy(text)
                            pyautogui.hotkey("ctrl", "v")
                            time.sleep(0.05)
                except Exception:
                    pass

            elif event["type"] == "keypress":
                try:
                    key = event["key"]
                    if isinstance(key, str):
                        key = key.replace("Key.", "")
                    modifier_keys = [
                        "shift",
                        "ctrl_l",
                        "ctrl_r",
                        "alt_l",
                        "alt_r",
                        "shift_l",
                        "shift_r",
                        "alt_gr",
                    ]
                    if key.lower() in modifier_keys:
                        continue

                    special_keys = [
                        "enter",
                        "tab",
                        "esc",
                        "escape",
                        "backspace",
                        "delete",
                        "insert",
                        "home",
                        "end",
                        "pageup",
                        "pagedown",
                        "up",
                        "down",
                        "left",
                        "right",
                        "f1",
                        "f2",
                        "f3",
                        "f4",
                        "f5",
                        "f6",
                        "f7",
                        "f8",
                        "f9",
                        "f10",
                        "f11",
                        "f12",
                        "ctrl",
                        "alt",
                        "win",
                        "command",
                        "space",
                        "capslock",
                    ]

                    import platform

                    if key == "command" and platform.system() == "Windows":
                        key = "win"
                    elif key == "win" and platform.system() == "Darwin":
                        key = "command"

                    if key.lower() in special_keys:
                        pyautogui.press(key)
                    else:
                        if platform.system() == "Linux":
                            pyautogui.typewrite(key, interval=0.01)
                        else:
                            import pyperclip

                            pyperclip.copy(key)
                            pyautogui.hotkey("ctrl", "v")
                            time.sleep(0.01)
                except:
                    try:
                        if platform.system() == "Linux":
                            pyautogui.typewrite(event["key"], interval=0.01)
                        else:
                            import pyperclip

                            pyperclip.copy(event["key"])
                            pyautogui.hotkey("ctrl", "v")
                            time.sleep(0.01)
                    except:
                        pass

        self.root.after(0, self._playback_complete)

    def _loop_playback_thread(self, loop_count):
        """Loop playback thread that runs the recording multiple times"""
        pyautogui.PAUSE = 0

        for loop_num in range(loop_count):
            if not self.is_playing:
                break

            self.root.after(
                0,
                lambda n=loop_num + 1, total=loop_count: self.status_label.config(
                    text=f"Status: Looping ({n}/{total})...", foreground="purple"
                ),
            )

            start_time = None

            for event in self.events:
                if not self.is_playing:
                    break

                if event["type"] == "start":
                    start_time = event["timestamp"]
                    continue

                if not start_time:
                    continue

                if len(self.events) > 1:
                    sleep_time = 0.1 / self.playback_speed.get()
                    time.sleep(sleep_time)
                if not self.is_playing:
                    break

                if event["type"] == "click":
                    self.real_drag(event["x"], event["y"], 0.01)
                    if event["button"] == "left":
                        pyautogui.click()
                    elif event["button"] == "right":
                        pyautogui.rightClick()
                    elif event["button"] == "middle":
                        pyautogui.middleClick()

                elif event["type"] == "drag":
                    adjusted_duration = event["duration"] / self.playback_speed.get()
                    self.real_drag(event["to_x"], event["to_y"], adjusted_duration)

                elif event["type"] == "textpaste":
                    try:
                        import platform

                        text = event.get("text", "")
                        if text:
                            if platform.system() == "Linux":
                                pyautogui.typewrite(text, interval=0.01)
                            else:
                                import pyperclip

                                pyperclip.copy(text)
                                pyautogui.hotkey("ctrl", "v")
                                time.sleep(0.05)
                    except Exception:
                        pass

                elif event["type"] == "keypress":
                    try:
                        key = event["key"]
                        if isinstance(key, str):
                            key = key.replace("Key.", "")

                        modifier_keys = [
                            "shift",
                            "ctrl_l",
                            "ctrl_r",
                            "alt_l",
                            "alt_r",
                            "shift_l",
                            "shift_r",
                            "alt_gr",
                        ]
                        if key.lower() in modifier_keys:
                            continue

                        special_keys = [
                            "enter",
                            "tab",
                            "esc",
                            "escape",
                            "backspace",
                            "delete",
                            "insert",
                            "home",
                            "end",
                            "pageup",
                            "pagedown",
                            "up",
                            "down",
                            "left",
                            "right",
                            "f1",
                            "f2",
                            "f3",
                            "f4",
                            "f5",
                            "f6",
                            "f7",
                            "f8",
                            "f9",
                            "f10",
                            "f11",
                            "f12",
                            "ctrl",
                            "alt",
                            "win",
                            "command",
                            "space",
                            "capslock",
                        ]

                        import platform

                        if key == "command" and platform.system() == "Windows":
                            key = "win"
                        elif key == "win" and platform.system() == "Darwin":
                            key = "command"

                        if key.lower() in special_keys:
                            pyautogui.press(key)
                        else:
                            if platform.system() == "Linux":
                                pyautogui.typewrite(key, interval=0.01)
                            else:
                                import pyperclip

                                pyperclip.copy(key)
                                pyautogui.hotkey("ctrl", "v")
                                time.sleep(0.01)
                    except:
                        try:
                            if platform.system() == "Linux":
                                pyautogui.typewrite(event["key"], interval=0.01)
                            else:
                                import pyperclip

                                pyperclip.copy(event["key"])
                                pyautogui.hotkey("ctrl", "v")
                                time.sleep(0.01)
                        except:
                            pass

            if not self.is_playing:
                break

        self.root.after(0, self._playback_complete)

    def _playback_complete(self):
        if self.is_playing:
            self.is_playing = False
            self.is_looping = False
            self.stop_blink_animation()
            self.record_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
            self.play_btn.config(state="normal")
            self.clear_btn.config(state="normal")
            self.loop_btn.config(state="normal")
            self.status_label.config(
                text="Status: Playback complete", foreground="green"
            )

    def real_drag(self, x2, y2, duration):
        x1, y1 = pyautogui.position()
        dist = np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        offset_range = dist * self.smoothness.get()
        ctrl1_x = x1 + (x2 - x1) * 0.33 + random.uniform(-offset_range, offset_range)
        ctrl1_y = y1 + (y2 - y1) * 0.33 + random.uniform(-offset_range, offset_range)
        ctrl2_x = x1 + (x2 - x1) * 0.66 + random.uniform(-offset_range, offset_range)
        ctrl2_y = y1 + (y2 - y1) * 0.66 + random.uniform(-offset_range, offset_range)
        steps = int(duration * 120)
        for i in range(steps + 1):
            t = i / steps if steps > 0 else 1
            t_smoothed = t * t * (3 - 2 * t)
            target_x = (
                (1 - t_smoothed) ** 3 * x1
                + 3 * (1 - t_smoothed) ** 2 * t_smoothed * ctrl1_x
                + 3 * (1 - t_smoothed) * t_smoothed**2 * ctrl2_x
                + t_smoothed**3 * x2
            )
            target_y = (
                (1 - t_smoothed) ** 3 * y1
                + 3 * (1 - t_smoothed) ** 2 * t_smoothed * ctrl1_y
                + 3 * (1 - t_smoothed) * t_smoothed**2 * ctrl2_y
                + t_smoothed**3 * y2
            )
            jitter_x = random.uniform(-0.5, 0.5)
            jitter_y = random.uniform(-0.5, 0.5)
            pyautogui.moveTo(target_x + jitter_x, target_y + jitter_y)
            if duration > 0 and steps > 0:
                time.sleep(duration / steps)

    def refresh_recordings_list(self):
        for item in self.recordings_tree.get_children():
            self.recordings_tree.delete(item)

        if not os.path.exists(self.recordings_dir):
            return

        files = [f for f in os.listdir(self.recordings_dir) if f.endswith(".json")]
        files.sort(reverse=True)

        for filename in files:
            filepath = os.path.join(self.recordings_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)

                events_count = len(data.get("events", []))
                duration = data.get("duration", 0)
                created = data.get("created", "Unknown")
                name = data.get("name", "")

                self.recordings_tree.insert(
                    "",
                    "end",
                    values=(
                        name,
                        filename,
                        created,
                        events_count,
                        f"{
        duration:.2f}",
                    ),
                )
            except:
                pass

    def load_selected_recording(self):
        selection = self.recordings_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a recording to load")
            return

        item = self.recordings_tree.item(selection[0])
        filename = item["values"][1]
        filepath = os.path.join(self.recordings_dir, filename)

        try:
            with open(filepath, "r") as f:
                data = json.load(f)

            self.events = data.get("events", [])
            self.events_listbox.delete(0, tk.END)
            for event in self.events:
                if event["type"] == "click":
                    display = f"Click [{
    event['button']}] at ({
        event['x']}, {
            event['y']})"
                elif event["type"] == "drag":
                    display = f"Drag from ({
    event['from_x']}, {
        event['from_y']}) to ({
            event['to_x']}, {
                event['to_y']}) - {
                    event['duration']:.2f}s"
                elif event["type"] == "keypress":
                    display = f"Key: {event['key']}"
                else:
                    display = str(event)

                self.events_listbox.insert(tk.END, display)

            self.play_btn.config(state="normal")
            self.status_label.config(
                text=f"Status: Loaded {filename}", foreground="green"
            )

            self.notebook.select(0)

            messagebox.showinfo("Loaded", f"Recording loaded:\n{filename}")

        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to load recording:\n{
        str(e)}",
            )

    def play_selected_recording(self):
        self.load_selected_recording()
        if self.events:
            self.play_recording()

    def delete_selected_recording(self):
        selection = self.recordings_tree.selection()
        if not selection:
            messagebox.showwarning(
                "No Selection", "Please select one or more recordings to delete"
            )
            return

        filenames = []
        for item_id in selection:
            item = self.recordings_tree.item(item_id)
            filenames.append(item["values"][1])

        if len(filenames) == 1:
            confirm_msg = f"Delete recording:\n{filenames[0]}?"
        else:
            confirm_msg = f"Delete {len(filenames)} recordings?\n\n" + "\n".join(
                f"- {name}" for name in filenames[:5]
            )
            if len(filenames) > 5:
                confirm_msg += f"\n... and {len(filenames) - 5} more"

        if messagebox.askyesno("Confirm Delete", confirm_msg):
            deleted_count = 0
            failed_count = 0
            errors = []

            for filename in filenames:
                filepath = os.path.join(self.recordings_dir, filename)
                try:
                    os.remove(filepath)
                    deleted_count += 1
                except Exception as e:
                    failed_count += 1
                    errors.append(f"{filename}: {str(e)}")
            self.refresh_recordings_list()

            if failed_count == 0:
                if deleted_count == 1:
                    messagebox.showinfo("Deleted", "Recording deleted successfully")
                else:
                    messagebox.showinfo(
                        "Deleted", f"{deleted_count} recordings deleted successfully"
                    )
            else:
                error_msg = (
                    f"Deleted: {deleted_count}\nFailed: {failed_count}\n\nErrors:\n"
                    + "\n".join(errors[:3])
                )
                if len(errors) > 3:
                    error_msg += f"\n... and {len(errors) - 3} more errors"
                messagebox.showwarning("Partial Success", error_msg)

    def duplicate_selected_recording(self):
        """Duplicate the selected recording with a new filename"""
        selection = self.recordings_tree.selection()
        if not selection:
            messagebox.showwarning(
                "No Selection", "Please select a recording to duplicate"
            )
            return

        item = self.recordings_tree.item(selection[0])
        original_filename = item["values"][1]
        original_filepath = os.path.join(self.recordings_dir, original_filename)

        try:
            with open(original_filepath, "r") as f:
                data = json.load(f)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_filename = f"recording_{timestamp}.json"
            new_filepath = os.path.join(self.recordings_dir, new_filename)

            data["created"] = timestamp
            original_name = data.get("name", "")
            if original_name:
                data["name"] = f"{original_name} (Copy)"
            else:
                data["name"] = "Copy"

            with open(new_filepath, "w") as f:
                json.dump(data, f, indent=2)

            self.refresh_recordings_list()
            messagebox.showinfo(
                "Duplicated", f"Recording duplicated successfully:\n{new_filename}"
            )

        except Exception as e:
            messagebox.showerror("Error", f"Failed to duplicate recording:\n{str(e)}")

    def create_new_recording(self):
        """Create a new empty recording"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.json"

        data = {
            "events": [{"type": "start", "timestamp": time.time()}],
            "created": timestamp,
            "duration": 0,
            "name": "New Recording",
        }

        self._open_recording_editor(filename, data, is_new=True)

    def edit_selected_recording(self):
        """Edit the selected recording in a table view or JSON editor"""
        selection = self.recordings_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a recording to edit")
            return

        item = self.recordings_tree.item(selection[0])
        filename = item["values"][1]
        filepath = os.path.join(self.recordings_dir, filename)

        try:
            with open(filepath, "r") as f:
                data = json.load(f)

            self._open_recording_editor(filename, data, is_new=False)

        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to load recording:\n{
        str(e)}",
            )

    def _open_recording_editor(self, filename, data, is_new=False):
        """Open the recording editor window"""
        filepath = os.path.join(self.recordings_dir, filename)

        editor_window = tk.Toplevel(self.root)
        editor_window.title(f"Edit Recording - {filename}")
        editor_window.geometry("1000x600")

        top_frame = ttk.Frame(editor_window)
        top_frame.pack(fill="x", padx=10, pady=10)

        instructions = ttk.Label(
            top_frame,
            text=f"Editing: {filename}",
            font=("Arial", 12, "bold"),
        )
        instructions.pack(side="left")

        name_frame = ttk.Frame(editor_window)
        name_frame.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Label(name_frame, text="Name:", font=("Arial", 10, "bold")).pack(
            side="left", padx=(0, 5)
        )

        name_var = tk.StringVar(value=data.get("name", ""))
        name_entry = ttk.Entry(name_frame, width=40, textvariable=name_var)
        name_entry.pack(side="left", padx=5)

        def save_name_only():
            try:
                data["name"] = name_var.get()
                with open(filepath, "w") as f:
                    json.dump(data, f, indent=2)
                messagebox.showinfo("Saved", "Name saved successfully!")
                self.refresh_recordings_list()
            except Exception as e:
                messagebox.showerror(
                    "Error",
                    f"Failed to save name:\n{
        str(e)}",
                )

        ttk.Button(name_frame, text="Save", command=save_name_only).pack(
            side="left", padx=5
        )

        def update_name(*_):
            data["name"] = name_var.get()

        name_var.trace_add("write", update_name)

        view_mode = tk.StringVar(value="table")

        content_frame = ttk.Frame(editor_window)
        content_frame.pack(fill="both", expand=True, padx=10, pady=10)

        table_frame = ttk.Frame(content_frame)

        table_toolbar = ttk.Frame(table_frame)
        table_toolbar.pack(fill="x", pady=(0, 10))

        ttk.Label(table_toolbar, text="Events:", font=("Arial", 10, "bold")).pack(
            side="left", padx=5
        )

        events_table_frame = ttk.Frame(table_frame)
        events_table_frame.pack(fill="both", expand=True)

        events_scrollbar = ttk.Scrollbar(events_table_frame)
        events_scrollbar.pack(side="right", fill="y")

        columns = ("Type", "Details", "Timestamp")
        events_table = ttk.Treeview(
            events_table_frame,
            columns=columns,
            show="tree headings",
            yscrollcommand=events_scrollbar.set,
            height=20,
        )

        events_table.heading("#0", text="#")
        events_table.heading("Type", text="Type")
        events_table.heading("Details", text="Details")
        events_table.heading("Timestamp", text="Timestamp")

        events_table.column("#0", width=50)
        events_table.column("Type", width=100)
        events_table.column("Details", width=600)
        events_table.column("Timestamp", width=150)

        events_table.pack(side="left", fill="both", expand=True)
        events_scrollbar.config(command=events_table.yview)

        def on_event_select(_event):
            """Enable/disable duplicate button based on selection"""
            selection = events_table.selection()
            if selection:
                duplicate_event_btn.config(state="normal")
            else:
                duplicate_event_btn.config(state="disabled")

        events_table.bind("<<TreeviewSelect>>", lambda e: on_event_select(e))

        def load_events_to_table():
            """Load events from data into table"""
            events_table.delete(*events_table.get_children())
            for idx, event in enumerate(data.get("events", [])):
                event_type = event.get("type", "unknown")

                if event_type == "click":
                    details = f"Button: {
    event.get(
        'button',
        '?')} | Position: ({
            event.get(
                'x',
                '?')}, {
                    event.get(
                        'y',
                         '?')})"
                elif event_type == "drag":
                    details = f"From: ({
    event.get(
        'from_x',
        '?')}, {
            event.get(
                'from_y',
                '?')}) → To: ({
                    event.get(
                        'to_x',
                        '?')}, {
                            event.get(
                                'to_y',
                                '?')}) | Duration: {
                                    event.get(
                                        'duration',
                                         '?')}s"
                elif event_type == "keypress":
                    details = f"Key: {event.get('key', '?')}"
                elif event_type == "textpaste":
                    text_preview = event.get("text", "")[:50]
                    if len(event.get("text", "")) > 50:
                        text_preview += "..."
                    details = f"Text: {text_preview}"
                elif event_type == "start":
                    details = "Recording started"
                else:
                    details = str(event)

                timestamp = event.get("timestamp", "N/A")
                if isinstance(timestamp, (int, float)):
                    timestamp = f"{timestamp:.3f}"

                events_table.insert(
                    "",
                    "end",
                    text=str(idx + 1),
                    values=(event_type, details, timestamp),
                )

        load_events_to_table()

        table_buttons = ttk.Frame(table_frame)
        table_buttons.pack(fill="x", pady=(10, 0))

        def delete_selected_event():
            """Delete selected event from table"""
            selection = events_table.selection()
            if not selection:
                messagebox.showwarning(
                    "No Selection", "Please select an event to delete"
                )
                return

            item = events_table.item(selection[0])
            index = int(item["text"]) - 1
            data["events"].pop(index)
            load_events_to_table()

        def move_event_up():
            """Move selected event up"""
            selection = events_table.selection()
            if not selection:
                return
            item = events_table.item(selection[0])
            index = int(item["text"]) - 1
            if index > 0:
                data["events"][index], data["events"][index - 1] = (
                    data["events"][index - 1],
                    data["events"][index],
                )
                load_events_to_table()
                for child in events_table.get_children():
                    if events_table.item(child)["text"] == str(index):
                        events_table.selection_set(child)
                        events_table.see(child)
                        break

        def move_event_down():
            """Move selected event down"""
            selection = events_table.selection()
            if not selection:
                return
            item = events_table.item(selection[0])
            index = int(item["text"]) - 1
            if index < len(data["events"]) - 1:
                data["events"][index], data["events"][index + 1] = (
                    data["events"][index + 1],
                    data["events"][index],
                )
                load_events_to_table()
                for child in events_table.get_children():
                    if events_table.item(child)["text"] == str(index + 2):
                        events_table.selection_set(child)
                        events_table.see(child)
                        break

        def duplicate_selected_event():
            """Duplicate selected event"""
            selection = events_table.selection()
            if not selection:
                return
            item = events_table.item(selection[0])
            index = int(item["text"]) - 1
            import copy

            duplicated_event = copy.deepcopy(data["events"][index])
            data["events"].insert(index + 1, duplicated_event)
            load_events_to_table()
            for child in events_table.get_children():
                if events_table.item(child)["text"] == str(index + 2):
                    events_table.selection_set(child)
                    events_table.see(child)
                    break

        def edit_event_details():
            """Edit selected event details in a popup"""
            selection = events_table.selection()
            if not selection:
                messagebox.showwarning("No Selection", "Please select an event to edit")
                return

            item = events_table.item(selection[0])
            index = int(item["text"]) - 1
            event = data["events"][index]
            event_type = event.get("type", "unknown")
            edit_dialog = tk.Toplevel(editor_window)
            edit_dialog.title(f"Edit Event #{index + 1} - {event_type}")
            edit_dialog.geometry("500x400")
            edit_dialog.transient(editor_window)
            edit_dialog.grab_set()
            ttk.Label(
                edit_dialog,
                text=f"Editing {event_type} event",
                font=("Arial", 12, "bold"),
            ).pack(pady=10)

            fields_frame = ttk.Frame(edit_dialog)
            fields_frame.pack(fill="both", expand=True, padx=20, pady=10)

            entry_widgets = {}
            if event_type == "click":
                fields = [
                    ("Button", "button", event.get("button", "")),
                    ("X Position", "x", event.get("x", "")),
                    ("Y Position", "y", event.get("y", "")),
                    ("Timestamp", "timestamp", event.get("timestamp", "")),
                ]
            elif event_type == "drag":
                fields = [
                    ("From X", "from_x", event.get("from_x", "")),
                    ("From Y", "from_y", event.get("from_y", "")),
                    ("To X", "to_x", event.get("to_x", "")),
                    ("To Y", "to_y", event.get("to_y", "")),
                    ("Duration", "duration", event.get("duration", "")),
                    ("Timestamp", "timestamp", event.get("timestamp", "")),
                ]
            elif event_type == "keypress":
                fields = [
                    ("Key", "key", event.get("key", "")),
                    ("Timestamp", "timestamp", event.get("timestamp", "")),
                ]
            elif event_type == "textpaste":
                fields = [
                    ("Text", "text", event.get("text", "")),
                    ("Timestamp", "timestamp", event.get("timestamp", "")),
                ]
            else:
                fields = [
                    (key, key, value) for key, value in event.items() if key != "type"
                ]

            for row, (label, key, value) in enumerate(fields):
                ttk.Label(fields_frame, text=f"{label}:").grid(
                    row=row, column=0, sticky="nw", pady=5, padx=5
                )

                if key == "text" and event_type == "textpaste":
                    text_widget = tk.Text(fields_frame, width=40, height=8, wrap="word")
                    text_widget.insert("1.0", str(value))
                    text_widget.grid(row=row, column=1, sticky="ew", pady=5, padx=5)
                    entry_widgets[key] = text_widget
                else:
                    entry = ttk.Entry(fields_frame, width=30)
                    entry.insert(0, str(value))
                    entry.grid(row=row, column=1, sticky="ew", pady=5, padx=5)
                    entry_widgets[key] = entry

            fields_frame.columnconfigure(1, weight=1)

            button_frame = ttk.Frame(edit_dialog)
            button_frame.pack(pady=10)

            def save_event_changes():
                try:
                    for key, widget in entry_widgets.items():
                        if isinstance(widget, tk.Text):
                            value = widget.get("1.0", tk.END).strip()
                        else:
                            value = widget.get()

                        if key in ["x", "y", "from_x", "from_y", "to_x", "to_y"]:
                            event[key] = int(value)
                        elif key in ["timestamp", "duration"]:
                            event[key] = float(value)
                        else:
                            event[key] = value

                    load_events_to_table()
                    edit_dialog.destroy()
                    save_changes()

                except ValueError as e:
                    messagebox.showerror(
                        "Invalid Value", f"Please enter valid values:\n{str(e)}"
                    )
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to update event:\n{str(e)}")

            ttk.Button(button_frame, text="� Save", command=save_event_changes).pack(
                side="left", padx=5
            )
            ttk.Button(
                button_frame, text="❌ Cancel", command=edit_dialog.destroy
            ).pack(side="left", padx=5)

        events_table.bind("<Double-1>", lambda _: edit_event_details())

        def save_changes():
            try:
                if view_mode.get() == "json":
                    if not sync_json_to_data():
                        return

                with open(filepath, "w") as f:
                    json.dump(data, f, indent=2)

                self.refresh_recordings_list()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to save:\n{str(e)}")

        def add_new_event():
            """Add a new event to the recording"""
            add_dialog = tk.Toplevel(editor_window)
            add_dialog.title("Add New Event")
            add_dialog.geometry("500x450")
            add_dialog.transient(editor_window)
            add_dialog.grab_set()

            ttk.Label(
                add_dialog, text="Select Event Type:", font=("Arial", 12, "bold")
            ).pack(pady=10)

            event_type_var = tk.StringVar(value="click")

            ttk.Radiobutton(
                add_dialog, text="Click Event", variable=event_type_var, value="click"
            ).pack(anchor="w", padx=20, pady=5)
            ttk.Radiobutton(
                add_dialog,
                text="Keypress Event",
                variable=event_type_var,
                value="keypress",
            ).pack(anchor="w", padx=20, pady=5)
            ttk.Radiobutton(
                add_dialog, text="Drag Event", variable=event_type_var, value="drag"
            ).pack(anchor="w", padx=20, pady=5)
            ttk.Radiobutton(
                add_dialog,
                text="Text Paste Event",
                variable=event_type_var,
                value="textpaste",
            ).pack(anchor="w", padx=20, pady=5)

            text_frame = ttk.LabelFrame(
                add_dialog, text="Text Paste Content (for Text Paste Event only)"
            )
            text_frame.pack(fill="both", expand=True, padx=20, pady=10)

            text_area = tk.Text(text_frame, height=8, width=50, wrap="word")
            text_area.pack(fill="both", expand=True, padx=5, pady=5)

            ttk.Label(
                text_frame,
                text="Enter the text to paste here",
                font=("Arial", 8, "italic"),
            ).pack(pady=2)

            def create_event():
                event_type = event_type_var.get()
                current_time = time.time()

                if event_type == "click":
                    new_event = {
                        "type": "click",
                        "button": "left",
                        "x": 0,
                        "y": 0,
                        "timestamp": current_time,
                    }
                elif event_type == "keypress":
                    new_event = {
                        "type": "keypress",
                        "key": "",
                        "timestamp": current_time,
                    }
                elif event_type == "drag":
                    new_event = {
                        "type": "drag",
                        "from_x": 0,
                        "from_y": 0,
                        "to_x": 0,
                        "to_y": 0,
                        "duration": 0.0,
                        "timestamp": current_time,
                    }
                elif event_type == "textpaste":
                    paste_text = text_area.get("1.0", tk.END).strip()
                    if not paste_text:
                        messagebox.showwarning(
                            "Empty Text", "Please enter some text to paste"
                        )
                        return
                    new_event = {
                        "type": "textpaste",
                        "text": paste_text,
                        "timestamp": current_time,
                    }

                data["events"].append(new_event)
                load_events_to_table()
                add_dialog.destroy()

            button_frame = ttk.Frame(add_dialog)
            button_frame.pack(pady=20)

            ttk.Button(
                button_frame, text="Create", command=create_event, width=15
            ).pack(side="left", padx=5)
            ttk.Button(
                button_frame, text="Cancel", command=add_dialog.destroy, width=15
            ).pack(side="left", padx=5)

        ttk.Button(table_buttons, text="Add New", command=add_new_event).pack(
            side="left", padx=5
        )
        ttk.Button(table_buttons, text="Edit Details", command=edit_event_details).pack(
            side="left", padx=5
        )
        duplicate_event_btn = ttk.Button(
            table_buttons,
            text="Duplicate",
            command=duplicate_selected_event,
            state="disabled",
        )
        duplicate_event_btn.pack(side="left", padx=5)
        ttk.Button(
            table_buttons, text="Delete Event", command=delete_selected_event
        ).pack(side="left", padx=5)
        ttk.Button(table_buttons, text="Move Up", command=move_event_up).pack(
            side="left", padx=5
        )
        ttk.Button(table_buttons, text="Move Down", command=move_event_down).pack(
            side="left", padx=5
        )
        ttk.Button(table_buttons, text="Save Changes", command=save_changes).pack(
            side="left", padx=5
        )
        ttk.Button(table_buttons, text="Cancel", command=editor_window.destroy).pack(
            side="left", padx=5
        )

        json_frame = ttk.Frame(content_frame)

        json_scrollbar = ttk.Scrollbar(json_frame)
        json_scrollbar.pack(side="right", fill="y")

        text_editor = tk.Text(
            json_frame,
            wrap="none",
            yscrollcommand=json_scrollbar.set,
            font=("Courier", 10),
        )
        text_editor.pack(fill="both", expand=True)
        json_scrollbar.config(command=text_editor.yview)

        def load_json_to_editor():
            """Load current data to JSON editor"""
            text_editor.delete("1.0", tk.END)
            json_text = json.dumps(data, indent=2)
            text_editor.insert("1.0", json_text)

        def sync_json_to_data():
            """Sync JSON editor back to data"""
            try:
                edited_text = text_editor.get("1.0", tk.END)
                edited_data = json.loads(edited_text)

                if "events" not in edited_data or not isinstance(
                    edited_data["events"], list
                ):
                    messagebox.showerror(
                        "Invalid JSON", "JSON must contain 'events' field as a list"
                    )
                    return False

                data.clear()
                data.update(edited_data)
                load_events_to_table()
                return True

            except json.JSONDecodeError as e:
                messagebox.showerror("JSON Error", f"Invalid JSON format:\n{str(e)}")
                return False

        def toggle_view():
            if view_mode.get() == "table":
                table_frame.pack_forget()
                load_json_to_editor()
                json_frame.pack(fill="both", expand=True)
                view_mode.set("json")
                toggle_btn.config(text="� Table View")
            else:
                if sync_json_to_data():
                    json_frame.pack_forget()
                    table_frame.pack(fill="both", expand=True)
                    view_mode.set("table")
                    toggle_btn.config(text="� JSON View")

        toggle_btn = ttk.Button(top_frame, text="JSON View", command=toggle_view)
        toggle_btn.pack(side="right", padx=5)

        table_frame.pack(fill="both", expand=True)

    def clear_events(self):
        if self.is_recording or self.is_playing:
            return

        if messagebox.askyesno("Clear Events", "Clear all recorded events?"):
            self.events = []
            self.events_listbox.delete(0, tk.END)
            self.last_click_event = None
            self.play_btn.config(state="disabled")
            self.status_label.config(text="Status: Events cleared", foreground="orange")

    def start_blink_animation(self):
        """Start blinking red border animation for stop button"""
        self.blink_state = False
        self.blink_animation()

    def blink_animation(self):
        """Toggle border color between red and darker red"""
        if not self.is_recording and not self.is_playing:
            return

        if self.blink_state:
            self.stop_btn_frame.config(highlightbackground="#ff0000")
        else:
            self.stop_btn_frame.config(highlightbackground="#cc0000")

        self.blink_state = not self.blink_state

        self.blink_job = self.root.after(500, self.blink_animation)

    def stop_blink_animation(self):
        """Stop blinking animation and reset border"""
        if self.blink_job:
            self.root.after_cancel(self.blink_job)
            self.blink_job = None

        self.stop_btn_frame.config(highlightbackground="gray")

    def on_tab_changed(self, event):
        """Handle tab change events"""
        selected_tab = event.widget.select()
        tab_text = event.widget.tab(selected_tab, "text")

        if tab_text == "More":
            import webbrowser

            webbrowser.open("https://nyxa.one/autoclicker-2026/")
        elif tab_text == "Sequence":
            self.refresh_available_recordings()

    def switch_to_next_tab(self, _):
        """Switch to the next tab when Tab key is pressed"""
        current_tab = self.notebook.index(self.notebook.select())
        total_tabs = self.notebook.index("end")
        next_tab = (current_tab + 1) % total_tabs
        self.notebook.select(next_tab)
        return "break"

    def switch_to_previous_tab(self, _):
        """Switch to the previous tab when Shift+Tab is pressed"""
        current_tab = self.notebook.index(self.notebook.select())
        total_tabs = self.notebook.index("end")
        previous_tab = (current_tab - 1) % total_tabs
        self.notebook.select(previous_tab)
        return "break"

    def exit_app(self):
        if messagebox.askyesno("Exit", "Exit the application?"):
            self.root.quit()

    def on_closing(self):
        if self.is_recording:
            self.stop_recording()
        if hasattr(self, "global_listener"):
            self.global_listener.stop()
        if self.blink_job:
            self.root.after_cancel(self.blink_job)
        self.root.destroy()


def main():
    root = tk.Tk()
    app = AutomationRecorder(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
