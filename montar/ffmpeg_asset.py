"""Escolhe o FFmpeg 9.x Linux64 GPL (não shared) da última release do BtbN pela API do GitHub, com o MESMO filtro do
pod_boot.py instalar_ffmpeg (regex, último por nome, sha256 do campo digest). Roda no workflow, fora da imagem, com o
GITHUB_TOKEN do job (GH_TOKEN) para não cair no limite anônimo. Imprime as linhas url=... e sha256=... para o
$GITHUB_OUTPUT."""
import json
import os
import re
import sys
import time
import urllib.request

API = 'https://api.github.com/repos/BtbN/FFmpeg-Builds/releases/latest'
FILTRO = re.compile(r'ffmpeg-n9\.[A-Za-z0-9_.-]*-linux64-gpl(?:-[A-Za-z0-9_.-]+)?\.tar\.xz')


def release():
    cabecalhos = {'Accept': 'application/vnd.github+json', 'User-Agent': 'kit-imagem-blender',
                  'X-GitHub-Api-Version': '2022-11-28'}
    if os.environ.get('GH_TOKEN'):
        cabecalhos['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    for espera in (0, 15, 45):
        time.sleep(espera)
        try:
            with urllib.request.urlopen(urllib.request.Request(API, headers=cabecalhos), timeout=30) as resposta:
                return json.load(resposta)
        except OSError as erro:
            print('API do GitHub falhou:', erro, file=sys.stderr)
    raise SystemExit('API do GitHub sem resposta')


def main():
    assets = [a for a in release().get('assets', []) if FILTRO.fullmatch(a['name']) and '-shared' not in a['name']]
    if not assets:
        raise SystemExit('nenhum FFmpeg n9.x linux64 gpl na última release do BtbN')
    asset = sorted(assets, key=lambda a: a['name'])[-1]
    digest = asset.get('digest') or ''
    if not digest.startswith('sha256:') or not re.fullmatch('[a-f0-9]{64}', digest.split(':', 1)[1].lower()):
        raise SystemExit('asset sem sha256 publicado: ' + asset['name'])
    print('nome=' + asset['name'])
    print('url=' + asset['browser_download_url'])
    print('sha256=' + digest.split(':', 1)[1].lower())


if __name__ == '__main__':
    main()
