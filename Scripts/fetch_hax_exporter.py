# fetch_hax_exporter.py
# The Hax Game Exporter has its own repository (https://github.com/DCCStudios/HaxGameExporter), which this toolkit
# carries as a git submodule at "Scripts/Animation Exporter". A ZIP download of the toolkit does not contain a
# submodule's files, so the toolkit installer calls fetch() to download them when they are missing.
# Works in Python 2.7 and 3.

from __future__ import print_function
import io
import os
import shutil
import zipfile

ZIP_URL = "https://github.com/DCCStudios/HaxGameExporter/archive/refs/heads/main.zip"
PAGE = "https://github.com/DCCStudios/HaxGameExporter"
MARKER = "InstallHaxGameExporter.py"
MAX_BYTES = 64 * 1024 * 1024


def present(folder):
    """True when the exporter's files are in the folder."""
    return os.path.isfile(os.path.join(folder, MARKER))


def _download(url, timeout):
    try:
        from urllib.request import Request, urlopen      # Python 3
    except ImportError:
        from urllib2 import Request, urlopen             # Python 2
    response = urlopen(Request(url, headers={"User-Agent": "STALKER2-ModdingTools-installer"}), timeout=timeout)
    try:
        data = response.read(MAX_BYTES + 1)
    finally:
        response.close()
    if len(data) > MAX_BYTES:
        raise ValueError("the download is larger than expected")
    return data


def fetch(folder, url=ZIP_URL, timeout=60, force=False):
    """Download the exporter into the folder when it is not there (or always, with force). Files already in the
    folder that the download does not hold are left alone. Returns (ok, message)."""
    if present(folder) and not force:
        return True, "The Hax Game Exporter is already in %s" % folder
    tmp = folder.rstrip("/\\") + ".fetching"
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        archive = zipfile.ZipFile(io.BytesIO(_download(url, timeout)))
        names = [n for n in archive.namelist() if not n.endswith("/")]
        tops = set(n.split("/", 1)[0] for n in names)
        strip = len(tops) == 1 and all("/" in n for n in names)      # a repository zip has one top folder
        count = 0
        for name in names:
            rel = name.split("/", 1)[1] if strip else name
            parts = rel.split("/")
            if ".." in parts or ":" in rel or rel.startswith("/"):
                raise ValueError("unsafe path in the download: %s" % name)
            target = os.path.join(tmp, *parts)
            if not os.path.isdir(os.path.dirname(target)):
                os.makedirs(os.path.dirname(target))
            with open(target, "wb") as handle:
                handle.write(archive.read(name))
            count += 1
        if not present(tmp):
            raise ValueError("the download does not hold %s" % MARKER)
        for root, _dirs, files in os.walk(tmp):                      # checked: now copy into place
            rel_root = os.path.relpath(root, tmp)
            out_dir = folder if rel_root == "." else os.path.join(folder, rel_root)
            if not os.path.isdir(out_dir):
                os.makedirs(out_dir)
            for name in files:
                shutil.copy2(os.path.join(root, name), os.path.join(out_dir, name))
        shutil.rmtree(tmp, ignore_errors=True)
        return True, "Downloaded the Hax Game Exporter (%d files) from %s" % (count, PAGE)
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return False, ("The Hax Game Exporter could not be downloaded (%s). Download it from %s and put its files "
                       "into %s" % (e, PAGE, folder))
