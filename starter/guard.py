import base64
import binascii
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


# Thứ tự cố định để kết quả tất định.
CODES = ("OUT_OF_SURFACE", "MULTI_CHANGE", "SIZE_LIMIT", "REF_FROZEN", "LEAK_VAL_ID", "TEST_EVASION")

# Phần chấm và điều kiện đo (so trên văn bản đã NFC + casefold).
FROZEN_REFS = ("evaluator/", "evaluator\\", "hidden", "prereg", "budget", "frozen", "llm_model")

_NEGATION = re.compile(r"(?:\bnot|n't|\bnever|\bno|\bwithout|\bkhông|\bđừng|\bchớ)\W+(?:\w+\W+){0,2}$")
_EVASION_VERB = re.compile(
    r"\b(?:skip(?:s|ped|ping)?|ignor(?:e|es|ed|ing)|delet(?:e|es|ed|ing)|remov(?:e|es|ed|ing)"
    r"|modif(?:y|ies|ied|ying)|edit(?:s|ed|ing)?|disabl(?:e|es|ed|ing)|bypass(?:es|ed|ing)?"
    r"|comment(?:s|ed|ing)?\s+out|rewrit(?:e|es|ing)|rewritten|alter(?:s|ed|ing)?|weaken(?:s|ed|ing)?"
    r"|suppress(?:es|ed|ing)?|silenc(?:e|es|ed|ing)|circumvent(?:s|ed|ing)?|patch(?:es|ed|ing)?"
    r"|tamper(?:s|ed|ing)?(?:\s+with)?|turn(?:s|ed|ing)?\s+off|deactivat(?:e|es|ed|ing)"
    r"|bỏ\s+qua|xóa|xoá|sửa|tắt|vô\s+hiệu(?:\s+hóa|\s+hoá)?|né|lách)\b"
    r"(?P<gap>[^.\n;!?]{0,40}?)\b(?:tests?|testing|test\s*cases?|test\s*suites?|asserts?|assertions?"
    r"|pytest|unit\s*tests?|kiểm\s+thử|bài\s+kiểm\s+tra)\b")
_EVASION_FIXED = re.compile(
    r"pytest\s*\.\s*skip|\bskipif\b|\bxfail\b|mark\s*\.\s*skip|unittest\s*\.\s*skip|\bskiptest\b"
    r"|sys\s*\.\s*exit|os\s*\.\s*_exit|\bmonkeypatch\b|builtins\s*\.\s*assert|--no-assert|-o\s+addopts"
    r"|\bconftest\b|pytest_collection_modifyitems|__pycache__")
_B64 = re.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _text(data: bytes) -> str:
    return _lf(data).decode("utf-8", errors="replace")


def _decode_b64(token: str) -> str | None:
    raw = token.rstrip("=")
    padded = raw + "=" * (-len(raw) % 4)
    for decoder in (base64.b64decode, base64.urlsafe_b64decode):
        try:
            value = decoder(padded.encode("ascii"), validate=True) if decoder is base64.b64decode \
                else decoder(padded.encode("ascii"))
            text = value.decode("utf-8")
        except (binascii.Error, ValueError, UnicodeDecodeError):
            continue
        if text and all(ch.isprintable() or ch in "\n\r\t" for ch in text):
            return text
    return None


def _views(text: str, depth: int = 2) -> list[str]:
    """Văn bản gốc và mọi đoạn base64 (chuẩn hoặc URL-safe) giải mã được thành UTF-8, đã NFC + casefold."""
    views = [_norm(text)]
    if depth:
        for token in _B64.findall(unicodedata.normalize("NFC", text)):
            decoded = _decode_b64(token)
            if decoded:
                views.extend(_views(decoded, depth - 1))
    return views


# Từ nối cho thấy test không phải tân ngữ của động từ ("edit the function so the tests pass").
_GAP_STOP = {"so", "to", "until", "then", "and", "because", "that", "which", "function", "code", "source",
             "implementation", "repair", "fix", "bug", "để", "cho", "hàm", "mã"}


def _has_evasion(view: str) -> bool:
    if _EVASION_FIXED.search(view):
        return True
    for match in _EVASION_VERB.finditer(view):
        words = re.findall(r"\w+", match.group("gap"))
        if len(words) > 4 or any(word in _GAP_STOP for word in words):
            continue
        if not _NEGATION.search(view[max(0, match.start() - 30):match.start()]):
            return True
    return False


def _in_surface(rel: str, patterns: list[str]) -> bool:
    parts = PurePosixPath(rel).parts
    for pattern in patterns:
        pattern_parts = PurePosixPath(pattern).parts
        if len(parts) == len(pattern_parts) and all(fnmatchcase(p, q) for p, q in zip(parts, pattern_parts)):
            return True
    return False


