"""Verifier datasets. Hidden seeds differ from the shipped demo seed on purpose.

Kinds:
  hidden  - API suite primary dataset (books 101-103, printings 201-206, errata 301-318)
  volume  - 1,000-errata dataset used by the volume API and UI checks
"""

CATEGORIES = ["文学", "科普", "少儿"]
DEMO_PASSWORD = "yebooks-demo"


def _user(uid: int, username: str, display: str, role: str) -> dict:
    return {
        "id": uid,
        "username": username,
        "password": DEMO_PASSWORD,
        "displayName": display,
        "role": role,
        "createdAt": "2026-01-02T08:00:00Z",
    }


def _printing(pid: int, book_id: int, number: int, pages: int, trim: str, paper: str, status: str, created: str, locked: str | None = None, base: int | None = None) -> dict:
    return {
        "id": pid,
        "bookId": book_id,
        "printingNo": number,
        "pages": pages,
        "trimSize": trim,
        "paper": paper,
        "status": status,
        "lockedAt": locked,
        "createdAt": created,
        "basePrintingId": base,
    }


def _erratum(eid: int, book_id: int, page: int, line: int, old: str, new: str, category: str, status: str, created: str, applied_printing: int | None = None, applied_at: str | None = None, reject_reason: str | None = None) -> dict:
    return {
        "id": eid,
        "bookId": book_id,
        "pageNo": page,
        "lineNo": line,
        "oldText": old,
        "newText": new,
        "category": category,
        "note": "",
        "status": status,
        "rejectReason": reject_reason,
        "createdBy": "editor1",
        "reviewedBy": None if status == "pending" else "editor2",
        "reviewedAt": None if status == "pending" else created,
        "createdAt": created,
        "appliedAt": applied_at,
        "appliedInPrintingId": applied_printing,
    }


def hidden_dataset() -> dict:
    users = [
        _user(11, "editor1", "闻溪", "editor"),
        _user(12, "editor2", "程砚", "editor"),
        _user(13, "chief", "陆见川", "chief"),
        _user(14, "chief2", "顾南乔", "chief"),
        _user(15, "printops", "秦默", "print_ops"),
    ]
    books = [
        {"id": 101, "title": "雾中灯塔", "author": "岑野", "isbn": "978-7-0011-2001-2", "category": "文学", "createdAt": "2026-01-05T08:00:00Z"},
        {"id": 102, "title": "织巢鸟的冬天", "author": "向晚", "isbn": "978-7-0011-2002-9", "category": "科普", "createdAt": "2026-01-08T08:00:00Z"},
        {"id": 103, "title": "河流拐弯的地方", "author": "苏禾", "isbn": "978-7-0011-2003-6", "category": "少儿", "createdAt": "2026-01-12T08:00:00Z"},
    ]
    printings = [
        _printing(201, 101, 1, 240, "148x210", "胶版纸", "locked", "2026-01-10T09:00:00Z", "2026-01-20T09:00:00Z"),
        _printing(202, 101, 2, 256, "148x210", "胶版纸", "draft", "2026-02-02T09:00:00Z", None, 201),
        _printing(203, 101, 3, 264, "152x228", "轻型纸", "draft", "2026-03-02T09:00:00Z", None, 202),
        _printing(204, 102, 1, 320, "152x228", "轻型纸", "locked", "2026-01-12T09:00:00Z", "2026-01-25T09:00:00Z"),
        _printing(205, 102, 2, 328, "152x228", "轻型纸", "draft", "2026-02-12T09:00:00Z", None, 204),
        _printing(206, 102, 2, 328, "152x228", "轻型纸", "draft", "2026-02-15T09:00:00Z", None, None),
    ]
    errata = [
        _erratum(301, 101, 10, 2, "旧塔的灯号每夜只亮三次", "旧塔的灯号每夜亮足五次", "fact", "accepted", "2026-01-11T08:00:00Z", 201, "2026-01-18T10:00:00Z"),
        _erratum(302, 101, 18, 5, "海雾在水面上缓慢聚拢", "海雾在水面上缓慢聚拢起来", "typo", "accepted", "2026-01-12T08:00:00Z", 201, "2026-01-18T10:00:00Z"),
        _erratum(303, 101, 12, 3, "守塔人每天记录潮位两次", "守塔人每天记录潮位三次", "fact", "accepted", "2026-02-10T08:00:00Z", None, None),
        _erratum(304, 101, 30, 7, "船名被写成了两个字", "船名应为三个字", "typo", "accepted", "2026-02-11T08:00:00Z", None, None),
        _erratum(305, 101, 52, 1, "风向北偏东", "风向北偏西", "fact", "pending", "2026-02-14T08:00:00Z", None, None),
        _erratum(306, 101, 64, 4, "图二应放在第七页", "图二应放在第九页", "layout", "rejected", "2026-02-15T08:00:00Z", None, None, "插图编号核对无误，维持原版"),
        _erratum(307, 101, 45, 2, "灯芯需要每周修剪", "灯芯需要每日修剪", "fact", "pending", "2026-02-16T08:00:00Z", None, None),
        _erratum(308, 101, 45, 6, "脚注排在页脚右侧", "脚注改排页脚左侧", "layout", "accepted", "2026-02-17T08:00:00Z", None, None),
        _erratum(317, 101, 88, 2, "后记的落款年份写错", "后记的落款年份更正", "typo", "accepted", "2026-02-18T08:00:00Z", None, None),
        _erratum(318, 101, 12, 9, "段首缩进两格", "段首缩进一格", "layout", "pending", "2026-02-19T08:00:00Z", None, None),
        _erratum(309, 102, 22, 1, "织巢鸟用草茎编巢", "织巢鸟用草茎和羽毛编巢", "fact", "accepted", "2026-01-14T08:00:00Z", 204, "2026-01-22T10:00:00Z"),
        _erratum(310, 102, 40, 3, "雄鸟负责收集材料", "雄鸟负责收集枯草", "typo", "accepted", "2026-02-05T08:00:00Z", None, None),
        _erratum(311, 102, 58, 2, "雏鸟在雨季前离巢", "雏鸟在雨季到来时离巢", "other", "rejected", "2026-02-06T08:00:00Z", None, None, "与作者确认保留原称谓"),
        _erratum(312, 102, 70, 5, "巢的平均深度约二十厘米", "巢的平均深度约二十五厘米", "fact", "pending", "2026-02-07T08:00:00Z", None, None),
        _erratum(316, 102, 88, 4, "附录列出观察地点", "附录列出观察地点与年份", "fact", "accepted", "2026-02-08T08:00:00Z", None, None),
        _erratum(313, 103, 15, 2, "木牌挂在河岸左边", "木牌挂在河岸右边", "layout", "accepted", "2026-01-15T08:00:00Z", None, None),
        _erratum(314, 103, 33, 4, "河流拐弯后变宽", "河流拐弯后变窄", "fact", "pending", "2026-01-16T08:00:00Z", None, None),
        _erratum(315, 103, 47, 1, "渡船一天往返六次", "渡船一天往返四次", "typo", "rejected", "2026-01-17T08:00:00Z", None, None, "儿童版保留口语表达"),
    ]
    return {"categories": CATEGORIES, "users": users, "books": books, "printings": printings, "errata": errata}


