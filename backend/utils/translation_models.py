"""Load one pinned Mozilla release model from the board's local model store."""
import gzip
import hashlib
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from time import time
from urllib.request import urlopen

BASE = 'https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/'
MANIFEST = Path(__file__).resolve().parents[1] / 'data' / 'translation_models.json'
MAX_FILE = 65 * 1024**2
MAX_STORE = 384 * 1024**2


@lru_cache(maxsize=1)
def manifest():
    return json.loads(MANIFEST.read_text(encoding='utf-8'))


def model_file(store, directory, name, digest):
    path = store / digest
    if path.is_file():
        path.touch()
        return path
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=store, prefix='.partial-', delete=False) as output:
            temporary = Path(output.name)
            checksum = hashlib.sha256()
            with urlopen(BASE + directory + '/' + name + '.gz', timeout=8) as response, gzip.GzipFile(fileobj=response) as stream:
                while chunk := stream.read(128 * 1024):
                    if output.tell() + len(chunk) > MAX_FILE:
                        raise ValueError('Translation model exceeds size limit')
                    checksum.update(chunk)
                    output.write(chunk)
            if checksum.hexdigest() != digest:
                raise ValueError('Translation model checksum mismatch')
        os.replace(temporary, path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return path


def load_model(pair, store):
    from fxtranslate import Translator
    pack = manifest().get(pair)
    if not pack:
        raise ValueError('Unsupported translation pair')
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    for partial in store.glob('.partial-*'):
        if partial.stat().st_mtime < time() - 120:
            partial.unlink(missing_ok=True)
    entries = pack['files']
    missing = [(name, digest) for name, digest in entries.items() if not (store / digest).is_file()]
    if missing:
        with ThreadPoolExecutor(max_workers=3) as downloads:
            list(downloads.map(lambda item: model_file(store, pack['directory'], *item), missing))
    files = {name.split('.', 1)[0]: store / digest for name, digest in entries.items()}
    for path in files.values():
        path.touch()
    # Only one translation process writes this private, disposable store at a time.
    cached = sorted((p for p in store.iterdir() if not p.name.startswith('.')), key=lambda p: p.stat().st_mtime)
    total = sum(p.stat().st_size for p in cached)
    for path in cached:
        if total <= MAX_STORE:
            break
        if path not in files.values():
            total -= path.stat().st_size
            path.unlink(missing_ok=True)
    source = (files.get('vocab') or files['srcvocab']).read_bytes()
    target = source if 'vocab' in files else files['trgvocab'].read_bytes()
    return Translator(files['model'].read_bytes(), source, target)
