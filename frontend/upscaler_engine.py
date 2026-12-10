import os
import sys
import ctypes
import time
import numpy as np
import cv2

# Ensure OpenMP runtime DLL directory is added for Windows
bin_dir = r"C:\Users\Mandar\.gemini\antigravity\scratch\tools\mingw64\bin"
if os.path.exists(bin_dir):
    try:
        os.add_dll_directory(bin_dir)
    except Exception:
        pass

dll_candidates = [
    r"C:\Users\Mandar\.gemini\antigravity-ide\scratch\adaptive-video-upscaling\backend\bin\adaptive_core_v3.dll",
    r"C:\Users\Mandar\.gemini\antigravity-ide\scratch\adaptive-video-upscaling\backend\bin\adaptive_core_v2.dll",
    r"C:\Users\Mandar\.gemini\antigravity-ide\scratch\adaptive-video-upscaling\backend\bin\adaptive_core.dll",
    r"C:\Users\Mandar\.gemini\antigravity\scratch\adaptive_core.dll"
]
dll_path = next((p for p in dll_candidates if os.path.exists(p)), dll_candidates[0])

def resolve_target_dimensions(src_w, src_h, scale_setting):
    """
    Intelligently resolves target (width, height) based on target resolution:
    - 1080p: Full HD. 16:9 -> 1920x1080, otherwise preserves aspect ratio at h=1080.
    - 720p: HD. 16:9 -> 1280x720, otherwise preserves aspect ratio at h=720.
    - 4k: Ultra HD. 16:9 -> 3840x2160, otherwise preserves aspect ratio at h=2160.
    - 4.0: 4x linear scale.
    - 2.0: 2x linear scale.
    Guarantees even width and height for video codec compliance.
    """
    if src_w <= 0 or src_h <= 0:
        return 1920, 1080

    scale_str = str(scale_setting).lower().strip()
    aspect = float(src_w) / float(src_h)

    if "4k" in scale_str or "2160" in scale_str or "uhd" in scale_str:
        target_h = 2160
        target_w = 3840 if 1.6 <= aspect <= 1.9 else int(round(src_w * (target_h / float(src_h))))
    elif "1080" in scale_str or "fhd" in scale_str:
        target_h = 1080
        target_w = 1920 if 1.6 <= aspect <= 1.9 else int(round(src_w * (target_h / float(src_h))))
    elif "720" in scale_str or "hd" in scale_str:
        target_h = 720
        target_w = 1280 if 1.6 <= aspect <= 1.9 else int(round(src_w * (target_h / float(src_h))))
    else:
        try:
            factor = float(scale_str.replace("x", ""))
            target_w = int(round(src_w * factor))
            target_h = int(round(src_h * factor))
        except Exception:
            target_h = 1080
            target_w = 1920 if 1.6 <= aspect <= 1.9 else int(round(src_w * (target_h / float(src_h))))

    if target_w % 2 != 0:
        target_w += 1
    if target_h % 2 != 0:
        target_h += 1

    target_w = max(target_w, src_w)
    target_h = max(target_h, src_h)
    return target_w, target_h

