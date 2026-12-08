from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc)


def is_aligned(value: datetime, minutes: int) -> bool:
    return value.second == 0 and value.microsecond == 0 and value.minute % minutes == 0
