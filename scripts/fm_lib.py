"""A4 shared code: ECGFounder single-lead encoder, the authors' preprocessing, split forward pass (stages 0-4 | 5-6)."""
import sys, types, hashlib
from pathlib import Path
import numpy as np
from scipy.signal import iirnotch, filtfilt, butter, medfilt, resample_poly

FM_DIR = Path(r"D:\ecg-fm-models"); CKPT = FM_DIR / "ckpt" / "1_lead_ECGFounder.pth"
SHA256 = "f863a38897fb49a27fec7e44008ea3c7bdbd29c77fa4a02ecbb8c56df4f37603"
FS = 500; CROP = 5000; SPLIT_STAGE = 5   # stages [0, 5) frozen/cached for FT; [5, 7) trainable
OUT = Path("outputs/fm"); RAW = Path("data_raw/fm")
import os
A5 = os.environ.get("ECG_FMSET") == "LAB"   # A5 (protocol_addendum_a5.md): prespecified diagnosis-label scores replace FM PCs
if A5:
    OUT = Path("outputs/fm_lab")


def filter_bandpass(signal, fs=FS):
    """Verbatim logic of ECGFounder util.filter_bandpass (50 Hz notch, 0.67-40 Hz Butterworth-4, 0.4 s median baseline)."""
    b, a = iirnotch(50, 30, fs)
    out = np.zeros_like(signal)
    for c in range(signal.shape[0]):
        out[c] = filtfilt(b, a, signal[c])
    b, a = butter(N=4, Wn=[0.67, 40], btype="bandpass", fs=fs)
    for c in range(out.shape[0]):
        out[c] = filtfilt(b, a, out[c])
    k = int(0.4 * fs) + 1
    k += (k % 2 == 0)
    base = np.stack([medfilt(out[c], kernel_size=k) for c in range(out.shape[0])])
    return out - base


def crops(x, fs_in):
    """x: 1-D lead signal -> (n_crops, 5000) float32 preprocessed crops, plus validity mask (non-flat)."""
    x = np.nan_to_num(np.asarray(x, np.float64))
    if fs_in != FS:
        x = resample_poly(x, FS, fs_in)
    n = len(x) // CROP
    C = x[:n * CROP].reshape(n, CROP)
    C = filter_bandpass(C)
    sd = C.std(1)
    ok = sd > 1e-3
    C = (C - C.mean(1, keepdims=True)) / (sd[:, None] + 1e-8)
    return C.astype(np.float32), ok


def load_model(threads=None):
    import torch
    if "matplotlib" not in sys.modules:
        try:
            import matplotlib  # noqa: F401
        except ImportError:  # net1d imports pyplot but never uses it
            m = types.ModuleType("matplotlib"); m.pyplot = types.ModuleType("matplotlib.pyplot")
            sys.modules["matplotlib"] = m; sys.modules["matplotlib.pyplot"] = m.pyplot
    sys.path.insert(0, str(FM_DIR / "src"))
    from net1d import Net1D
    h = hashlib.sha256(CKPT.read_bytes()).hexdigest()
    assert h == SHA256, f"checkpoint hash mismatch {h}"
    if threads:
        torch.set_num_threads(threads)
    m = Net1D(in_channels=1, base_filters=64, ratio=1, filter_list=[64, 160, 160, 400, 400, 1024, 1024],
              m_blocks_list=[2, 2, 2, 3, 3, 4, 4], kernel_size=16, stride=2, groups_width=16, verbose=False,
              use_bn=False, use_do=False, n_classes=150)
    # the checkpoint stores numpy scalars (e.g. a saved metric) next to the weights; allow-list only those types
    allow = [(np._core.multiarray.scalar, "numpy.core.multiarray.scalar"), np.dtype,
             (type(np.dtype(np.float64)), "numpy.dtypes.Float64DType"), (type(np.dtype(np.float32)), "numpy.dtypes.Float32DType"),
             (type(np.dtype(np.int64)), "numpy.dtypes.Int64DType")]
    with torch.serialization.safe_globals(allow):
        sd = torch.load(CKPT, map_location="cpu", weights_only=True)["state_dict"]
    r = m.load_state_dict(sd, strict=False)
    assert not r.missing_keys, f"missing keys: {r.missing_keys[:5]}"
    return m.eval()


def lower(m, x):
    """stages [0, SPLIT_STAGE): x (B, 1, 5000) -> h (B, 400, 79)"""
    out = m.first_activation(m.first_conv(x))   # use_bn=False in the released config
    for i in range(SPLIT_STAGE):
        out = m.stage_list[i](out)
    return out


def upper(m, h):
    """stages [SPLIT_STAGE, 7): h -> pooled 1024-d deep_features"""
    out = h
    for i in range(SPLIT_STAGE, m.n_stages):
        out = m.stage_list[i](out)
    return out.mean(-1)


def embed(m, C, want_h=False):
    """C: (n, 5000) float32 -> feats (n, 1024), probs (n, 150), optional h (n, 400, 79) float16"""
    import torch
    with torch.no_grad():
        x = torch.from_numpy(C)[:, None, :]
        h = lower(m, x); f = upper(m, h); p = torch.sigmoid(m.dense(f))
    return f.numpy(), p.numpy(), (h.numpy().astype(np.float16) if want_h else None)

FM32 = [f"fm{k + 1}" for k in range(32)]; FM8 = FM32[:8]
if A5:
    FM32 = ["s_lv", "s_rv"]; FM8 = FM32


def require_gate():
    import json
    f = OUT / "sanity_gate.json"
    assert f.exists() and json.load(open(f))["status"] == "PASS", "A4.1 sanity gate has not passed: outcome analyses may not run"


def boot_p(draws):
    """two-sided bootstrap p for H0: improvement = 0"""
    d = np.asarray(draws); n = len(d)
    return float(min(1.0, 2 * min((1 + np.sum(d <= 0)) / (n + 1), (1 + np.sum(d >= 0)) / (n + 1))))
