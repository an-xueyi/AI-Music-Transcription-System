FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# ffmpeg reads and writes audio formats. The compiler and Rust packages build
# Python dependencies that do not publish a ready-made ARM64 Linux wheel.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    ffmpeg \
    build-essential \
    rustc \
    cargo \
    pkg-config \
    libopus-dev \
    && rm -rf /var/lib/apt/lists/*

# requirements.txt refers to requirements-common.txt, so both must exist in the
# image before pip resolves the complete Linux dependency set. The glob also
# copies requirements-macos.txt as harmless documentation of the native setup.
COPY requirements*.txt ./

RUN pip install --no-cache-dir -r requirements.txt

# --no-deps skips basic-pitch's TensorFlow requirement, which cannot install on
# Python 3.12. Its runtime dependencies come from requirements-common.txt and
# it selects the bundled ONNX model because onnxruntime is the only runtime present.
RUN pip install --no-cache-dir --no-deps basic-pitch==0.4.0

# Create a service account that cannot administer the container operating
# system. A compromised audio decoder or model process therefore receives the
# worker's limited permissions instead of root privileges.
RUN groupadd --system audio-worker \
    && useradd --system \
    --gid audio-worker \
    --create-home \
    --home-dir /home/audio-worker \
    audio-worker \
    # Pre-create ~/.cache as the service account. Otherwise Docker creates it as
    # root when mounting the model volume at ~/.cache/torch, and numba cannot
    # create its cache directory beside it.
    && install -d -o audio-worker -g audio-worker \
    /home/audio-worker/.cache /home/audio-worker/.cache/numba

# HOME tells PyTorch and Demucs where this account's persistent model cache
# lives. Docker Compose mounts the named cache volume at the same directory.
ENV HOME=/home/audio-worker
# librosa (used by Basic Pitch) caches numba-compiled functions. The default
# location is beside its source in site-packages, which this account cannot write.
ENV NUMBA_CACHE_DIR=/home/audio-worker/.cache/numba

# The service account owns application files so Python can read them without
# granting it permission to modify system packages or operating-system files.
COPY --chown=audio-worker:audio-worker *.py ./

USER audio-worker

CMD ["python", "main.py"]
