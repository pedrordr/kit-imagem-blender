"""Extrai ffmpeg e ffprobe do .tar.xz do BtbN (já conferido por sha256) como o pod_boot.py instalar_ffmpeg e confere
o que o kit confere: versão 9.x nos dois e o codificador libx264. Uso: ffmpeg_extrair.py <arquivo> <destino/bin> <url>
<sha256>."""
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile


def main():
    arquivo, destino, url, sha256 = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    destino.mkdir(parents=True, exist_ok=True)
    with tarfile.open(arquivo, 'r:*') as pacote:
        for nome in ('ffmpeg', 'ffprobe'):
            membros = [m for m in pacote.getmembers() if m.isfile() and PurePosixPath(m.name).name == nome]
            if len(membros) != 1:
                raise SystemExit('esperado exatamente um executável %s no arquivo' % nome)
            with pacote.extractfile(membros[0]) as origem, (destino / nome).open('wb') as saida:
                shutil.copyfileobj(origem, saida)
            (destino / nome).chmod(0o755)
    versao = subprocess.run([str(destino / 'ffmpeg'), '-version'], check=True, capture_output=True, text=True).stdout
    sonda = subprocess.run([str(destino / 'ffprobe'), '-version'], check=True, capture_output=True, text=True).stdout
    codificadores = subprocess.run([str(destino / 'ffmpeg'), '-hide_banner', '-encoders'], check=True,
                                   capture_output=True, text=True).stdout
    if not (re.match(r'ffmpeg version (?:n)?9\.', versao) and re.match(r'ffprobe version (?:n)?9\.', sonda)
            and 'libx264' in codificadores):
        raise SystemExit('FFmpeg não é 9.x com ffprobe e libx264: ' + versao.splitlines()[0])
    (destino.parent / 'ffmpeg_source.json').write_text(json.dumps(
        {'url': url, 'sha256': sha256, 'expected_sha256_verified': True, 'versao': versao.splitlines()[0]},
        indent=2) + '\n', encoding='utf-8')
    print(versao.splitlines()[0])


if __name__ == '__main__':
    main()
