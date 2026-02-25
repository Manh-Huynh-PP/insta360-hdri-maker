import rawpy
import numpy as np
import cv2
import os
import imageio.v3 as iio

# Enable EXR support in OpenCV
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"

def load_image_linear(file_path):
    """
    Reads an image file (DNG, EXR, JPG, PNG, TIFF) and outputs a linear RGB numpy array (float32, BGR).
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        # Handle RAW Data (DNG)
        if ext == '.dng':
            with rawpy.imread(file_path) as raw:
                rgb_16bit = raw.postprocess(
                    no_auto_bright=True,
                    gamma=(1, 1), # Pure linear
                    output_bps=16,
                    use_camera_wb=True,
                    highlight_mode=rawpy.HighlightMode.Clip, # Clip preserves cyan/blue ratios without forcing to white
                    output_color=rawpy.ColorSpace.sRGB # Linear sRGB is mathematically identical to Linear Rec 709
                )
                
                # The image is now in Linear Rec 709 space.
                rgb_float32 = rgb_16bit.astype(np.float32) / 65535.0
                
                bgr_linear = cv2.cvtColor(rgb_float32, cv2.COLOR_RGB2BGR)
                return bgr_linear
                
        # Handle OpenEXR (already HDR linear)
        elif ext == '.exr':
            try:
                # Try OpenCV first
                img = cv2.imread(file_path, cv2.IMREAD_ANYCOLOR | cv2.IMREAD_ANYDEPTH)
                if img is None:
                    raise Exception("cv2.imread returned None")
                return img.astype(np.float32)
            except Exception as e:
                # Fallback to imageio
                print(f"[Warning] OpenCV failed to load EXR, using imageio: {e}")
                img = iio.imread(file_path)
                # imageio gives RGB, convert to BGR for internal pipeline consistency
                return cv2.cvtColor(img.astype(np.float32), cv2.COLOR_RGB2BGR)
                
        # Handle standard LDR formats (JPG, PNG, TIFF)
        elif ext in ['.jpg', '.jpeg', '.png', '.tif', '.tiff']:
            img = cv2.imread(file_path, cv2.IMREAD_ANYCOLOR | cv2.IMREAD_ANYDEPTH)
            if img is None:
                raise Exception(f"Failed to read image {file_path}")
            
            # Normalize to 0-1
            if img.dtype == np.uint8:
                img_float = img.astype(np.float32) / 255.0
            elif img.dtype == np.uint16:
                img_float = img.astype(np.float32) / 65535.0
            else:
                img_float = img.astype(np.float32)
            
            # Reverse sRGB gamma to get linear light. 
            # Note: TIFF could theoretically be linear, but usually 8/16-bit images are gamma encoded (2.2)
            img_linear = np.power(np.clip(img_float, 0.0, 1.0), 2.2)
            return img_linear
            
        else:
            print(f"[Warning] Unsupported file extension: {ext}")
            return None
            
    except Exception as e:
        print(f"[Error] Failed to load {file_path}: {e}")
        return None
