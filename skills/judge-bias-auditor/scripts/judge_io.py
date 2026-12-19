"""Exclusive creation and atomic replacement. Kept local so this skill installs independently."""
import os
import tempfile
from pathlib import Path
from typing import Iterable, Union


def preflight(target: Path, inputs: Iterable[Path], force: bool) -> None:
    for source in inputs:
        if source is not None and (source.resolve() == target.resolve() or
                                   (target.exists() and target.samefile(source))):
            raise ValueError(f"output aliases input: {source}")
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError(f"expected regular output file: {target}")
    if target.exists() and not force:
        raise FileExistsError(f"{target} exists, choose another path or use --force")


def publish(target: Path, body: Union[str, bytes], force: bool = False,
            inputs: Iterable[Path] = ()) -> None:
    preflight(target, inputs, force)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
    staging = Path(handle.name)
    try:
        with handle:
            payload = body.encode("utf-8") if isinstance(body, str) else body
            handle.write(payload)
        if force:
            os.replace(staging, target)
        else:
            # Exclusive publication even if another writer raced the preflight.
            try:
                os.link(staging, target)
            except FileExistsError:
                raise
            except OSError:
                # exFAT and some shares lack links. Only creation is atomic here.
                flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
                fd = os.open(target, flags, 0o600)
                try:
                    with os.fdopen(fd, "wb") as output:
                        output.write(payload)
                except BaseException:
                    target.unlink(missing_ok=True)
                    raise
    finally:
        staging.unlink(missing_ok=True)
