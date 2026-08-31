from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from typing import Any
from uuid import uuid4

from app.schemas import CaseRecord, CaseStage, DocumentVersion, TaskRecord, TaskStatus


def _now() -> datetime:
    return datetime.now(timezone.utc)


class MemoryStore:
    def __init__(self) -> None:
        self._cases: dict[str, CaseRecord] = {}
        self._tasks: dict[str, TaskRecord] = {}
        self._idem: dict[str, str] = {}
        self._lock = Lock()

    def create_case(self, title: str, intake: str) -> CaseRecord:
        cid = "C" + uuid4().hex[:8].upper()
        rec = CaseRecord(
            id=cid,
            title=title,
            stage=CaseStage.INTAKE,
            intake_text=intake,
            created_at=_now(),
            updated_at=_now(),
        )
        with self._lock:
            self._cases[cid] = rec
        return rec

    def list_cases(self) -> list[CaseRecord]:
        return sorted(self._cases.values(), key=lambda c: c.updated_at, reverse=True)

    def get_case(self, cid: str) -> CaseRecord | None:
        return self._cases.get(cid)

    def save_case(self, rec: CaseRecord) -> CaseRecord:
        rec.updated_at = _now()
        with self._lock:
            self._cases[rec.id] = rec
        return rec

    def add_document(self, rec: CaseRecord, doc_type: str, payload: dict[str, Any], by: str = "ai") -> None:
        ver = 1 + max([d.version for d in rec.documents if d.doc_type == doc_type], default=0)
        rec.documents.append(
            DocumentVersion(doc_type=doc_type, version=ver, created_at=_now(), created_by=by, payload=payload)
        )

    def get_idempotent(self, key: str) -> TaskRecord | None:
        tid = self._idem.get(key)
        return self._tasks.get(tid) if tid else None

    def put_task(self, rec: TaskRecord, idem: str | None = None) -> TaskRecord:
        with self._lock:
            self._tasks[rec.task_id] = rec
            if idem:
                self._idem[idem] = rec.task_id
        return rec

    def get_task(self, tid: str) -> TaskRecord | None:
        return self._tasks.get(tid)


store = MemoryStore()
