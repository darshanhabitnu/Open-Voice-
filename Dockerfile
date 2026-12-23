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

# Pin setuptools<81, numpy==1.23.5 (for librosa==0.9.1), av==12.3.0, and huggingface_hub<1.0 (for transformers==4.27.4)
RUN pip install --upgrade pip "setuptools<81" wheel \
    && pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu \
    && pip install "numpy==1.23.5" av==12.3.0 "huggingface_hub<1.0" soundfile \
    && printf 'numpy==1.23.5\nav==12.3.0\nsetuptools<81\nhuggingface_hub<1.0\n' > /tmp/constraints.txt

# Install OpenVoice V2 with --no-deps because its setup.py pins faster-whisper==0.9.0
# (conflicts with av==12.3.0) and numpy==1.22.0. Use faster-whisper==1.0.3 (av>=11,<13).
RUN git clone --depth 1 https://github.com/myshell-ai/OpenVoice.git /opt/OpenVoice \
    && pip install -c /tmp/constraints.txt --no-deps -e /opt/OpenVoice \
    && pip install -c /tmp/constraints.txt \
        librosa==0.9.1 \
        faster-whisper==1.0.3 \
        pydub==0.25.1 \
        wavmark==0.0.3 \
        eng_to_ipa==0.0.2 \
        inflect==7.0.0 \
        unidecode==1.3.7 \
        whisper-timestamped==1.14.2 \
        pypinyin==0.50.0 \
        cn2an==0.5.22 \
        jieba==0.42.1 \
        langid==1.1.6 \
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

RUN mkdir -p /data/voices /data/outputs /data/logs /data/hf_cache /data/torch_cache \
    && chmod -R 777 /data /opt/OpenVoice

EXPOSE 8765

CMD ["python", "server.py"]
