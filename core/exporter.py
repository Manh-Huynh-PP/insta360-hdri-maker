import cv2
import os
import imageio.v3 as iio

def save_exr_cv2(hdr_image, output_path):
    """
    Saves a 32-bit float array to an .exr file using OpenCV.
    OpenCV writes EXR easily.
    """
    print(f"Saving EXR to {output_path}...")
    try:
        # OpenCV cv2.imwrite natively supports .exr
        # Wait, the HDR image should be passed directly.
        success = cv2.imwrite(output_path, hdr_image)
        if success:
            print("EXR saved successfully!")
            return True
        else:
            print("[Error] OpenCV failed to write EXR.")
            return False
            
    except Exception as e:
        print(f"[Error] Failed to save EXR with cv2: {e}")
        return False

def save_exr_imageio(hdr_image, output_path):
    """
    Fallback method to save using imageio (freeimage).
    Sometimes OpenCV outputs weird channel orders depending on version.
    ImageIO expects RGB.
    """
    print(f"Saving EXR to {output_path} using ImageIO...")
    try:
        # Convert BGR (cv2 default) to RGB for ImageIO
        rgb_hdr = cv2.cvtColor(hdr_image, cv2.COLOR_BGR2RGB)
        
        # Write
        iio.imwrite(output_path, rgb_hdr)
        print("EXR saved successfully via ImageIO!")
        return True
    except Exception as e:
        print(f"[Error] Failed to save EXR with ImageIO: {e}")
        return False

def save_exr(hdr_image, output_path):
    """
    Wrapper function. Tries OpenCV first, falls back to ImageIO.
    """
    # Prefer imageio for standard EXR headers, OpenCV can be quirky with Blender sometimes
    if not save_exr_imageio(hdr_image, output_path):
        return save_exr_cv2(hdr_image, output_path)
    return True
