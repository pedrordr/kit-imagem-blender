# Imagem pronta dos pods Blender do kit de render (RunPod).
# Mesma base do kit (pod_placas.json "image"); tudo que o setup_pod.sh baixava a cada boot vem dentro, em /opt.
# NUNCA em /workspace: o volume montado lá esconde o que a imagem tiver.
# Mantém /start.sh e o sshd da base: sem CMD nem ENTRYPOINT aqui.
FROM runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04

SHELL ["/bin/bash", "-Eeuo", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1

# 1) Pacotes Ubuntu: os mesmos do pod_apt.py (PACKAGES), com --no-install-recommends.
COPY pacotes_apt.txt /opt/ue/pacotes_apt.txt
RUN apt-get -o Acquire::Retries=3 update \
 && apt-get -y --no-install-recommends -o Acquire::Retries=3 install $(cat /opt/ue/pacotes_apt.txt) \
 && rm -rf /var/lib/apt/lists/* \
 && dpkg-query -W -f='${Package}\n' $(cat /opt/ue/pacotes_apt.txt) | wc -l

# 2) Blender oficial fixado (pod_placas.json "blender"); recibo no formato do blender_setup.py (KIT9_INSTALADO.json).
ARG BLENDER_VERSAO=4.5.16
ARG BLENDER_SHA256=23432b064977908beb1ab4b7f32f024e7331105c875c187dce002aff84b10c11
ARG BLENDER_BYTES=377826288
RUN url="https://download.blender.org/release/Blender4.5/blender-${BLENDER_VERSAO}-linux-x64.tar.xz" \
 && curl -fL --retry 5 --retry-delay 10 --retry-all-errors -o /tmp/blender.tar.xz "$url" \
 && test "$(stat -c %s /tmp/blender.tar.xz)" = "$BLENDER_BYTES" \
 && echo "${BLENDER_SHA256}  /tmp/blender.tar.xz" | sha256sum -c - \
 && mkdir -p "/opt/blender-${BLENDER_VERSAO}" \
 && tar -xJf /tmp/blender.tar.xz -C "/opt/blender-${BLENDER_VERSAO}" --strip-components=1 --no-same-owner \
 && rm -f /tmp/blender.tar.xz \
 && versao="$("/opt/blender-${BLENDER_VERSAO}/blender" --version 2>/dev/null)" \
 && grep -Eq "^Blender ${BLENDER_VERSAO//./\\.}([[:space:]]|$)" <<<"$versao" \
 && printf '{"versao": "%s", "sha256": "%s", "bytes_archive": %s, "url": "%s"}' \
      "$BLENDER_VERSAO" "$BLENDER_SHA256" "$BLENDER_BYTES" "$url" > "/opt/blender-${BLENDER_VERSAO}/KIT9_INSTALADO.json"

# 3) Python: as rodas fixadas do setup_pod.sh, o recibo sha256 do PyPI (sha256_pypi.json, formato do pod_boot.py),
#    o virtualenv e o venv prontos em /opt/ue.
COPY montar/ /opt/ue/montar/
RUN python3.11 -B /opt/ue/montar/rodas.py

# 4) Navegador: chromium-headless-shell da revisão 1208 (a do playwright 1.58.0), como no pod_boot.py navegador.
RUN PLAYWRIGHT_BROWSERS_PATH=/opt/ue/ms-playwright /opt/ue/venv/bin/python -m playwright install chromium-headless-shell \
 && test -d /opt/ue/ms-playwright/chromium_headless_shell-1208

# 5) FFmpeg 9.x GPL estático do BtbN. A URL e o sha256 vêm do passo anterior do workflow (API do GitHub, mesmo filtro
#    do pod_boot.py instalar_ffmpeg); aqui só baixa, confere o sha256 e confere versão 9 + ffprobe + libx264.
ARG FFMPEG_URL
ARG FFMPEG_SHA256
RUN test -n "$FFMPEG_URL" && [[ "$FFMPEG_SHA256" =~ ^[a-f0-9]{64}$ ]] \
 && curl -fL --retry 5 --retry-delay 10 --retry-all-errors -o /tmp/ffmpeg.tar.xz "$FFMPEG_URL" \
 && echo "${FFMPEG_SHA256}  /tmp/ffmpeg.tar.xz" | sha256sum -c - \
 && python3.11 -B /opt/ue/montar/ffmpeg_extrair.py /tmp/ffmpeg.tar.xz /opt/ue/tools/ffmpeg/bin "$FFMPEG_URL" "$FFMPEG_SHA256" \
 && rm -f /tmp/ffmpeg.tar.xz

# 6) Manifesto (o kit lê para saber que a imagem é pronta) e conferência final.
ARG GIT_SHA=desconhecido
RUN python3.11 -B /opt/ue/montar/manifesto.py "$GIT_SHA" > /opt/ue/IMAGEM_KIT.json \
 && python3.11 -B /opt/ue/montar/conferir.py

LABEL org.opencontainers.image.source="https://github.com/pedrordr/kit-imagem-blender" \
      org.opencontainers.image.description="Base runpod/pytorch 2.4.0 + Blender 4.5.16 + FFmpeg 9 + Chromium 1208 + rodas Python fixadas, para o kit de render" \
      org.opencontainers.image.licenses="GPL-3.0-or-later"
