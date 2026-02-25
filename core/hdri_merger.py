import cv2
import numpy as np

def align_images(images_float32):
    """
    Aligns a list of 32-bit float images using OpenCV Median Threshold Bitmap (MTB).
    Since MTB requires 8-bit images, we generate temporary 8-bit representations 
    to calculate the offset shifts, then apply the shifts to the 32-bit originals.
    """
    print("Aligning images...")
    alignMTB = cv2.createAlignMTB()
    
    # Generate 8-bit visual representations
    gray_8bit_images = []
    for img in images_float32:
        # Perceptual mapping for MTB to work best
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_gamma = np.clip(np.power(np.clip(gray, 0, None), 1.0/2.2) * 255.0, 0, 255).astype(np.uint8)
        gray_8bit_images.append(gray_gamma)

    # Calculate shifts relative to the middle exposure
    mid_idx = len(images_float32) // 2
    aligned_images = []
    
    for i in range(len(images_float32)):
        if i == mid_idx:
            aligned_images.append(images_float32[i])
            continue
            
        # Calculate x, y shifts
        shift = alignMTB.calculateShift(gray_8bit_images[mid_idx], gray_8bit_images[i])
        print(f"Aligning image {i} to ref {mid_idx}: shift x={shift[0]}, y={shift[1]}")
        
        # Apply affine transformation shift onto float32 original
        rows, cols = images_float32[i].shape[:2]
        M = np.float32([[1, 0, shift[0]], [0, 1, shift[1]]])
        
        aligned = cv2.warpAffine(images_float32[i], M, (cols, rows), 
                                 flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        aligned_images.append(aligned)
        
    return aligned_images

def merge_to_hdr_debevec(images, times, use_deghosting=True):
    """
    Merges aligned float32 images and their exposures into an HDR image.
    Uses linear combination with perceptual weights and optional de-ghosting.
    """
    print(f"Merging {len(images)} images to HDR (De-ghosting={use_deghosting})...")
    times_array = np.array(times, dtype=np.float32)
    
    hdr_image = np.zeros(images[0].shape, dtype=np.float32)
    weight_sum = np.zeros(images[0].shape, dtype=np.float32)
    
    # Reference for De-ghosting (middle exposure is usually best)
    ref_idx = len(images) // 2
    ref_img = images[ref_idx]
    ref_t = times_array[ref_idx]
    
    for i in range(len(images)):
        img = images[i]
        t = times_array[i]
        
        # 1. Calculate perceptually uniform weights using a steep Gaussian curve
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_perceptual = np.power(np.clip(gray, 0.0, 1.0), 1.0/2.2)
        
        # Gaussian weight: peaks at 0.5, falls off smoothly towards 0 and 1
        # Spread factor 4.0 makes it steep enough to reject extremes, but we do NOT hard clip anymore.
        # Hard clipping causes banding and sudden jumps in sky color. Let the math blend it smoothly.
        w = np.exp(-4.0 * np.square(gray_perceptual - 0.5))
        
        # 2. Apply De-ghosting mask if enabled
        if use_deghosting and i != ref_idx:
            # Predict what this exposure SHOULD look like linearly based on the reference
            expected_img = ref_img * (t / ref_t)
            expected_gray = np.power(np.clip(cv2.cvtColor(expected_img, cv2.COLOR_BGR2GRAY), 0.0, 1.0), 1.0/2.2)
            
            # Difference in perceptual space
            diff = np.abs(gray_perceptual - expected_gray)
            
            # Calculate the validity confidence of the reference pixel
            # If the reference pixel is overexposed or underexposed (near 0 or 1), 
            # its prediction is unreliable. We shouldn't penalize the current image's highlights/shadows!
            ref_gray = cv2.cvtColor(ref_img, cv2.COLOR_BGR2GRAY)
            ref_gray_perceptual = np.power(np.clip(ref_gray, 0.0, 1.0), 1.0/2.2)
            w_ref = np.clip(1.0 - 2.0 * np.abs(ref_gray_perceptual - 0.5), 0.0, 1.0)
            
            # Modulate diff by reference confidence
            reliable_diff = diff * w_ref
            
            # If difference is high AND reference is confident, penalize weight (it's a moving ghost)
            ghost_mask = np.clip(1.0 - (reliable_diff * 6.0), 0.0, 1.0) 
            w *= ghost_mask
        
        w_3ch = np.repeat(w[:, :, np.newaxis], 3, axis=2)
        
        # Accumulate relative linear irradiance (normalized to reference exposure)
        relative_irradiance = img * (ref_t / t)
        hdr_image += relative_irradiance * w_3ch
        weight_sum += w_3ch

    # Resolve
    weight_sum[weight_sum == 0] = 1.0
    hdr_image /= weight_sum
    
    return hdr_image
