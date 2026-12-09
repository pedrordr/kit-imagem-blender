"""Manifesto /opt/ue/IMAGEM_KIT.json: o kit lê este arquivo para saber que a imagem já traz tudo pronto e onde.
Uso: manifesto.py <git sha>. Imprime o JSON."""
import datetime
import json
from pathlib import Path
import subprocess
import sys

RAIZ = Path('/opt/ue')


def main():
    blender = sorted(Path('/opt').glob('blender-*/KIT9_INSTALADO.json'))
    if len(blender) != 1:
        raise SystemExit('esperado um Blender com recibo em /opt')
    recibo_blender = json.loads(blender[0].read_text())
    ffmpeg = json.loads((RAIZ / 'tools/ffmpeg/ffmpeg_source.json').read_text())
    rodas = json.loads((RAIZ / 'wheels/sha256_pypi.json').read_text())
    pacotes = (RAIZ / 'pacotes_apt.txt').read_text().split()
    python = subprocess.run([str(RAIZ / 'venv/bin/python'), '-c', 'import platform; print(platform.python_version())'],
                            check=True, capture_output=True, text=True).stdout.strip()
    dados = {
        'formato': 1,
        'git_sha': sys.argv[1] if len(sys.argv) > 1 else 'desconhecido',
        'montado_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'base': 'runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04',
        'apt': {'pacotes': pacotes},
        'blender': dict(recibo_blender, dir=str(blender[0].parent)),
        'rodas': {'dir': str(RAIZ / 'wheels'), 'sha256_pypi': rodas},
        'virtualenv': str(RAIZ / 'virtualenv'),
        'venv': {'dir': str(RAIZ / 'venv'), 'python': python},
        'navegador': {'dir': str(RAIZ / 'ms-playwright'), 'revisao': '1208'},
        'ffmpeg': dict(ffmpeg, bin=str(RAIZ / 'tools/ffmpeg/bin')),
    }
    print(json.dumps(dados, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
