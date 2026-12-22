"""🧠 2.23 neural engine, part 1: LivePortrait (MIT, ONNX) on CPU renders the face with new lips and lids.
Neural lip sync on CPU: LivePortrait (ONNX) renders the mouth; a small model learned from data says what the lips
should do for each sound. audio -> (agent's own Mapper) mouth shape D -> (learned ridge) LivePortrait lip keypoints."""
import os, cv2, numpy as np, onnxruntime as ort
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
LP = os.environ.get("NL_DIR", os.path.expanduser("~/lipsync/lp")).rstrip("/") + "/"
FL = os.environ.get("NL_FL", LP + "face_landmarker.task")
so = ort.SessionOptions(); so.intra_op_num_threads = int(os.environ.get("NL_THREADS", os.cpu_count() or 2)); so.log_severity_level = 3
S = {n: ort.InferenceSession(LP + f"live_portrait_{n}.onnx", so, providers=["CPUExecutionProvider"])
     for n in ("feature_extractor", "motion_extractor", "stitcher", "generator")}
FFHQ = np.array([[0.37691676, 0.46864664], [0.62285697, 0.46912813], [0.50123859, 0.61331904], [0.39308822, 0.72541100], [0.61150205, 0.72490465]])
CROP = 512; LIP = [6, 12, 14, 17, 19, 20]
EYE_L = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]; EYE_R = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]

def landmarks(video):
    cap = cv2.VideoCapture(video); fps = cap.get(5) or 25; W, H = cap.get(3), cap.get(4)
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=FL), num_faces=1, running_mode=vision.RunningMode.VIDEO))
    out, k = [], 0
    while True:
        ok, f = cap.read()
        if not ok: break
        r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(f, cv2.COLOR_BGR2RGB)), int(k * 1000 / fps))
        out.append(np.array([[p.x * W, p.y * H] for p in r.face_landmarks[0]], np.float32) if r.face_landmarks else np.full((478, 2), np.nan, np.float32))
        k += 1
    lm.close()
    return np.array(out)

def landmarks_img(img):
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=FL), num_faces=1))
    r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB))); lm.close()
    H, W = img.shape[:2]
    return np.array([[p.x * W, p.y * H] for p in r.face_landmarks[0]], np.float32) if r.face_landmarks else None

def crop(img, l):
    f5 = np.array([l[EYE_L].mean(0), l[EYE_R].mean(0), l[1], l[61], l[291]]); f5 = (f5 - f5[2]) * 1.5 + f5[2]
    Af = cv2.estimateAffinePartial2D(f5, FFHQ * CROP, method=cv2.RANSAC, ransacReprojThreshold=100)[0]
    return cv2.warpAffine(img, Af, (CROP, CROP), borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_AREA), Af

def prep(c):
    x = cv2.resize(c, (256, 256), interpolation=cv2.INTER_AREA)[:, :, ::-1] / 255.0
    return np.expand_dims(x.transpose(2, 0, 1), 0).astype(np.float32)

def motion(c):
    return S["motion_extractor"].run(None, {"input": prep(c)})

def smooth_lm(lm):
    from scipy.ndimage import gaussian_filter1d as g1
    ok = ~np.isnan(lm[:, 0, 0]); idx = np.arange(len(lm))
    for j in range(lm.shape[1]):
        for c in range(2): lm[:, j, c] = np.interp(idx, idx[ok], lm[ok, j, c])
    return g1(lm, 1.0, axis=0, mode="nearest")

from scipy.spatial.transform import Rotation
BM = np.zeros((CROP, CROP), np.float32); _p = int(CROP * 0.06); BM[_p:-_p, _p:-_p] = 1.0; BM = cv2.GaussianBlur(BM, (0, 0), CROP * 0.05)

def render_frame(img, l, lip=None, lip_w=1.0):
    """lip: (6,3) absolute LivePortrait expression for the lip keypoints, or None to keep the frame's own."""
    c, Af = crop(img, l); x = prep(c)
    fv = S["feature_extractor"].run(None, {"input": x})[0]
    p, y, r, s, t, e, kp = S["motion_extractor"].run(None, {"input": x})
    R = Rotation.from_euler("xyz", [float(np.ravel(p)[0]), float(np.ravel(y)[0]), float(np.ravel(r)[0])], degrees=True).as_matrix().astype(np.float32)
    en = e.copy()
    if lip is not None:
        en[0, LIP] = (1 - lip_w) * e[0, LIP] + lip_w * lip
    xt = s * (kp @ R.T + e) + t; xs = s * (kp @ R.T + en) + t
    xs = S["stitcher"].run(None, {"source": xs.astype(np.float32), "target": xt.astype(np.float32)})[0]
    g = S["generator"].run(None, {"feature_volume": fv, "source": xs.astype(np.float32), "target": xt.astype(np.float32)})[0][0]
    g = (g.transpose(1, 2, 0).clip(0, 1) * 255)[:, :, ::-1].astype(np.float32)
    Ai = cv2.invertAffineTransform(Af); H, W = img.shape[:2]
    back = cv2.warpAffine(g, Ai, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); fm = cv2.warpAffine(BM, Ai, (W, H))
    sel = fm > 0.5
    gl = cv2.cvtColor(np.clip(back, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32); sl = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    for ch in range(3):
        gm, gs = gl[..., ch][sel].mean(), gl[..., ch][sel].std() + 1e-6; sm, ss = sl[..., ch][sel].mean(), sl[..., ch][sel].std()
        gl[..., ch] = (gl[..., ch] - gm) * (ss / gs) + sm
    back = cv2.cvtColor(np.clip(gl, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    return np.clip(img.astype(np.float32) * (1 - fm[..., None]) + back * fm[..., None], 0, 255).astype(np.uint8), e[0, LIP]