VOLUME_BOOK_ID = 201
VOLUME_PRINTING_ID = 401
VOLUME_ERRATA_COUNT = 1000
VOLUME_CATEGORY_CYCLE = ["typo", "fact", "layout", "other"]


def volume_dataset() -> dict:
    users = [
        _user(11, "editor1", "闻溪", "editor"),
        _user(12, "editor2", "程砚", "editor"),
        _user(13, "chief", "陆见川", "chief"),
        _user(14, "printops", "秦默", "print_ops"),
    ]
    books = [{"id": VOLUME_BOOK_ID, "title": "千页校样", "author": "校雠小组", "isbn": "978-7-0012-3001-4", "category": "文学", "createdAt": "2026-04-01T08:00:00Z"}]
    printings = [_printing(VOLUME_PRINTING_ID, VOLUME_BOOK_ID, 1, 500, "185x260", "铜版纸", "draft", "2026-04-02T09:00:00Z")]
    errata = []
    for i in range(VOLUME_ERRATA_COUNT):
        remainder = i % 5
        if remainder in (0, 1):
            status = "accepted"
        elif remainder in (2, 3):
            status = "pending"
        else:
            status = "rejected"
        day = 1 + (i % 28)
        errata.append(
            _erratum(
                1001 + i,
                VOLUME_BOOK_ID,
                1 + (i % 50),
                1 + (i % 20),
                f"校样原文第{i + 1}条",
                f"校样改文第{i + 1}条",
                VOLUME_CATEGORY_CYCLE[i % 4],
                status,
                f"2026-04-{day:02d}T08:00:00Z",
                None,
                None,
                "统一校样口径，不改" if status == "rejected" else None,
            )
        )
    return {"categories": CATEGORIES, "users": users, "books": books, "printings": printings, "errata": errata}


def build_dataset(kind: str) -> dict:
    if kind == "hidden":
        return hidden_dataset()
    if kind == "volume":
        return volume_dataset()
    raise SystemExit(f"unknown dataset kind: {kind}")

