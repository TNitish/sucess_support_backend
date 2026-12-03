"""
Custom DRF throttling that supports multi-unit time periods.

Standard DRF only supports:  <n>/s, <n>/m, <n>/h, <n>/d
This class also supports:    <n>/15m, <n>/30s, <n>/2h, <n>/7d, etc.
"""

from rest_framework.throttling import ScopedRateThrottle


class FlexibleScopedRateThrottle(ScopedRateThrottle):
    """
    ScopedRateThrottle that supports multi-unit periods.

    Supported rate formats:
        '5/s'    -> 5 per second
        '10/m'   -> 10 per minute
        '100/h'  -> 100 per hour
        '1000/d' -> 1000 per day
        '5/15m'  -> 5 per 15 minutes
        '10/30s' -> 10 per 30 seconds
        '200/2h' -> 200 per 2 hours
        '50/7d'  -> 50 per 7 days
    """

    def parse_rate(self, rate):
        if rate is None:
            return (None, None)

        try:
            num_str, period = rate.split("/")
            num_requests = int(num_str)
        except (ValueError, AttributeError):
            # Fall back to DRF default for safety
            return super().parse_rate(rate)

        multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400}

        # period must end with a valid unit char
        if not period or period[-1] not in multipliers:
            # Not a valid format -> let DRF handle (and raise if invalid)
            return super().parse_rate(rate)

        unit = period[-1]
        value_part = period[:-1]           # digits before the unit char
        value = int(value_part) if value_part else 1

        duration = value * multipliers[unit]
        return (num_requests, duration)