class NativeUpscaler:
    def __init__(self):
        self.lib = None
        for cand in dll_candidates:
            if os.path.exists(cand):
                try:
                    self.lib = ctypes.CDLL(cand)
                    print(f"Loaded Native C++ Engine: {cand}")
                    break
                except Exception:
                    continue

        if self.lib is not None:
            try:
                self.lib.upscale_frame_cpp.argtypes = [
                    ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                    ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int
                ]
                self.lib.upscale_frame_cpp.restype = ctypes.c_double

                if hasattr(self.lib, 'upscale_and_enhance_cpp'):
                    self.lib.upscale_and_enhance_cpp.argtypes = [
                        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                        ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                        ctypes.c_float
                    ]
                    self.lib.upscale_and_enhance_cpp.restype = ctypes.c_double
                else:
                    self.lib.upscale_and_enhance_cpp = None
            except Exception as e:
                print(f"Error binding native DLL functions: {e}")
                self.lib = None

        if self.lib is None:
            print("Native C++ DLL inactive. Utilizing multi-threaded fallback engine.")

        self.method_map = {'NEAREST': 0, 'BILINEAR': 1, 'BICUBIC': 2}
        self.policy_map = {'SERIAL': 0, 'OPENMP_STATIC': 1, 'OPENMP_DYNAMIC': 2, 'OPENMP_GUIDED': 3}
        self._clahe_cache = {}

    def _get_clahe(self, clip_limit, tile_grid=(8, 8)):
        key = (round(float(clip_limit), 2), tile_grid)
        clahe = self._clahe_cache.get(key)
        if clahe is None:
            clahe = cv2.createCLAHE(clipLimit=key[0], tileGridSize=tile_grid)
            self._clahe_cache[key] = clahe
        return clahe

    def upscale(self, src_img, scale_factor="1080p", method="BICUBIC", policy="OPENMP_STATIC",
                num_threads=8, chunk_size=16, workload_multiplier=1, enhancement=3.5,
                fast_live=False):
        if src_img is None or src_img.size == 0:
            raise ValueError('Input frame is empty')

        src_h, src_w = src_img.shape[:2]
        channels = 3 if len(src_img.shape) == 3 else 1

        dst_w, dst_h = resolve_target_dimensions(src_w, src_h, scale_factor)

        # Stage 1: Compression artifact suppression for low-res offline/photo inputs
        # Skipped in fast_live mode to avoid webcam smearing and extra latency
        if not fast_live and src_h <= 480 and channels == 3:
            pre_input = cv2.bilateralFilter(src_img, d=3, sigmaColor=15, sigmaSpace=15)
        else:
            pre_input = src_img

        t0 = time.perf_counter()
        try:
            strength = float(enhancement)
        except Exception:
            strength = 3.5

        if self.lib is not None:
            if not pre_input.flags['C_CONTIGUOUS']:
                pre_input = np.ascontiguousarray(pre_input)

            dst_shape = (dst_h, dst_w, channels) if channels == 3 else (dst_h, dst_w)
            dst_img = np.zeros(dst_shape, dtype=np.uint8)

            m_code = self.method_map.get(str(method).upper(), 2)
            p_code = self.policy_map.get(str(policy).upper(), 1)

            multiplier = max(1, int(workload_multiplier))
            total_latency = 0.0

            for _ in range(multiplier):
                if strength > 0.0 and self.lib.upscale_and_enhance_cpp is not None:
                    lat = self.lib.upscale_and_enhance_cpp(
                        pre_input.ctypes.data, src_w, src_h, channels,
                        dst_img.ctypes.data, dst_w, dst_h,
                        m_code, p_code, int(num_threads), int(chunk_size),
                        ctypes.c_float(strength)
                    )
                else:
                    lat = self.lib.upscale_frame_cpp(
                        pre_input.ctypes.data, src_w, src_h, channels,
                        dst_img.ctypes.data, dst_w, dst_h,
                        m_code, p_code, int(num_threads), int(chunk_size)
                    )
                total_latency += lat
        else:
            cv2.setNumThreads(int(num_threads))
            m_upper = str(method).upper()
            if m_upper == 'NEAREST':
                interp = cv2.INTER_NEAREST
            elif m_upper == 'BILINEAR':
                interp = cv2.INTER_LINEAR
            else:
                interp = cv2.INTER_CUBIC if (fast_live or dst_h <= src_h * 2) else cv2.INTER_LANCZOS4

            dst_img = cv2.resize(pre_input, (dst_w, dst_h), interpolation=interp)
            total_latency = (time.perf_counter() - t0) * 1000.0

        # Stage 2: Balanced Visual Restoration Pipeline
        # Uses signed unsharp masking (preserving both dark and light edges) and gentle luminance CLAHE
        if strength > 0.0 and channels == 3:
            try:
                norm_s = min(10.0, max(0.0, strength)) / 10.0  # 0.0 .. 1.0
                ycrcb = cv2.cvtColor(dst_img, cv2.COLOR_BGR2YCrCb)
                y, cr, cb = cv2.split(ycrcb)

                # 1. Gentle local contrast on luminance, blended with original Y to prevent over-contrast
                clip = 1.1 + 1.1 * norm_s  # 1.1 .. 2.2 (natural range)
                clahe = self._get_clahe(clip, tile_grid=(8, 8))
                y_clahe = clahe.apply(y)
                clahe_blend = 0.25 + 0.30 * norm_s  # 0.25 .. 0.55
                y_base = cv2.addWeighted(y_clahe, clahe_blend, y, 1.0 - clahe_blend, 0)

                # 2. Signed unsharp masking in float32 (avoids uint8 underflow that clips dark edges)
                y_f = y_base.astype(np.float32)
                if fast_live:
                    blur_f = cv2.GaussianBlur(y_f, (0, 0), sigmaX=1.0)
                    gain = 0.25 + 0.65 * norm_s  # 0.25 .. 0.90
                    y_sharp = y_f + gain * (y_f - blur_f)
                else:
                    fine_blur = cv2.GaussianBlur(y_f, (0, 0), sigmaX=0.8)
                    med_blur = cv2.GaussianBlur(y_f, (0, 0), sigmaX=1.8)
                    fine_gain = 0.25 + 0.75 * norm_s
                    med_gain = 0.10 + 0.35 * norm_s
                    y_sharp = y_f + fine_gain * (y_f - fine_blur) + med_gain * (y_f - med_blur)

                y_final = np.clip(y_sharp, 0, 255).astype(np.uint8)
                dst_img = cv2.cvtColor(cv2.merge([y_final, cr, cb]), cv2.COLOR_YCrCb2BGR)

                # 3. Subtle vibrance only for offline/photo high strength (skip in fast_live to save latency)
                if not fast_live and strength >= 4.0:
                    hsv = cv2.cvtColor(dst_img, cv2.COLOR_BGR2HSV)
                    h_ch, s_ch, v_ch = cv2.split(hsv)
                    s_gain = 1.0 + 0.08 * norm_s
                    s_ch = np.clip(s_ch.astype(np.float32) * s_gain, 0, 255).astype(np.uint8)
                    dst_img = cv2.cvtColor(cv2.merge([h_ch, s_ch, v_ch]), cv2.COLOR_HSV2BGR)
            except Exception:
                pass

        final_lat = max(total_latency, (time.perf_counter() - t0) * 1000.0)
        return dst_img, final_lat
