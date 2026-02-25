# Insta360 HDR Maker

A Python application with a graphical user interface to merge Insta360 DNG raw images into 32-bit EXR High Dynamic Range (HDR) panoramas. It includes features like auto-alignment, de-ghosting, exposure adjustment, sky smoothing, and an interactive 3D metal sphere preview.

## Features

- **DNG to EXR HDR Merging**: Load multiple DNG exposures and merge them into a single 32-bit EXR file using the Debevec algorithm.
- **Auto-Alignment**: Automatically align images to compensate for slight camera movement between shots.
- **De-ghosting**: Remove motion artifacts (ghosts) from moving subjects in the scene.
- **Interactive Preview**: Real-time 3D metal sphere rendering to preview the HDR lighting environment interactively.
- **Exposure & Sky Adjustments**: Tweak EV values, boost sun shadows, and apply smooth gradients to the sky zenith to fix color patchiness.
- **Multi-Resolution Export**: Export the final EXR panorama in Original, 8K, 4K, or 2K resolutions.
- **User-Friendly GUI**: Clean and modern dark-mode interface built with CustomTkinter.

## Requirements

- Python 3.8+
- Requirements listed in `requirements.txt`

## Installation

1. Clone or download this repository.
2. Install the required Python packages:

```bash
pip install -r requirements.txt
```

## Usage

### Running the App from Source

To launch the application from the source code, run the `main.py` script:

```bash
python main.py
```

### Working with the App

1. Click **Browse Folder** and select a folder containing your sequence of DNG files from an Insta360 camera (e.g., typically 3 to 9 bracketed exposures).
2. Choose your **Merge Options**: Auto Align and De-ghosting are recommended.
3. Click **Generate HDR Preview**.
4. Once processed, you can adjust exposure (EV), sun shadow booster, and the sky edge smoother using the sliders or direct text input on the left panel.
5. You can pan the 3D spherical preview by clicking and dragging on it.
6. Select your desired output resolution(s) and click **Save EXR File(s)** to export the final HDRI.

### Building an Executable

If you wish to compile the script into a standalone executable (.exe), PyInstaller specifications are provided. Depending on the version you wish to build, run:

```bash
pyinstaller Insta360_HDR_Maker.spec
```
or 
```bash
pyinstaller Insta360_HDR_Maker_v19.spec
```

The resulting executable will be located in the `dist/` folder.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
