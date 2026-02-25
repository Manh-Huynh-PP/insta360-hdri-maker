import os
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
import numpy as np
import cv2

# Import core modules
from core.exif_reader import get_exposure_time
from core.dng_loader import load_image_linear
from core.hdri_merger import align_images, merge_to_hdr_debevec
from core.post_process import adjust_exposure, get_preview_image, render_metal_sphere, get_sun_mask, apply_sun_boost, smooth_sky_color
from core.exporter import save_exr

class AppWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configure window
        self.title("Insta360 HDR Maker (DNG to EXR)")
        
        # Auto-size window based on screen resolution
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w = min(int(screen_w * 0.85), 1600)
        win_h = min(int(screen_h * 0.85), 1000)
        x_pos = (screen_w - win_w) // 2
        y_pos = max(0, (screen_h - win_h) // 2 - 30)
        self.geometry(f"{win_w}x{win_h}+{x_pos}+{y_pos}")
        self.minsize(900, 650)
        
        # Try to load app icon if exists
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except:
                pass

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")
        
        # State variables
        self.input_folder = ""
        self.output_file = ""
        self.dng_files = []
        self.is_processing = False
        self.hdr_image_final = None # The one to save
        self.preview_hdr_small_final = None
        self.master_sun_mask = None
        self.preview_sun_mask_small = None
        self.sphere_yaw = 0
        self.drag_start_x = 0
        
        # Grid layout configuration 
        self.grid_columnconfigure(0, weight=0, minsize=400) # Left panel
        self.grid_columnconfigure(1, weight=1)              # Right panel: Preview
        self.grid_rowconfigure(0, weight=1)
        
        self.setup_ui()
        
    def setup_ui(self):
        # ================= LEFT PANEL (Controls — Scrollable) =================
        self.left_panel = ctk.CTkScrollableFrame(self, width=380)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # 1. Input section
        self.input_frame = ctk.CTkFrame(self.left_panel)
        self.input_frame.pack(pady=10, padx=10, fill="x")
        
        self.lbl_input = ctk.CTkLabel(self.input_frame, text="1. Select Input Folder (contains DNGs):")
        self.lbl_input.pack(side="top", padx=10, pady=(10, 0), anchor="w")
        
        self.btn_input = ctk.CTkButton(self.input_frame, text="Browse Folder", command=self.browse_input)
        self.btn_input.pack(side="top", padx=10, pady=5, fill="x")
        
        self.lbl_input_path = ctk.CTkLabel(self.input_frame, text="No folder selected", text_color="gray")
        self.lbl_input_path.pack(side="top", fill="x", padx=10, pady=(0, 10))
        
        # 2. Options section
        self.options_frame = ctk.CTkFrame(self.left_panel)
        self.options_frame.pack(pady=10, padx=10, fill="x")
        
        self.lbl_options = ctk.CTkLabel(self.options_frame, text="3. Merge Options:")
        self.lbl_options.pack(padx=10, pady=(10,0), anchor="w")
        
        self.switch_align = ctk.CTkSwitch(self.options_frame, text="Auto Align Images (Fix shake)")
        self.switch_align.select()
        self.switch_align.pack(padx=20, pady=10, anchor="w")
        
        self.switch_deghost = ctk.CTkSwitch(self.options_frame, text="De-ghosting (Remove motion)")
        self.switch_deghost.select()
        self.switch_deghost.pack(padx=20, pady=(0, 10), anchor="w")
        
        self.btn_process = ctk.CTkButton(self.options_frame, text="Generate HDR Preview", 
                                         height=40, font=("Arial", 14, "bold"),
                                         command=self.start_processing)
        self.btn_process.pack(padx=20, pady=15, fill="x")

        # 3. Adjustments section
        self.adjust_frame = ctk.CTkFrame(self.left_panel)
        self.adjust_frame.pack(pady=10, padx=10, fill="x")
        

        
        self.lbl_ev = ctk.CTkLabel(self.adjust_frame, text="4a. Adjust Exposure (EV):")
        self.lbl_ev.pack(padx=10, pady=(10, 0), anchor="w")
        
        self.ev_input_frame = ctk.CTkFrame(self.adjust_frame, fg_color="transparent")
        self.ev_input_frame.pack(padx=20, pady=5, fill="x")
        
        self.slider_ev = ctk.CTkSlider(self.ev_input_frame, from_=-100.0, to=100.0, command=self.on_ev_change)
        self.slider_ev.set(0.0)
        self.slider_ev.pack(side="left", fill="x", expand=True)
        self.slider_ev.configure(state="disabled")

        self.entry_ev = ctk.CTkEntry(self.ev_input_frame, width=50)
        self.entry_ev.insert(0, "+0.0")
        self.entry_ev.pack(side="right", padx=(10, 0))
        self.entry_ev.configure(state="disabled")
        self.entry_ev.bind("<Return>", self.on_ev_entry)
        self.entry_ev.bind("<FocusOut>", self.on_ev_entry)

        self.lbl_sun = ctk.CTkLabel(self.adjust_frame, text="4b. Sun Shadow Booster (1x - 1000x):")
        self.lbl_sun.pack(padx=10, pady=(10, 0), anchor="w")
        
        self.sun_input_frame = ctk.CTkFrame(self.adjust_frame, fg_color="transparent")
        self.sun_input_frame.pack(padx=20, pady=(5, 15), fill="x")
        
        self.slider_sun = ctk.CTkSlider(self.sun_input_frame, from_=1.0, to=1000.0, command=self.on_sun_change)
        self.slider_sun.set(1.0)
        self.slider_sun.pack(side="left", fill="x", expand=True)
        self.slider_sun.configure(state="disabled")

        self.entry_sun = ctk.CTkEntry(self.sun_input_frame, width=50)
        self.entry_sun.insert(0, "1.0")
        self.entry_sun.pack(side="right", padx=(10, 0))
        self.entry_sun.configure(state="disabled")
        self.entry_sun.bind("<Return>", self.on_sun_entry)
        self.entry_sun.bind("<FocusOut>", self.on_sun_entry)

        self.lbl_sky = ctk.CTkLabel(self.adjust_frame, text="4c. Sky Edge Smoother (0% - 100%):")
        self.lbl_sky.pack(padx=10, pady=(10, 0), anchor="w")
        
        self.sky_input_frame = ctk.CTkFrame(self.adjust_frame, fg_color="transparent")
        self.sky_input_frame.pack(padx=20, pady=5, fill="x")
        
        self.slider_sky = ctk.CTkSlider(self.sky_input_frame, from_=0.0, to=100.0, command=self.on_sky_change)
        self.slider_sky.set(100.0)
        self.slider_sky.pack(side="left", fill="x", expand=True)
        self.slider_sky.configure(state="disabled")

        self.entry_sky = ctk.CTkEntry(self.sky_input_frame, width=50)
        self.entry_sky.insert(0, "100.0")
        self.entry_sky.pack(side="right", padx=(10, 0))
        self.entry_sky.configure(state="disabled")
        self.entry_sky.bind("<Return>", self.on_sky_entry)
        self.entry_sky.bind("<FocusOut>", self.on_sky_entry)

        self.res_frame = ctk.CTkFrame(self.left_panel)
        self.res_frame.pack(pady=10, padx=10, fill="x")
        
        self.lbl_res = ctk.CTkLabel(self.res_frame, text="5. Output Resolutions:")
        self.lbl_res.pack(padx=10, pady=(10, 0), anchor="w")
        
        self.chk_res_vars = {
            "Original": ctk.IntVar(value=1),
            "8K (8192px)": ctk.IntVar(value=0),
            "4K (4096px)": ctk.IntVar(value=0),
            "2K (2048px)": ctk.IntVar(value=0)
        }
        
        # Grid layout for checkboxes
        chk_grid = ctk.CTkFrame(self.res_frame, fg_color="transparent")
        chk_grid.pack(padx=20, pady=10, fill="x")
        
        row, col = 0, 0
        for name, var in self.chk_res_vars.items():
            chk = ctk.CTkCheckBox(chk_grid, text=name, variable=var)
            chk.grid(row=row, column=col, padx=5, pady=5, sticky="w")
            col += 1
            if col > 1:
                col = 0
                row += 1

        # 5. Status & Output section
        self.action_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.action_frame.pack(pady=10, padx=10, fill="both", expand=True)
        
        self.progress_bar = ctk.CTkProgressBar(self.action_frame)
        self.progress_bar.pack(fill="x", pady=10)
        self.progress_bar.set(0)
        
        self.lbl_status = ctk.CTkLabel(self.action_frame, text="Ready.")
        self.lbl_status.pack()
        
        self.btn_save = ctk.CTkButton(self.action_frame, text="Save EXR File(s)", 
                                         height=50, font=("Arial", 16, "bold"),
                                         fg_color="green", hover_color="darkgreen",
                                         command=self.save_exr_file, state="disabled")
        self.btn_save.pack(side="bottom", fill="x", pady=10)

        # ================= RIGHT PANEL (Preview) =================
        self.right_panel = ctk.CTkFrame(self)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=10)
        self.right_panel.grid_rowconfigure(1, weight=1) # The image label expands
        self.right_panel.grid_columnconfigure(0, weight=1)
        
        # Preview area container
        self.preview_images_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.preview_images_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.preview_images_frame.grid_rowconfigure(0, weight=1)
        self.preview_images_frame.grid_columnconfigure(0, weight=1) # Equirectangular
        self.preview_images_frame.grid_columnconfigure(1, weight=0, minsize=350) # Sphere
        
        self.lbl_preview = ctk.CTkLabel(self.preview_images_frame, text="HDRI Preview")
        self.lbl_preview.grid(row=0, column=0, sticky="nsew", padx=5)
        
        self.lbl_sphere = ctk.CTkLabel(self.preview_images_frame, text="3D Metal Sphere\n(Drag to rotate)", cursor="hand2")
        self.lbl_sphere.grid(row=0, column=1, sticky="nsew", padx=5)
        
        # Bind mouse events for rotation
        self.lbl_sphere.bind("<Button-1>", self.on_sphere_press)
        self.lbl_sphere.bind("<B1-Motion>", self.on_sphere_drag)

    def on_ev_change(self, value):
        self.entry_ev.delete(0, 'end')
        self.entry_ev.insert(0, f"{value:+.1f}")
        if self.hdr_image_final is not None and not self.is_processing:
            self.update_preview()

    def on_sun_change(self, value):
        self.entry_sun.delete(0, 'end')
        self.entry_sun.insert(0, f"{value:.1f}")
        if self.hdr_image_final is not None and not self.is_processing:
            self.update_preview()

    def on_ev_entry(self, event=None):
        if self.hdr_image_final is None or self.is_processing: return
        try:
            val = float(self.entry_ev.get())
            val = max(-100.0, min(100.0, val)) # Clamp limits
            self.slider_ev.set(val)
            self.entry_ev.delete(0, 'end')
            self.entry_ev.insert(0, f"{val:+.1f}")
            self.update_preview()
            self.focus_set() # remove focus from entry
        except ValueError:
            self.entry_ev.delete(0, 'end')
            self.entry_ev.insert(0, f"{self.slider_ev.get():+.1f}")

    def on_sun_entry(self, event=None):
        if self.hdr_image_final is None or self.is_processing: return
        try:
            val = float(self.entry_sun.get())
            val = max(1.0, min(1000.0, val)) # Clamp limits
            self.slider_sun.set(val)
            self.entry_sun.delete(0, 'end')
            self.entry_sun.insert(0, f"{val:.1f}")
            self.update_preview()
            self.focus_set() # remove focus from entry
        except ValueError:
            self.entry_sun.delete(0, 'end')
            self.entry_sun.insert(0, f"{self.slider_sun.get():.1f}")

    def on_sky_change(self, value):
        self.entry_sky.delete(0, 'end')
        self.entry_sky.insert(0, f"{value:.1f}")
        if self.hdr_image_final is not None and not self.is_processing:
            self.update_preview()

    def on_sky_entry(self, event=None):
        if self.hdr_image_final is None or self.is_processing: return
        try:
            val = float(self.entry_sky.get())
            val = max(0.0, min(100.0, val)) # Clamp limits
            self.slider_sky.set(val)
            self.entry_sky.delete(0, 'end')
            self.entry_sky.insert(0, f"{val:.1f}")
            self.update_preview()
            self.focus_set()
        except ValueError:
            self.entry_sky.delete(0, 'end')
            self.entry_sky.insert(0, f"{self.slider_sky.get():.1f}")

    def on_sphere_press(self, event):
        self.drag_start_x = event.x

    def on_sphere_drag(self, event):
        if self.hdr_image_final is None or self.is_processing: return
        delta_x = event.x - self.drag_start_x
        self.drag_start_x = event.x
        
        # Scaling the drag speed. Since the HDRI is 2:1 width to height,
        # we map mouse movement pixels to equirectangular map pixels.
        self.sphere_yaw += delta_x * 2.0 
        
        # Trigger fast update
        self.update_preview()

    def browse_input(self):
        folder = filedialog.askdirectory(title="Select folder containing images")
        if folder:
            self.input_folder = folder
            
            valid_exts = ('.dng', '.exr', '.jpg', '.jpeg', '.png', '.tif', '.tiff')
            self.dng_files = [f for f in os.listdir(folder) if f.lower().endswith(valid_exts)]
            
            if len(self.dng_files) < 2:
                messagebox.showwarning("Warning", "Need at least 2 valid image files in the folder!")
                self.lbl_input_path.configure(text="Not enough valid images.", text_color="red")
            else:
                self.lbl_input_path.configure(text=f"Found {len(self.dng_files)} images", text_color="white")
                self.output_file = os.path.join(folder, "output_hdri.exr")

    def log(self, text, progress=None):
        self.after(0, lambda: self.lbl_status.configure(text=text))
        if progress is not None:
            self.after(0, lambda: self.progress_bar.set(progress))

    def start_processing(self):
        if self.is_processing: return
        if not self.input_folder or not self.dng_files:
            messagebox.showerror("Error", "Please select a valid input folder.")
            return

        self.is_processing = True
        self.btn_process.configure(state="disabled")
        self.btn_save.configure(state="disabled")
        self.slider_ev.configure(state="disabled")
        self.slider_sun.configure(state="disabled")
        self.entry_ev.configure(state="disabled")
        self.entry_sun.configure(state="disabled")
        self.slider_sky.configure(state="disabled")
        self.entry_sky.configure(state="disabled")
        self.progress_bar.set(0)
        
        do_align = self.switch_align.get() == 1
        do_deghost = self.switch_deghost.get() == 1
        
        thread = threading.Thread(target=self.process_hdr_thread, args=(do_align, do_deghost))
        thread.daemon = True
        thread.start()

    def process_hdr_thread(self, do_align, do_deghost):
        try:
            total_files = len(self.dng_files)
            images = []
            times = []
            
            # Read
            for i, filename in enumerate(self.dng_files):
                filepath = os.path.join(self.input_folder, filename)
                self.log(f"Reading {filename}... ({i+1}/{total_files})", (i) / (total_files * 2))
                
                expo_time = get_exposure_time(filepath)
                img = load_image_linear(filepath)
                
                if img is not None:
                    images.append(img)
                    times.append(expo_time)
            
            if len(images) < 2:
                raise ValueError("Not enough valid images loaded.")

            # Alignment
            if do_align:
                self.log("Aligning images...", 0.6)
                images = align_images(images)

            # Merge processing
            self.log("Merging HDR...", 0.7)
            self.hdr_image_final = merge_to_hdr_debevec(images, times, use_deghosting=do_deghost)

            # Create small resized versions of the 32-bit HDRs for realtime preview
            self.log("Creating realtime preview cache...", 0.9)
            img_h, img_w = self.hdr_image_final.shape[:2]
            max_size = (800, 800)
            scale = min(max_size[0]/img_w, max_size[1]/img_h)
            new_w, new_h = max(1, int(img_w * scale)), max(1, int(img_h * scale))
            
            self.preview_hdr_small_final = cv2.resize(self.hdr_image_final, (new_w, new_h), interpolation=cv2.INTER_AREA)

            self.log("Auto-detecting Sun Coordinates...", 0.92)
            self.master_sun_mask = get_sun_mask(self.hdr_image_final)
            self.preview_sun_mask_small = get_sun_mask(self.preview_hdr_small_final)

            self.log("HDR Generated. Generating Preview...", 0.95)
            self.after(0, self.update_preview)
            
            self.log("Ready for Adjustment / Save.", 1.0)
            
            self.after(0, lambda: self.btn_process.configure(state="normal", text="Re-generate HDR"))
            self.after(0, lambda: self.btn_save.configure(state="normal"))
            self.after(0, lambda: self.slider_ev.configure(state="normal"))
            self.after(0, lambda: self.slider_sun.configure(state="normal"))
            self.after(0, lambda: self.entry_ev.configure(state="normal"))
            self.after(0, lambda: self.entry_sun.configure(state="normal"))
            self.after(0, lambda: self.slider_sky.configure(state="normal"))
            self.after(0, lambda: self.entry_sky.configure(state="normal"))
            self.after(0, self._set_processing_done)

        except Exception as e:
            self.log(f"Error: {str(e)}", 0)
            self.after(0, lambda: messagebox.showerror("Error", f"An error occurred:\n{str(e)}"))
            self.after(0, lambda: self.btn_process.configure(state="normal"))
            self.after(0, self._set_processing_done)

    def _set_processing_done(self):
        self.is_processing = False

    def update_preview(self):
        if self.hdr_image_final is None or self.preview_hdr_small_final is None: return
        
        source_cache = self.preview_hdr_small_final
        
        # 1. Apply Sky Smoother Math
        sky_strength = self.slider_sky.get()
        smoothed_cache = smooth_sky_color(source_cache, sky_strength)

        # 2. Apply Sun Boost Math
        sun_mult = self.slider_sun.get()
        boosted_cache = apply_sun_boost(smoothed_cache, sun_mult, self.preview_sun_mask_small)
        
        # 3. Apply current EV compensation to the SMALL preview
        ev_comp = self.slider_ev.get()
        preview_hdr = adjust_exposure(boosted_cache, ev_comp)
        
        # Convert to 8-bit format
        preview_8bit_bgr = get_preview_image(preview_hdr)
        
        # Convert BGR to RGB for PIL
        preview_8bit_rgb = cv2.cvtColor(preview_8bit_bgr, cv2.COLOR_BGR2RGB)
        
        # Metal Sphere rendering with interactive rotation
        sphere_rgb = render_metal_sphere(preview_8bit_rgb, sphere_size=320, yaw_offset_px=int(self.sphere_yaw))
        
        # Convert to PIL then to CTkImage (Equirectangular)
        pil_img = Image.fromarray(preview_8bit_rgb)
        new_w, new_h = preview_8bit_rgb.shape[1], preview_8bit_rgb.shape[0]
        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(new_w, new_h))
        
        self.lbl_preview.configure(image=ctk_img, text="")
        self.lbl_preview.image = ctk_img
        
        # Convert to PIL then to CTkImage (Sphere)
        pil_sphere = Image.fromarray(sphere_rgb)
        sp_w, sp_h = sphere_rgb.shape[1], sphere_rgb.shape[0]
        ctk_sphere = ctk.CTkImage(light_image=pil_sphere, dark_image=pil_sphere, size=(sp_w, sp_h))
        
        self.lbl_sphere.configure(image=ctk_sphere, text="")
        self.lbl_sphere.image = ctk_sphere

    def save_exr_file(self):
        if self.hdr_image_final is None: return
        
        # The user always saves the FINAL edited version, never the pre-removal one.
        master_img = self.hdr_image_final
        
        # Check which resolutions are selected
        selected_res = [name for name, var in self.chk_res_vars.items() if var.get() == 1]
        
        if not selected_res:
            messagebox.showwarning("Warning", "Please select at least one output resolution!")
            return
        
        # Browse file
        file_path = filedialog.asksaveasfilename(
            title="Save EXR File As (Base Name)",
            defaultextension=".exr",
            filetypes=[("EXR Files", "*.exr")],
            initialfile="output_hdri.exr",
            initialdir=self.input_folder
        )
        if not file_path: return
        
        self.log(f"Saving {len(selected_res)} EXR files...", 0.1)
        self.btn_save.configure(state="disabled")
        
        # Background save
        def _save():
            try:
                # Apply Sky Smoother first
                sky_strength = self.slider_sky.get()
                smoothed_img = smooth_sky_color(master_img, sky_strength)

                # Apply Sun Boost next
                sun_mult = self.slider_sun.get()
                boosted_img = apply_sun_boost(smoothed_img, sun_mult, self.master_sun_mask)

                # Apply EV next
                ev_comp = self.slider_ev.get()
                final_hdr = adjust_exposure(boosted_img, ev_comp)
                
                base_dir = os.path.dirname(file_path)
                base_name, ext = os.path.splitext(os.path.basename(file_path))
                
                success_count = 0
                
                for i, res_name in enumerate(selected_res):
                    self.log(f"Processing ({res_name})...", 0.2 + (i/len(selected_res)*0.7))
                    
                    # Determine target width
                    target_w = None
                    suffix = ""
                    
                    if "8K" in res_name:
                        target_w = 8192
                        suffix = "_8K"
                    elif "4K" in res_name:
                        target_w = 4096
                        suffix = "_4K"
                    elif "2K" in res_name:
                        target_w = 2048
                        suffix = "_2K"
                    else:
                        target_w = None # Original
                        suffix, _ = ("_Original" if len(selected_res) > 1 else "", "")
                    
                    # Generate specific file name
                    current_out_path = os.path.join(base_dir, f"{base_name}{suffix}{ext}")
                    
                    # Resize if needed
                    save_img = final_hdr
                    if target_w is not None:
                        orig_h, int_w = final_hdr.shape[:2]
                        if int_w > target_w:
                            # Downscale
                            scale = target_w / int_w
                            target_h = max(1, int(orig_h * scale))
                            save_img = cv2.resize(final_hdr, (target_w, target_h), interpolation=cv2.INTER_AREA)
                        else:
                            # Do not upscale, just save as is
                            save_img = final_hdr
                    
                    # Save
                    if save_exr(save_img, current_out_path):
                        success_count += 1
                        
                if success_count == len(selected_res):
                    self.log("All Saved Successfully!", 1.0)
                    self.after(0, lambda: messagebox.showinfo("Success", f"{success_count} EXR files saved successfully!"))
                else:
                    self.log(f"Saved {success_count}/{len(selected_res)} files.", 1.0)
                    self.after(0, lambda: messagebox.showwarning("Warning", "Some files failed to save. Check console."))
                    
            except Exception as e:
                self.log(f"Error {e}", 0.0)
            finally:
                self.after(0, lambda: self.btn_save.configure(state="normal"))
                
        threading.Thread(target=_save, daemon=True).start()

if __name__ == "__main__":
    app = AppWindow()
    app.mainloop()
