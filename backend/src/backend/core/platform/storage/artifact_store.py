"""Artifact store (d16 §4, §8 step 3): step outputs in S3-compatible object storage (MinIO locally).

With ``ARTIFACT_STORE=local`` (the default) nothing is copied: steps pass file paths under ``RUNTIME_PATH`` as before,
which works when every worker shares that folder. With ``ARTIFACT_STORE=s3`` each finished step's outputs are also
uploaded under ``runs/<execution>/<node>/<output>/``, and a worker that lacks an input's files downloads them into
``RUNTIME_PATH/cache/artifacts`` before the step runs.

Commit protocol: the files are uploaded first and ``MANIFEST.json`` (each file's relative path, size and sha256) last.
An artifact without a manifest is incomplete and is never read; downloads are checked against the manifest.
"""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

logger = logging.getLogger(__name__)

MANIFEST = "MANIFEST.json"
CHUNK = 1024 * 1024


class ArtifactStoreError(RuntimeError):
    """An artifact could not be stored or read (missing, incomplete or corrupt)."""


class ArtifactStore(Protocol):
    def put(self, local: Path, prefix: str) -> str:
        """Upload a file or folder under ``prefix`` and commit it; returns its URI."""
        ...

    def open_local(self, uri: str) -> Path:
        """A local path with the artifact's content (downloaded once, then cached)."""
        ...


class LocalArtifactStore:
    """Files stay where the step wrote them; nothing to upload or download."""

    def put(self, local: Path, prefix: str) -> str:
        return str(local)

    def open_local(self, uri: str) -> Path:
        return Path(uri)


@dataclass
class S3Location:
    bucket: str
    prefix: str

    @classmethod
    def parse(cls, uri: str) -> S3Location:
        if not uri.startswith("s3://"):
            raise ArtifactStoreError(f"Not an s3:// URI: {uri}")
        bucket, _, prefix = uri.removeprefix("s3://").partition("/")
        if not bucket or not prefix:
            raise ArtifactStoreError(f"An artifact URI needs a bucket and a prefix: {uri}")
        return cls(bucket, prefix.rstrip("/"))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _files(local: Path) -> Iterator[tuple[Path, str]]:
    if local.is_file():
        yield local, local.name
        return
    for path in sorted(local.rglob("*")):
        if path.is_file() and not path.is_symlink():
            yield path, path.relative_to(local).as_posix()


def _safe_relative(name: str) -> str:
    """A manifest entry must stay inside the artifact folder (the bucket is not trusted to be well-formed)."""
    rel = PurePosixPath(name)
    if not name or rel.is_absolute() or ".." in rel.parts or "\\" in name:
        raise ArtifactStoreError(f"Unsafe file name in artifact manifest: {name!r}")
    return rel.as_posix()


class S3ArtifactStore:
    """S3 API (MinIO, AWS S3, Ceph RGW, R2). ``client`` is a boto3 S3 client; tests pass a fake."""

    def __init__(self, client: Any, bucket: str, cache_dir: Path) -> None:
        self.client = client
        self.bucket = bucket
        self.cache_dir = cache_dir
        self._bucket_checked = False

    def _ensure_bucket(self) -> None:
        if self._bucket_checked:
            return
        from botocore.exceptions import ClientError

        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            logger.info("Creating artifact bucket %s", self.bucket)
            self.client.create_bucket(Bucket=self.bucket)
        self._bucket_checked = True

    def put(self, local: Path, prefix: str) -> str:
        if not local.exists():
            raise ArtifactStoreError(f"Nothing to upload at {local}")
        self._ensure_bucket()
        prefix = prefix.strip("/")
        entries = []
        for path, rel in _files(local):
            self.client.upload_file(str(path), self.bucket, f"{prefix}/{rel}")
            entries.append({"path": rel, "size": path.stat().st_size, "sha256": _sha256(path)})
        manifest = {
            "kind": "file" if local.is_file() else "dir",
            "files": entries,
            "created_at": datetime.now(UTC).isoformat(),
        }
        self.client.put_object(
            Bucket=self.bucket,
            Key=f"{prefix}/{MANIFEST}",
            Body=json.dumps(manifest).encode(),
            ContentType="application/json",
        )
        uri = f"s3://{self.bucket}/{prefix}"
        logger.info("Stored %d file(s) from %s as %s", len(entries), local, uri)
        return uri

    def _manifest(self, loc: S3Location) -> dict[str, Any]:
        from botocore.exceptions import ClientError

        try:
            body = self.client.get_object(Bucket=loc.bucket, Key=f"{loc.prefix}/{MANIFEST}")["Body"].read()
        except ClientError as exc:
            raise ArtifactStoreError(
                f"s3://{loc.bucket}/{loc.prefix} has no {MANIFEST}: the upload did not finish or it was deleted"
            ) from exc
        manifest = json.loads(body)
        if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list):
            raise ArtifactStoreError(f"s3://{loc.bucket}/{loc.prefix}/{MANIFEST} is not a valid manifest")
        return manifest

    def open_local(self, uri: str) -> Path:
        loc = S3Location.parse(uri)
        target = self.cache_dir / hashlib.sha256(uri.encode()).hexdigest()[:24]
        done = target / ".complete"
        if done.exists():
            return self._entry(target, json.loads(done.read_text()))
        manifest = self._manifest(loc)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix="download-", dir=self.cache_dir))
        try:
            content = staging / "content"
            for entry in manifest["files"]:
                rel = _safe_relative(str(entry.get("path", "")))
                dest = content / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                self.client.download_file(loc.bucket, f"{loc.prefix}/{rel}", str(dest))
                if _sha256(dest) != entry.get("sha256"):
                    raise ArtifactStoreError(f"{uri}/{rel} does not match its manifest checksum")
            (staging / ".complete").write_text(json.dumps(manifest))
            if target.exists():
                shutil.rmtree(target)
            staging.rename(target)
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        logger.info("Downloaded %s to %s", uri, target)
        return self._entry(target, manifest)

    @staticmethod
    def _entry(target: Path, manifest: dict[str, Any]) -> Path:
        content = target / "content"
        files = manifest.get("files") or []
        if manifest.get("kind") == "file" and len(files) == 1:
            return content / _safe_relative(str(files[0]["path"]))
        return content


_STORE: ArtifactStore | None = None


def get_artifact_store() -> ArtifactStore:
    """The configured store (one per process)."""
    global _STORE
    if _STORE is None:
        from backend.core.platform.config import settings

        if settings.ARTIFACT_STORE == "s3":
            import boto3

            client = boto3.client(
                "s3",
                endpoint_url=settings.S3_ENDPOINT_URL or None,
                region_name=settings.S3_REGION,
                aws_access_key_id=settings.S3_ACCESS_KEY_ID or None,
                aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY or None,
            )
            _STORE = S3ArtifactStore(client, settings.S3_BUCKET, Path(settings.RUNTIME_PATH) / "cache" / "artifacts")
        else:
            _STORE = LocalArtifactStore()
    return _STORE


def reset_artifact_store() -> None:
    """Forget the cached store (tests, settings changes)."""
    global _STORE
    _STORE = None
