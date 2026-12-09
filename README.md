# kit-imagem-blender

Imagem pronta para os pods Blender do kit de render (RunPod). Parte da base `runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04`
e traz dentro, em `/opt`, tudo o que antes era baixado a cada boot:

- os pacotes Ubuntu do kit (`pacotes_apt.txt`);
- Blender 4.5.16 oficial (sha256 fixado), em `/opt/blender-4.5.16`, com o recibo `KIT9_INSTALADO.json`;
- as rodas Python fixadas, o recibo `sha256_pypi.json` conferido contra o PyPI, o `virtualenv` e um venv pronto em `/opt/ue`;
- o chromium-headless-shell da revisão 1208 (playwright 1.58.0);
- FFmpeg 9.x GPL estático do BtbN (sha256 publicado), com ffprobe e libx264.

`/opt/ue/IMAGEM_KIT.json` descreve o que veio na imagem. Nada secreto vai na imagem; fontes licenciadas seguem por job.

O build roda no GitHub Actions (`.github/workflows/imagem.yml`) e publica em `ghcr.io/pedrordr/kit-imagem-blender`
com a etiqueta `blender-4.5.16-<data>-<commit>` e `latest`.
