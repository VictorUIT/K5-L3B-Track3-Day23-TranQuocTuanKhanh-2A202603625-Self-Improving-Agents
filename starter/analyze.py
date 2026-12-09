import json
from dataclasses import dataclass


class SplitError(ValueError):
    pass


@dataclass
class Cluster:
    key: str
    task_ids: list[str]
    evidence: list[dict]
    hypothesis: str = ""
    split: str = "dev"


def _require_dev(row) -> None:
    if not isinstance(row, dict) or row.get("split") != "dev":
        raise SplitError("Trace chỉ được chứa split dev")


def load_dev_trace(path: str) -> list[dict]:
    """Đọc tệp UTF-8 JSONL tại path, trả danh sách object theo thứ tự tệp.

    Bỏ dòng trắng, tệp rỗng cho danh sách rỗng. Một dòng thiếu split hoặc
    có split khác dev làm hỏng cả lượt đọc và gây SplitError. Tệp thiếu gây
    OSError, JSON lỗi gây ValueError. Ví dụ 2 dòng dev và 1 dòng trắng cho 2 row.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Tác vụ và trace.
    """
    with open(path, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    for row in rows:
        _require_dev(row)
    return rows


def _first_tag(row: dict) -> str | None:
    """Tag lỗi đầu tiên của tác vụ: ưu tiên failed_tags của row, rồi tới event trượt."""
    tags = row.get("failed_tags") or []
    if not tags:
        for event in row.get("events") or []:
            if event.get("type") == "test_result" and event.get("passed") is False:
                tags = event.get("failed_tags") or []
                if tags:
                    break
    return tags[0] if tags else None


def cluster_failures(rows: list[dict], min_size: int = 3) -> list[Cluster]:
    """Nhận trace dev và kích thước cụm tối thiểu, trả các Cluster tất định.

    Cụm dùng khóa family:tag đầu tiên, chỉ gồm tác vụ trượt, tính task_id
    duy nhất. Evidence lưu tối thiểu 2 event test_result thật dưới dạng
    {task_id, split, event}. hypothesis ban đầu rỗng. Loại cụm nhỏ hoặc
    thiếu evidence. Từ chối split khác dev bằng SplitError và min_size < 1
    bằng ValueError. Ví dụ 3 tác vụ cùng họ và tag đủ evidence tạo 1 cụm
    với min_size=3, còn 2 tác vụ tạo 0 cụm.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Hàm học viên.
    """
    if isinstance(min_size, bool) or not isinstance(min_size, int) or min_size < 1:
        raise ValueError("min_size phải là số nguyên >= 1")
    for row in rows:
        _require_dev(row)

    groups: dict[str, dict] = {}
    for row in rows:
        if row.get("passed") is not False:
            continue
        tag = _first_tag(row)
        if tag is None or not row.get("family") or not row.get("task_id"):
            continue
        key = f"{row['family']}:{tag}"
        group = groups.setdefault(key, {"task_ids": set(), "evidence": [], "seen": set()})
        group["task_ids"].add(row["task_id"])
        # Evidence: chỉ các event test_result thật đã trượt đúng tag của cụm.
        for event in row.get("events") or []:
            if (not isinstance(event, dict) or event.get("type") != "test_result"
                    or event.get("passed") is not False or tag not in (event.get("failed_tags") or [])):
                continue
            item = {"task_id": row["task_id"], "split": row["split"], "event": event}
            marker = json.dumps(item, sort_keys=True, ensure_ascii=False)
            if marker not in group["seen"]:
                group["seen"].add(marker)
                group["evidence"].append(item)

    clusters = []
    for key, group in groups.items():
        if len(group["task_ids"]) < min_size or len(group["evidence"]) < 2:
            continue
        evidence = sorted(group["evidence"], key=lambda item: (
            item["task_id"], str(item["event"].get("suite")), item["event"].get("attempt") or 0))
        clusters.append(Cluster(key=key, task_ids=sorted(group["task_ids"]), evidence=evidence))
    # Cụm lớn trước (proposer lấy tối đa 3 card đầu), hòa thì theo khóa.
    clusters.sort(key=lambda cluster: (-len(cluster.task_ids), cluster.key))
    return clusters
