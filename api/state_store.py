from __future__ import annotations

import json
import os
import tempfile
from typing import Any, Dict, List, Optional

try:
    import redis as redis_lib
except Exception:  # pragma: no cover
    redis_lib = None


class BaseStateStore:
    def append_event(self, stream: str, record: Dict[str, Any]) -> None:
        raise NotImplementedError

    def read_events(self, stream: str, limit: int = 100) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def write_doc(self, name: str, data: Any) -> None:
        raise NotImplementedError

    def read_doc(self, name: str) -> Any:
        raise NotImplementedError

    def health(self) -> Dict[str, Any]:
        raise NotImplementedError


class FileStateStore(BaseStateStore):
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def _stream_path(self, stream: str) -> str:
        return os.path.join(self.base_dir, f"{stream}.jsonl")

    def _doc_path(self, name: str) -> str:
        return os.path.join(self.base_dir, f"{name}.json")

    def append_event(self, stream: str, record: Dict[str, Any]) -> None:
        path = self._stream_path(stream)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_events(self, stream: str, limit: int = 100) -> List[Dict[str, Any]]:
        path = self._stream_path(stream)
        if not os.path.exists(path):
            return []

        rows: List[Dict[str, Any]] = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
        return rows[-limit:]

    def write_doc(self, name: str, data: Any) -> None:
        path = self._doc_path(name)
        fd, tmp_path = tempfile.mkstemp(prefix="aiops_", suffix=".json", dir=self.base_dir)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    def read_doc(self, name: str) -> Any:
        path = self._doc_path(name)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def health(self) -> Dict[str, Any]:
        return {
            "backend": "file",
            "base_dir": self.base_dir,
            "writable": os.access(self.base_dir, os.W_OK),
        }


class RedisStateStore(BaseStateStore):
    def __init__(self, redis_url: str):
        if redis_lib is None:
            raise RuntimeError("redis package is not installed")
        self.redis_url = redis_url
        self.client = redis_lib.from_url(redis_url, decode_responses=True)

    def append_event(self, stream: str, record: Dict[str, Any]) -> None:
        self.client.rpush(f"aiops:stream:{stream}", json.dumps(record, ensure_ascii=False))

    def read_events(self, stream: str, limit: int = 100) -> List[Dict[str, Any]]:
        raw = self.client.lrange(f"aiops:stream:{stream}", -limit, -1)
        rows: List[Dict[str, Any]] = []
        for item in raw:
            try:
                rows.append(json.loads(item))
            except Exception:
                continue
        return rows

    def write_doc(self, name: str, data: Any) -> None:
        self.client.set(f"aiops:doc:{name}", json.dumps(data, ensure_ascii=False))

    def read_doc(self, name: str) -> Any:
        raw = self.client.get(f"aiops:doc:{name}")
        if not raw:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None

    def health(self) -> Dict[str, Any]:
        pong = self.client.ping()
        return {
            "backend": "redis",
            "redis_url": self.redis_url,
            "ping": bool(pong),
        }


def build_state_store(
    backend: str = "file",
    base_dir: str = "/var/lib/aiops",
    redis_url: str = "redis://ml-redis:6379/0",
) -> BaseStateStore:
    if backend == "redis":
        return RedisStateStore(redis_url=redis_url)
    return FileStateStore(base_dir=base_dir)
