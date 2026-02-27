from flask import request


def get_pagination_params(default_limit: int = 25, max_limit: int = 100) -> tuple[int, int]:
    """Extract and validate pagination parameters from query string."""
    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1

    try:
        limit = min(max_limit, max(1, int(request.args.get("limit", default_limit))))
    except (TypeError, ValueError):
        limit = default_limit

    offset = (page - 1) * limit
    return offset, limit


def paginate(items: list, offset: int, limit: int) -> dict:
    total = len(items)
    page_items = items[offset: offset + limit]
    return {
        "items": page_items,
        "total": total,
        "offset": offset,
        "limit": limit,
        "has_more": (offset + limit) < total,
    }
