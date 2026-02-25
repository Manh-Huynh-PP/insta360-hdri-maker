import numpy as np
import cv2

def get_sun_mask(hdr_image, sun_radius_pct=0.015):
    """
    Locates the brightest pixel in the HDRI (assumed to be the sun)
    and generates a 32-bit float Gaussian mask around it for boosting.
    Handles 360-degree X-axis wrapping.
    """
    h, w = hdr_image.shape[:2]
    
    # 1. Find the brightest pixel
    # Convert to grayscale for intensity
    gray = cv2.cvtColor(hdr_image, cv2.COLOR_BGR2GRAY)
    _, _, _, max_loc = cv2.minMaxLoc(gray)
    sun_x, sun_y = max_loc
    
    # 2. Create Gaussian mask
    radius = int(w * sun_radius_pct)
    sigma = radius / 2.0
    
    # Compute the latitude of the sun position in the equirectangular map
    # Top of image = +90° (π/2), bottom = -90° (-π/2)
    lat_sun = np.pi * (0.5 - sun_y / h)
    cos_lat = max(np.cos(lat_sun), 0.01)  # Clamp to avoid division issues at poles
    
    y, x = np.ogrid[-sun_y:h-sun_y, -sun_x:w-sun_x]
    
    # X distance needs to wrap around the edges for 360 panoramas
    # The shortest distance on a cylinder:
    dist_x = np.minimum(np.abs(x), w - np.abs(x))
    
    # Equirectangular correction: at the sun's latitude, 1 pixel of longitude
    # covers cos(lat) times less angular distance than at the equator.
    # Scaling dist_x by cos(lat) makes the mask wider in pixel-space at high
    # latitudes, so when projected onto the sphere it appears circular.
    dist_x_spherical = dist_x * cos_lat
    
    # Spherically-correct distance squared
    dist_sq = dist_x_spherical**2 + y**2
    
    # Gaussian math
    mask = np.exp(-dist_sq / (2.0 * sigma**2)).astype(np.float32)
    
    # Expand to 3 channels so it can be multiplied against BGR images
    mask_3d = np.repeat(mask[:, :, np.newaxis], 3, axis=2)
    return mask_3d

def apply_sun_boost(hdr_image, boost_multiplier, sun_mask):
    """
    Boosts sun brightness using exponential scaling: boost ^ mask.
    This keeps the sun size constant regardless of multiplier —
    only the peak intensity increases, not the visible radius.
    """
    if boost_multiplier <= 1.0 or sun_mask is None:
        return hdr_image
    
    # Exponential scaling: boost_multiplier ^ mask
    # mask=1.0 (center) → full boost, mask=0.0 (far) → 1.0x (unchanged)
    # This prevents high multipliers from inflating the sun's apparent size.
    power_map = np.power(boost_multiplier, sun_mask)
    boosted_hdr = hdr_image * power_map
    return boosted_hdr.astype(np.float32)

