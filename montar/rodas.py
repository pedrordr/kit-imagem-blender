"""Rodas Python fixadas do kit (setup_pod.sh) dentro da imagem, em /opt/ue.

- /opt/ue/wheels: as rodas, o recibo sha256_pypi.json no formato do pod_boot.py verify_wheels ({arquivo: sha256},
  conferido contra o sha256 publicado pelo PyPI) e as marcas virtualenv-pronto / render-kit9-pronto do setup_pod.sh.
- /opt/ue/virtualenv: o pacote virtualenv (pip --target), como o setup_pod.sh faz.
- /opt/ue/venv: o venv pronto (--always-copy), com as 4 rodas do render.
Roda só no build da imagem (Linux, Python 3.11)."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

VIRTUALENV = 'virtualenv==20.26.6'
RENDER = ('opencv-python-headless==4.8.1.78', 'numpy==1.26.4', 'Pillow==12.3.0', 'playwright==1.58.0')
RAIZ = Path('/opt/ue')
RODAS = RAIZ / 'wheels'


def rodar(*args, **extra):
    print('+', ' '.join(map(str, args)), flush=True)
    subprocess.run([str(a) for a in args], check=True, **extra)


def pypi_sha256(arquivo):
    nome, versao = arquivo.split('-')[:2]
    url = 'https://pypi.org/pypi/%s/%s/json' % (nome, versao)
    for espera in (0, 10, 30, 60):
        time.sleep(espera)
        try:
            with urllib.request.urlopen(url, timeout=30) as resposta:
                dados = json.load(resposta)
            break
        except OSError as erro:
            print('pypi', nome, versao, 'falhou:', erro, flush=True)
    else:
        raise SystemExit('PyPI sem resposta para ' + arquivo)
    achados = [r['digests']['sha256'] for r in dados['urls'] if r['filename'] == arquivo]
    if len(achados) != 1:
        raise SystemExit('roda sem checksum único no PyPI: ' + arquivo)
    return achados[0]


def main():
    assert sys.version_info[:2] == (3, 11), sys.version
    RODAS.mkdir(parents=True, exist_ok=True)
    python = sys.executable
    rodar(python, '-m', 'pip', 'download', '--no-cache-dir', '--only-binary=:all:', '--dest', RODAS, VIRTUALENV)
    rodar(python, '-m', 'pip', 'install', '--no-cache-dir', '--no-index', '--find-links', RODAS,
          '--target', RAIZ / 'virtualenv', VIRTUALENV)
    venv = RAIZ / 'venv'
    rodar(python, '-m', 'virtualenv', '--no-download', '--no-periodic-update', '--app-data',
          RAIZ / 'virtualenv-app-data', '--always-copy', venv, env=dict(os.environ, PYTHONPATH=str(RAIZ / 'virtualenv')))
    vpython = venv / 'bin' / 'python'
    rodar(vpython, '-m', 'pip', 'download', '--no-cache-dir', '--only-binary=:all:', '--dest', RODAS, *RENDER)
    recibo = {}
    for roda in sorted(RODAS.glob('*.whl')):
        esperado = pypi_sha256(roda.name)
        with roda.open('rb') as fluxo:
            if hashlib.file_digest(fluxo, 'sha256').hexdigest() != esperado:
                raise SystemExit('roda com sha256 divergente do PyPI: ' + roda.name)
        recibo[roda.name] = esperado
    (RODAS / 'sha256_pypi.json').write_text(json.dumps(recibo, sort_keys=True), encoding='utf-8')
    rodar(vpython, '-m', 'pip', 'install', '--no-cache-dir', '--no-index', '--find-links', RODAS,
          '--disable-pip-version-check', *RENDER)
    (RODAS / 'virtualenv-pronto').touch()
    (RODAS / 'render-kit9-pronto').touch()
    rodar(vpython, '-c', 'import sys; assert sys.version_info[:2] == (3, 11), sys.version')
    print('rodas:', len(recibo), 'arquivos com sha256 do PyPI', flush=True)


if __name__ == '__main__':
    main()
