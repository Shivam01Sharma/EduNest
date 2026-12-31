import datetime as dt
from zoneinfo import ZoneInfo


def school_today() -> dt.date:
    """Today where the schools are, whatever the server's own time zone is."""
    return dt.datetime.now(ZoneInfo("Asia/Kolkata")).date()
