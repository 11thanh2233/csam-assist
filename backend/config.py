"""Cấu hình backend, đọc từ biến môi trường hoặc file .env ở gốc repo."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Đọc file .env đơn giản (KEY=VALUE), không ghi đè biến đã có sẵn."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")


class Settings:
    def __init__(self) -> None:
        # auto | sam3 | transformers | mock
        self.engine = os.getenv("SAM3_ENGINE", "auto").lower()
        # auto | cuda | cpu | mps
        self.device = os.getenv("SAM3_DEVICE", "auto").lower()
        self.host = os.getenv("SAM3_HOST", "127.0.0.1")
        self.port = int(os.getenv("SAM3_PORT", "8765"))
        # Nếu đặt, mọi request (trừ /health và trang cài đặt) phải có header X-API-Key.
        self.api_key = os.getenv("SAM3_API_KEY", "")
        # Tên Host được nhận. Mặc định: chỉ localhost khi backend nghe trên máy này; mở ra mạng (0.0.0.0, Docker) thì nhận mọi tên.
        hosts = os.getenv("SAM3_ALLOWED_HOSTS", "")
        if hosts:
            self.allowed_hosts = [h.strip().lower() for h in hosts.split(",") if h.strip()]
        elif self.host in ("127.0.0.1", "localhost", "::1"):
            self.allowed_hosts = ["127.0.0.1", "localhost", "::1"]
        else:
            self.allowed_hosts = ["*"]
        self.hf_model = os.getenv("SAM3_HF_MODEL", "facebook/sam3")
        # Kiểu số của SAM3 Video (theo dõi thử nghiệm): auto = float16 trên GPU, float32 trên CPU.
        self.video_dtype = os.getenv("SAM3_VIDEO_DTYPE", "auto")
        # 0.9.5: SAM3 ảnh chạy nửa độ chính xác trên GPU (bf16/fp16, nhẹ VRAM một nửa). "float32" để về như cũ.
        self.dtype = os.getenv("SAM3_DTYPE", "auto")
        # 0.9.5: số lần gọi Claude xem ảnh tối đa mỗi ngày (0 = không giới hạn)
        self.llm_daily_limit = int(os.getenv("SAM3_LLM_DAILY_LIMIT", "500") or 0)
        # Đường dẫn checkpoint cục bộ (tuỳ chọn, chỉ dùng cho engine "sam3").
        self.checkpoint = os.getenv("SAM3_CHECKPOINT", "")
        # Ngưỡng tin cậy thấp nhất mà model trả về; từng label lọc tiếp theo ngưỡng riêng.
        self.min_conf = float(os.getenv("SAM3_MIN_CONF", "0.25"))
        self.cache_size = int(os.getenv("SAM3_CACHE_SIZE", "4"))
        # GPU lỗi CUDA không phục hồi (illegal memory access...): thoát để được bật lại. Chỉ bật khi có người bật lại
        # (app desktop đặt 1); chạy tay bằng python -m backend thì giữ 0 để không tự tắt.
        self.auto_restart_on_gpu_fault = os.getenv("SAM3_RESTART_ON_GPU_FAULT", "0") in ("1", "true", "yes")
        # Nhả model khỏi VRAM sau N phút không dùng (0 = không nhả). Bản desktop đặt 15.
        self.idle_unload_min = float(os.getenv("SAM3_IDLE_UNLOAD_MIN", "0") or 0)
        # Chạy thử một lượt ngay sau khi nạp model để lần gợi ý đầu tiên không phải chờ khởi tạo.
        self.warmup = os.getenv("SAM3_WARMUP", "1") not in ("0", "false", "no")
        self.profiles_dir = Path(os.getenv("SAM3_PROFILES_DIR", str(ROOT / "profiles")))
        self.userscript_path = ROOT / "userscript" / "sam3-cvat-assist.user.js"
        # Thư viện guideline: guideline mẫu, bài học đã tích luỹ, các lượt soạn nháp.
        self.library_dir = Path(os.getenv("SAM3_LIBRARY_DIR") or str(ROOT / "guideline_library"))
        # Model phụ cho skeleton (chỉ nạp khi job có label skeleton).
        self.pose_model = os.getenv("SAM3_POSE_MODEL", "usyd-community/vitpose-base-simple")
        self.face_model = Path(os.getenv("SAM3_FACE_MODEL") or str(ROOT / "models" / "face_landmarker.task"))
        # 0.9.6: model phụ tuỳ chọn: nhận lại người, độ sâu, pose toàn thân (tay, chân)
        self.reid_model = os.getenv("SAM3_REID_MODEL", "facebook/dinov2-small")
        self.depth_model = os.getenv("SAM3_DEPTH_MODEL", "depth-anything/Depth-Anything-V2-Small-hf")
        self.wholebody_model = Path(os.getenv("SAM3_WHOLEBODY_MODEL") or str(ROOT / "models" / "rtmw-wholebody.onnx"))
        # 0.9.17: model tuỳ chọn mới (đều chỉ nạp khi dùng): SigLIP 2 (tag / biển báo theo chữ)
        self.siglip_model = os.getenv("SAM3_SIGLIP_MODEL", "google/siglip2-base-patch16-224")
        self.samhq_model = os.getenv("SAM3_SAMHQ_MODEL", "syscv-community/sam-hq-vit-base")       # viền mịn
        self.semseg_model = os.getenv("SAM3_SEMSEG_MODEL", "facebook/mask2former-swin-large-mapillary-vistas-semantic")
        self.gaze_model = Path(os.getenv("SAM3_GAZE_MODEL") or str(ROOT / "models" / "l2cs-gaze360.pkl"))     # file bạn chọn
        self.lane_onnx = Path(os.getenv("SAM3_LANE_ONNX") or str(ROOT / "models" / "ufldv2.onnx"))          # file bạn chọn
        # 0.9.8: bộ dò vật 2D cho job 3D (RT-DETR r18vd COCO, Apache-2.0): lọc box 3D không phải xe / người
        self.rtdetr_model = Path(os.getenv("SAM3_RTDETR_MODEL") or str(ROOT / "models" / "rtdetr_r18vd.onnx"))
        # 0.9.9: SAM3 ở job 3D (đối chiếu ảnh camera khi chưa có RT-DETR). auto: nạp khi VRAM trống đủ;
        # always: luôn nạp khi bạn tick (thiếu VRAM thì nhả và báo); off: không dùng SAM3 ở job 3D.
        mode = (os.getenv("SAM3_3D_SAM3_MODE", "auto") or "auto").strip().lower()
        self.sam3_3d_mode = mode if mode in ("auto", "always", "off") else "auto"
        # Ngưỡng VRAM trống (MB) của chế độ auto. 0 = tự tính theo card: min(3500, 55% tổng VRAM)
        self.sam3_3d_min_free_mb = int(os.getenv("SAM3_3D_SAM3_MIN_FREE_MB", "0") or 0)


settings = Settings()
