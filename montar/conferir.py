"""Conferência da imagem pronta, sem rede: tudo que o setup_pod.sh e o blender_setup.py exigem está em /opt e funciona.
Roda no fim do build e de novo no workflow (docker run). Sai 1 na primeira falta."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

RAIZ = Path('/opt/ue')


def saida(*args, **extra):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True, **extra).stdout


def main():
    manifesto = json.loads((RAIZ / 'IMAGEM_KIT.json').read_text())
    falhas = []

    pacotes = manifesto['apt']['pacotes']
    estados = saida('dpkg-query', '-W', '-f=${Package} ${Status}\n', *pacotes).splitlines()
    instalados = {linha.split()[0].split(':')[0] for linha in estados if linha.endswith('install ok installed')}
    faltam = [p for p in pacotes if p not in instalados]
    if faltam:
        falhas.append('apt sem: ' + ' '.join(faltam))

    blender = manifesto['blender']
    versao = saida(Path(blender['dir']) / 'blender', '--version')
    if not re.match(r'Blender ' + re.escape(blender['versao']) + r'(?:\s|$)', versao):
        falhas.append('blender: ' + versao[:80])

    rodas = Path(manifesto['rodas']['dir'])
    for nome, esperado in manifesto['rodas']['sha256_pypi'].items():
        with (rodas / nome).open('rb') as fluxo:
            if hashlib.file_digest(fluxo, 'sha256').hexdigest() != esperado:
                falhas.append('roda divergente: ' + nome)
    for marca in ('virtualenv-pronto', 'render-kit9-pronto'):
        if not (rodas / marca).is_file():
            falhas.append('sem marca ' + marca)

    vpython = Path(manifesto['venv']['dir']) / 'bin/python'
    versoes = json.loads(saida(vpython, '-c', 'import importlib.metadata as m, json; print(json.dumps({n: m.version(n) '
                                             'for n in ["opencv-python-headless", "numpy", "Pillow", "playwright"]}))'))
    if versoes != {'opencv-python-headless': '4.8.1.78', 'numpy': '1.26.4', 'Pillow': '12.3.0', 'playwright': '1.58.0'}:
        falhas.append('venv com versões: %s' % versoes)

    teste_navegador = ('from playwright.sync_api import sync_playwright\n'
                       'with sync_playwright() as p:\n'
                       '    b = p.chromium.launch()\n'
                       '    pg = b.new_page()\n'
                       '    pg.set_content("<p id=x>ok</p>")\n'
                       '    print(pg.inner_text("#x"), b.version)\n'
                       '    b.close()\n')
    navegador = saida(vpython, '-c', teste_navegador,
                      env=dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=manifesto['navegador']['dir']))
    if not navegador.startswith('ok '):
        falhas.append('navegador: ' + navegador[:80])

    ffbin = Path(manifesto['ffmpeg']['bin'])
    if not (re.match(r'ffmpeg version (?:n)?9\.', saida(ffbin / 'ffmpeg', '-version'))
            and re.match(r'ffprobe version (?:n)?9\.', saida(ffbin / 'ffprobe', '-version'))
            and 'libx264' in saida(ffbin / 'ffmpeg', '-hide_banner', '-encoders')):
        falhas.append('ffmpeg 9 + ffprobe + libx264')

    if not Path('/start.sh').is_file():
        falhas.append('sem /start.sh da base')

    if falhas:
        raise SystemExit('CONFERÊNCIA FALHOU:\n- ' + '\n- '.join(falhas))
    print('CONFERÊNCIA OK: apt %d, Blender %s, rodas %d, venv %s, navegador %s, %s' % (
        len(pacotes), blender['versao'], len(manifesto['rodas']['sha256_pypi']), manifesto['venv']['python'],
        navegador.split()[-1], saida(ffbin / 'ffmpeg', '-version').splitlines()[0]))


if __name__ == '__main__':
    main()
