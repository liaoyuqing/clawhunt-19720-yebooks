MAX_PAGE_SIZE = 200


def clamp_page_size(page_size: int) -> int:
    return max(1, min(page_size, MAX_PAGE_SIZE))


def paginate(items: list, page: int, page_size: int) -> tuple[list, int, int]:
    effective = clamp_page_size(page_size)
    total = len(items)
    start = (page - 1) * effective
    return items[start:start + effective], total, effective
