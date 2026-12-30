"""Fetch the public files the experiments need.

    python scripts/download_data.py model          # InstanSeg, 15 MB
    python scripts/download_data.py slides         # 40 Ki-67 slides, 8 GB
    python scripts/download_data.py slides --only 6 20
    python scripts/download_data.py bc nucls       # labelled tiles, 1.1 GB

The slides sit in 55 zip files together with other stains. Only the Ki-67 slide
is taken out of each zip, by asking the server for just those bytes, and it is
saved under a neutral name such as bau-06.svs (6 is the number of the zip).
"""

from __future__ import annotations

import argparse
import io
import struct
import time
import zipfile
import zlib
from pathlib import Path

import requests

DATA = Path(__file__).resolve().parents[1] / "data"
ZENODO = "https://zenodo.org/api/records/14131968/files/BAU_IHC_{}.zip/content"
HF = "https://huggingface.co/datasets/MedOtter/{}/resolve/main/data/{}"
MODEL = "https://github.com/instanseg/instanseg/releases/download/instanseg_models_v0.1.1/brightfield_nuclei.zip"
STEP = 32 << 20


class Remote(io.RawIOBase):
    """A file on a web server that can be read from any position."""

    def __init__(self, url: str):
        self.url, self.pos, self.http = url, 0, requests.Session()
        with self.http.get(url, headers={"Range": "bytes=0-0"}, stream=True, timeout=60) as r:
            r.raise_for_status()
            self.size = int(r.headers["Content-Range"].split("/")[1])

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, b):
        data = self.span(self.pos, min(self.pos + len(b), self.size))
        b[: len(data)] = data
        self.pos += len(data)
        return len(data)

    def span(self, start: int, end: int) -> bytes:
        if end <= start:
            return b""
        for wait in (0, 5, 15, 40):
            time.sleep(wait)
            try:
                r = self.http.get(self.url, headers={"Range": f"bytes={start}-{end - 1}"}, timeout=120)
                if r.status_code == 206 and len(r.content) == end - start:
                    return r.content
            except requests.RequestException:
                pass
        raise OSError(f"could not read {self.url}")


def ki67_slides(number: int) -> None:
    remote = Remote(ZENODO.format(number))
    items = [i for i in zipfile.ZipFile(io.BufferedReader(remote, 1 << 20)).infolist() if "KI67" in i.filename.upper()]
    for item, letter in zip(items, "ab" if len(items) > 1 else [""]):
        target = DATA / "slides" / f"bau-{number:02d}{letter}.svs"
        if target.exists() and target.stat().st_size == item.file_size:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        head = remote.span(item.header_offset, item.header_offset + 30)
        name, extra = struct.unpack("<HH", head[26:30])
        pos = item.header_offset + 30 + name + extra
        end, crc, unzip = pos + item.compress_size, 0, zlib.decompressobj(-15)
        part = target.with_suffix(".part")
        with part.open("wb") as out:
            while pos < end:
                raw = unzip.decompress(remote.span(pos, min(pos + STEP, end)))
                crc = zlib.crc32(raw, crc)
                out.write(raw)
                pos += STEP
            raw = unzip.flush()
            crc = zlib.crc32(raw, crc)
            out.write(raw)
        if crc != item.CRC:
            part.unlink()
            raise OSError(f"{target.name}: the download is damaged")
        part.rename(target)
        print(target.name, f"{item.file_size / 1e6:.0f} MB", flush=True)


def fetch(url: str, target: Path) -> None:
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with part.open("wb") as out:
            for chunk in r.iter_content(1 << 20):
                out.write(chunk)
    part.rename(target)
    print(target.name, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="+", choices=["model", "slides", "bc", "nucls"])
    ap.add_argument("--only", nargs="+", type=int, help="zip numbers, 1 to 55")
    a = ap.parse_args()
    if "model" in a.what:
        fetch(MODEL, DATA / "model/brightfield_nuclei.zip")
        with zipfile.ZipFile(DATA / "model/brightfield_nuclei.zip") as z:
            z.extract("instanseg.pt", DATA / "model")
    if "slides" in a.what:
        for n in a.only or range(1, 56):
            ki67_slides(n)
    if "bc" in a.what:
        for f in [f"bc_train-0000{i}-of-00003" for i in range(3)] + ["bc_validation-00000-of-00001"]:
            fetch(HF.format("DeepLIIF", f + ".parquet"), DATA / "bc" / f"{f}.parquet")
    if "nucls" in a.what:
        for i in range(3):
            fetch(HF.format("NuCLS", f"train-0000{i}-of-00003.parquet"), DATA / "nucls" / f"{i}.parquet")


if __name__ == "__main__":
    main()
