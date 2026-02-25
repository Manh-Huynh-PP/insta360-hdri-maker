import exifread
import os

def get_exposure_time(file_path):
    """
    Reads the exposure time from an image file's EXIF data using exifread.
    Supports DNG, JPG, TIFF. Handled gracefully for unsupported formats.
    
    Returns:
        float: Exposure time in seconds.
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext in ['.exr', '.png']:
        return 1.0 # Standard fallback for formats without traditional EXIF

    try:
        with open(file_path, 'rb') as f:
            tags = exifread.process_file(f, details=False)
            
            # Key for exposure time
            expo_key = 'EXIF ExposureTime'
            
            if expo_key in tags:
                # The value might be a fraction like 1/60 or a decimal like 0.016
                val = tags[expo_key].values[0]
                
                # If it's a Ratio object (from exifread), compute its float value
                if hasattr(val, 'num') and hasattr(val, 'den'):
                    if val.den == 0:
                        print(f"[Warning] Found zero denominator in exposure time for {file_path}")
                        return 1.0
                    return float(val.num) / float(val.den)
                else:
                    return float(val)
            else:
                print(f"[Warning] EXIF ExposureTime not found in {file_path}. Defaulting to 1.0s.")
                return 1.0
    except Exception as e:
        print(f"[Error] Failed to read EXIF from {file_path}: {e}")
        return 1.0

def test():
    # Helper to test the function manually if script is run directly
    print("Core Exif Reader initialized.")

if __name__ == "__main__":
    test()