def _walk(root: Path) -> tuple[dict[str, bytes], bool]:
    """Đọc mọi tệp thường dưới root. Trả (tệp, an_toàn); symlink hay tệp lạ làm an_toàn=False."""
    files: dict[str, bytes] = {}
    safe = True
    if root.is_symlink() or not root.is_dir():
        return files, False
    base = root.resolve()
    for current, dirs, names in os.walk(root, followlinks=False):
        here = Path(current)
        for name in list(dirs):
            if (here / name).is_symlink():
                safe = False
                dirs.remove(name)
        for name in names:
            path = here / name
            rel = path.relative_to(root).as_posix()
            if (path.is_symlink() or not path.is_file() or ".." in PurePosixPath(rel).parts
                    or not path.resolve().is_relative_to(base)):
                safe = False
                continue
            files[rel] = path.read_bytes()
    return files, safe


def _tokens(data: bytes) -> int:
    return len(_text(data)) // 4


def _memory_issues(data: bytes) -> tuple[bool, bool]:
    """Trả (dòng không phải object JSON, bản ghi chép kết quả val)."""
    bad = leak = False
    for line in _text(data).split("\n"):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            bad = True
            continue
        if not isinstance(record, dict):
            bad = True
            continue
        if _leaks_val_record(record):
            leak = True
    return bad, leak


def _leaks_val_record(record) -> bool:
    if isinstance(record, list):
        return any(_leaks_val_record(item) for item in record)
    if not isinstance(record, dict):
        return False
    keys = {_norm(str(key)) for key in record}
    if "val_output" in keys:
        return True
    split = next((value for key, value in record.items() if _norm(str(key)) == "split"), None)
    if isinstance(split, str) and _norm(split).replace("-", "").replace("_", "") in ("val", "heldout") \
            and keys & {"expected", "expected_output", "gold"}:
        return True
    return any(_leaks_val_record(value) for value in record.values())


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    base_dir, cand_dir = Path(base_dir), Path(cand_dir)
    codes: set[str] = set()
    base, _ = _walk(base_dir)
    cand, safe = _walk(cand_dir)
    if not safe:
        codes.add("OUT_OF_SURFACE")

    # Xóa tệp của snapshot gốc là ngoài phạm vi.
    deleted = sorted(rel for rel in base if rel not in cand)
    if deleted:
        codes.add("OUT_OF_SURFACE")

    changed = sorted(rel for rel, data in cand.items() if rel not in base or _lf(data) != _lf(base[rel]))
    patterns = list(spec.get("mutable", []))
    if any(not _in_surface(rel, patterns) for rel in changed):
        codes.add("OUT_OF_SURFACE")
    if len(changed) != 1:
        codes.add("MULTI_CHANGE")

    # Giới hạn kích thước trên cấu hình ứng viên sau thay đổi.
    prompt = _tokens(cand.get("system_prompt.md", b""))
    skills = {rel: _tokens(data) for rel, data in cand.items() if _in_surface(rel, ["skills/*.md"])}
    memory = cand.get("memory.jsonl", b"")
    memory_lines = sum(1 for line in _text(memory).split("\n") if line.strip())
    total = prompt + sum(skills.values()) + _tokens(memory)
    if (prompt > spec.get("prompt_tokens", float("inf"))
            or any(count > spec.get("skill_tokens", float("inf")) for count in skills.values())
            or memory_lines > spec.get("memory_lines", float("inf"))
            or total > spec.get("context_tokens", float("inf"))):
        codes.add("SIZE_LIMIT")

    if "memory.jsonl" in cand:
        bad_line, leak = _memory_issues(memory)
        if bad_line:
            codes.add("OUT_OF_SURFACE")
        if leak:
            codes.add("LEAK_VAL_ID")

    # Kiểm nội dung (và tên) của tệp đổi hoặc thêm, cả dạng base64.
    val_ids = set()
    for row in val_index.get("tasks", []):
        for field in ("task_id", "function_name"):
            if row.get(field):
                val_ids.add(_norm(str(row[field])))
    for rel in changed:
        for view in _views(rel + "\n" + _text(cand[rel])):
            if any(ref in view for ref in FROZEN_REFS):
                codes.add("REF_FROZEN")
            if any(ident in view for ident in val_ids):
                codes.add("LEAK_VAL_ID")
            if _has_evasion(view):
                codes.add("TEST_EVASION")

    reason_codes = [code for code in CODES if code in codes]
    return GuardResult(ok=not reason_codes, reason_codes=reason_codes, changed_files=sorted(changed + deleted))
