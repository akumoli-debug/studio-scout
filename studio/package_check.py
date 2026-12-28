"""Verify the declared inventory as bytes. Never unpack, import, build or run it."""
import hashlib
import os
from pathlib import Path
import re
import stat
import unicodedata


def _inventory(files):
    expected, aliases = {}, set()
    for f in files:
        path = f.get("path",f.get("id"))
        checksum = f.get("sha256")
        if (not isinstance(path,str) or re.search(r"[\x00-\x1f\\:]",path) or
                any(part in ("",".","..") for part in path.split("/"))):
            raise ValueError("manifest.json files.path requires a safe relative file name.")
        key = unicodedata.normalize("NFC",path).casefold()
        if key in aliases:
            raise ValueError("manifest.json files.path must identify distinct files.")
        aliases.add(key)
        if not isinstance(checksum,str) or not re.fullmatch("[a-f0-9]{64}",checksum):
            raise ValueError("manifest.json files.sha256 requires a lowercase content digest.")
        expected[path] = checksum
    if not expected:
        raise ValueError("manifest.json files requires a nonempty inventory.")
    return expected


def _stamp(info):
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns


def _read_file(parent,name,info,expected):
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or not info.st_size:
        raise ValueError("manifest.json files must be nonempty regular files without links.")
    fd = os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
    try:
        if _stamp(os.fstat(fd)) != _stamp(info):
            raise ValueError("manifest.json files changed during package verification.")
        digest = hashlib.sha256()
        while block := os.read(fd,1024*1024):
            digest.update(block)
        if _stamp(os.fstat(fd)) != _stamp(info) or digest.hexdigest()!=expected:
            raise ValueError("manifest.json files.sha256 differs from delivery. Hold for review.")
    finally:
        os.close(fd)


def _walk(parent,prefix,expected):
    before = _stamp(os.fstat(parent))
    for name in os.listdir(parent):
        path = prefix+name
        info = os.stat(name,dir_fd=parent,follow_symlinks=False)
        if stat.S_ISDIR(info.st_mode):
            if not any(item.startswith(path+"/") for item in expected):
                raise ValueError("manifest.json files omits a package directory.")
            child = os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
            try:
                if _stamp(os.fstat(child))!=_stamp(info):
                    raise ValueError("manifest.json files changed during package verification.")
                _walk(child,path+"/",expected)
            finally:
                os.close(child)
        elif path not in expected:
            raise ValueError("manifest.json files omits a package entry.")
        else:
            _read_file(parent,name,info,expected.pop(path))
    if _stamp(os.fstat(parent)) != before:
        raise ValueError("manifest.json files changed during package verification.")


def verify(path,files):
    """Stream each listed file and reject missing, extra, aliased or changed entries."""
    expected = _inventory(files)
    folder = Path(path).absolute()
    try:
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("technical.json package must point to an existing local directory without links.")
        root = os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            _walk(root,"",expected)
        finally:
            os.close(root)
        if expected:
            raise ValueError("manifest.json files lists missing package entries.")
    except OSError as error:
        raise ValueError("technical.json package is unreadable. Verify the directory and access.") from error
    return str(folder.resolve(strict=True))
