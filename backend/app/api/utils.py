import math


def paginate_info(total: int, page: int, size: int) -> dict:
    """Shared pagination metadata for all list endpoints."""
    return {
        "total": total,
        "page": page,
        "size": size,
        "pages": math.ceil(total / size) if size else 0,
    }