def smooth_sky_color(hdr_image_32bit, strength=100.0):
    """
    Fixes dual-lens color and brightness variance in the sky region.
    - Uses per-row mean target: preserves vertical gradient (deep blue zenith) and saturation.
    - Ratio correction: equalizes global exposure mismatch while preserving clouds.
    - Zenith blend: fades the top 15% into pure gradient to hide ugly pole pinch seams.
    """
    if strength <= 0.0:
        return hdr_image_32bit
        
    h, w = hdr_image_32bit.shape[:2]
    
    # 1. Define blur kernel — large enough to span across the lens seam
    k_w = max(31, w // 4)
    k_h = max(31, h // 4)
    if k_w % 2 == 0: k_w += 1
    if k_h % 2 == 0: k_h += 1 
    
    # Padding: 2× kernel for 3-pass blur safety
    pad_w = k_w * 2
    pad_h = k_h * 2
    
    # 2. Additive HDR Sun Separation
    bot_y = int(h * 0.55)
    
    # Fast percentile calculation on sky region to find the cloud/sky ceiling
    sky_sample = hdr_image_32bit[:bot_y:8, ::8, :]
    p95 = np.percentile(sky_sample, 95)
    
    # Threshold separates the extreme HDR sun core from normal sky/clouds
    sun_threshold = max(p95 * 1.5, 1.0)
    
    # Base sky (capped) - contains clouds, vignetting, lens seams, dark stripes
    base_sky = np.minimum(hdr_image_32bit, sun_threshold)
    
    # Isolated HDR sun core (only values above threshold)
    sun_only = np.maximum(hdr_image_32bit - sun_threshold, 0.0)
    
    # 3. 1D Horizontal Vignette & Seam Flattening
    # The dark stripe opposite the sun is a narrow vertical vignette/stitch line.
    # A massive 2D box blur smudges over it, preserving the dark stripe in the ratio.
    # 3. Dual-Scale 2D Blur
    img_h_pad = np.pad(base_sky, ((0,0), (pad_w, pad_w), (0,0)), mode='wrap')
    img_padded = np.pad(img_h_pad, ((pad_h, pad_h), (0,0), (0,0)), mode='edge')
    
    # Large blur (w/4) to track global hemisphere exposure & massive sun glow
    b_large = cv2.blur(img_padded, (k_w, k_h))
    b_large = cv2.blur(b_large, (k_w, k_h))
    b_large = cv2.blur(b_large, (k_w, k_h))
    b_large = b_large[pad_h:-pad_h, pad_w:-pad_w]
    
    # Small blur (w/32) to deeply track narrow dark stitch lines
    k_w_sm = max(11, w // 32)
    k_h_sm = max(11, h // 32)
    if k_w_sm % 2 == 0: k_w_sm += 1
    if k_h_sm % 2 == 0: k_h_sm += 1
    
    b_small = cv2.blur(img_padded, (k_w_sm, k_h_sm))
    b_small = cv2.blur(b_small, (k_w_sm, k_h_sm))
    b_small = cv2.blur(b_small, (k_w_sm, k_h_sm))
    b_small = b_small[pad_h:-pad_h, pad_w:-pad_w]
    
    # 4. Compute true sky target (preserves natural deep blue zenith)
    # Using the 25th percentile forces the sun's massive bright glow to be pulled down
    # to match the darkest, richest, unpolluted part of the sky on that elevation!
    # A simple `mean` would be dragged up by the sun, causing the zenith to lose saturation.
    row_target = np.percentile(b_large, 25, axis=1, keepdims=True)
    
    # 5. Multiplicative Precision Lift
    # Additive lift bleeds blue sky color onto dark foreground trees.
    # Multiplicative ratio preserves the original contrast and hue of dark objects.
    
    # Small tracker strictly lifts the narrow dark stitch lines
    b_small_safe = np.maximum(b_small, 1e-6)
    ratio_small = row_target / b_small_safe
    
    # Large tracker pulls down overarching massive bright glows (sun side)
    b_large_safe = np.maximum(b_large, 1e-6)
    ratio_large = row_target / b_large_safe
    
    # Combine ratios safely to aggressively flatten both micro-seams and macro-glows
    # Clamp tightly to prevent blowing out dark trees (max lift 2.5x)
    ratio_combined = np.maximum(ratio_small, ratio_large)
    ratio_combined = np.clip(ratio_combined, 0.4, 2.5)
    
    # Reconstruct perfectly equalized base sky (clouds and trees remain structurally intact)
    perfect_base_sky = base_sky * ratio_combined
    
    # Re-add the isolated extreme HDR sun core
    corrected = perfect_base_sky + sun_only
    
    # 6. Zenith seam hiding
    pure_zenith = row_target + sun_only
    
    zenith_h = int(h * 0.15)
    zenith_mask = np.zeros((h, w, 3), dtype=np.float32)
    if zenith_h > 0:
        z_coords = np.linspace(1.0, 0.0, zenith_h)
        z_coords = 0.5 * (1 - np.cos(np.pi * z_coords))
        for c in range(3):
            zenith_mask[:zenith_h, :, c] = np.repeat(z_coords[:, np.newaxis], w, axis=1)
            
    sky_optimized = corrected * (1.0 - zenith_mask) + pure_zenith * zenith_mask
    
    # 6. Create main sky-to-horizon gradient mask 
    # Fades from 1.0 at top down to 0.0 at bot_y (55%)
    mask = np.zeros((h, w, 3), dtype=np.float32)
    bot_y = int(h * 0.55)
    
    # Falloff curve
    y_coords = np.linspace(1.0, 0.0, bot_y)
    y_coords = 0.5 * (1 - np.cos(np.pi * y_coords)) 
    
    for c in range(3):
        mask[:bot_y, :, c] = np.repeat(y_coords[:, np.newaxis], w, axis=1)
        
    # Scale by user strength slider
    opacity = min(max(strength / 100.0, 0.0), 1.0)
    mask = mask * opacity
    
    # 7. Final Blend: original → optimized (in masked sky region)
    result = hdr_image_32bit * (1.0 - mask) + sky_optimized * mask
    return result.astype(np.float32)

def adjust_exposure(hdr_image, ev_comp):
    """
    Adjusts the exposure of an HDR image (32-bit float).
    
    Args:
        hdr_image (np.array): The 32-bit linear float image.
        ev_comp (float): Exposure value compensation. 
                         0 EV = no change.
                         +1 EV = 2x brighter.
                         -1 EV = 2x darker (0.5x).
                         
    Returns:
        np.array: The adjusted 32-bit float image.
    """
    # Linear exposure adjustment is simply multiplying by 2^EV
    multiplier = 2.0 ** ev_comp
    
    # We use cv2.multiply for fast numpy operation
    # or just simple numpy multiplication 
    adjusted_hdr = hdr_image * multiplier
    
    # Optional: can add tone mapping here for preview purposes ONLY.
    # We DO NOT want to tone-map the actual output .exr because 
    # the 3D software needs the linear high dynamic range.
    
    return adjusted_hdr.astype(np.float32)

def get_preview_image(hdr_image, gamma=2.2):
    """
    Generates an 8-bit sRGB preview from a 32-bit linear HDR image.
    This is strictly for the GUI preview pane.
    """
    # Simple hard-clip and gamma correction for preview in display's sRGB profile.
    ldr = np.clip(hdr_image, 0.0, 1.0)
    ldr = np.power(ldr, 1.0 / gamma)
    
    # Convert to 8-bit
    preview_8bit = (ldr * 255.0).astype(np.uint8)
    
    return preview_8bit

_cached_remaps = {}

def generate_sphere_remap(sphere_size, hdri_w, hdri_h):
    """
    Generates x, y mapping arrays for cv2.remap to render an equirectangular image onto a sphere.
    """
    # Use cache to avoid generating mapping on every slider movement
    cache_key = (sphere_size, hdri_w, hdri_h)
    if cache_key in _cached_remaps:
        return _cached_remaps[cache_key]

    R = sphere_size / 2.0
    y, x = np.mgrid[-R:R, -R:R]
    
    nx = x / R
    ny = -y / R
    
    r_squared = nx**2 + ny**2
    mask = r_squared <= 1.0
    
    nz = np.zeros_like(nx)
    nz[mask] = np.sqrt(1.0 - r_squared[mask])
    
    # R_vec = 2 * dot(N, V) * N - V (where V is 0,0,1)
    Rx = 2.0 * nz * nx
    Ry = 2.0 * nz * ny
    Rz = 2.0 * nz * nz - 1.0
    
    theta = np.arctan2(Rx, Rz)
    phi = np.arcsin(np.clip(Ry, -1.0, 1.0))
    
    u = 0.5 + theta / (2.0 * np.pi)
    v = 0.5 - phi / np.pi
    
    # Do not clip X. We will handle seamless wrapping during remap by padding.
    map_x = (u * hdri_w).astype(np.float32)
    map_y = np.clip(v * hdri_h, 0, hdri_h - 1).astype(np.float32)
    
    map_x[~mask] = 0
    map_y[~mask] = 0
    
    _cached_remaps[cache_key] = (map_x, map_y, mask)
    return map_x, map_y, mask

def render_metal_sphere(equirectangular_img_8bit, sphere_size=300, yaw_offset_px=0):
    """
    Renders an 8-bit equirectangular image onto a perfectly reflective chrome sphere.
    yaw_offset_px allows rotating the sphere horizontally.
    """
    h, w = equirectangular_img_8bit.shape[:2]
    
    map_x, map_y, mask = generate_sphere_remap(sphere_size, w, h)
    
    # Apply yaw rotation (horizontal shift) and math wrap
    map_x_shifted = np.mod(map_x + yaw_offset_px, w)
    
    # Keep background pixels unaffected
    map_x_shifted[~mask] = 0
    
    # Pad the target image by 1 pixel on the right (wraps around perfectly)
    # This eliminates the black seam interpolation artifact!
    equi_padded = cv2.hconcat([equirectangular_img_8bit, equirectangular_img_8bit[:, 0:1]])
    
    # Remap the image onto the sphere
    sphere_img = cv2.remap(equi_padded, map_x_shifted, map_y, cv2.INTER_LINEAR)
    
    # Dark background color for regions outside the sphere (same as CTk dark theme)
    bg_color = np.array([36, 36, 36], dtype=sphere_img.dtype)
    
    mask_3d = np.repeat(mask[:, :, np.newaxis], 3, axis=2)
    final_img = np.where(mask_3d, sphere_img, bg_color)
    
    return final_img
