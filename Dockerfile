FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OPENVOICE_DIR=/opt/OpenVoice \
    DATA_DIR=/data \
    HOST=0.0.0.0 \
    PORT=8765 \
    ALLOWED_HOSTS=* \
    HF_HUB_OFFLINE=0 \
    TRANSFORMERS_OFFLINE=0 \
    HF_HOME=/data/hf_cache \
    TORCH_HOME=/data/torch_cache

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    ffmpeg \
    libsndfile1 \
    libgomp1 \
    curl \
    mecab \
    libmecab-dev \
    mecab-ipadic-utf8 \
    && rm -rf /var/lib/apt/lists/*

# Pin setuptools<81, numpy<2, av==12.3.0 per OpenVoice V2 / MeloTTS compatibility notes
RUN pip install --upgrade pip "setuptools<81" wheel \
    && pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu \
    && pip install "numpy<2.0" av==12.3.0 huggingface_hub soundfile \
    && printf 'numpy<2.0\nav==12.3.0\nsetuptools<81\n' > /tmp/constraints.txt

# Install OpenVoice V2 (source + Python package) and MeloTTS
RUN git clone --depth 1 https://github.com/myshell-ai/OpenVoice.git /opt/OpenVoice \
    && pip install -c /tmp/constraints.txt -e /opt/OpenVoice \
    && pip install -c /tmp/constraints.txt git+https://github.com/myshell-ai/MeloTTS.git \
    && rm /tmp/constraints.txt

# Pre-download dictionaries and OpenVoice V2 checkpoints (from Hugging Face, not dead README links)
RUN python -m unidic download \
    && python -c "import nltk; [nltk.download(p, quiet=True) for p in ('averaged_perceptron_tagger', 'averaged_perceptron_tagger_eng', 'cmudict')]" \
    && python -c "from huggingface_hub import snapshot_download; snapshot_download('myshell-ai/OpenVoiceV2', local_dir='/opt/OpenVoice/checkpoints_v2')" \
    && python -c "import torch; print('torch:', torch.__version__, 'cuda:', torch.version.cuda)"

WORKDIR /app
COPY server.py index.html ./
COPY engines ./engines
COPY preview ./preview

RUN mkdir -p /data/voices /data/outputs /data/logs /data/hf_cache /data/torch_cache

EXPOSE 8765

CMD ["python", "server.py"]
