from __future__ import annotations


class WithoutAvailableRegion(Exception):
    ...

# [book:geolocation_routing]
PREFERENCES = {
    "south":      ["south", "southeast", "northeast"],
    "southeast":  ["southeast", "south", "northeast"],
    "northeast": ["northeast", "southeast", "south"],
}

class ByRegion:
    def __init__(self, locate, health):
        self.locate = locate
        self.health = health

    def choose(self, ip_customer: str) -> str:
        for region in PREFERENCES[self.locate(ip_customer)]:
            if self.health.no_ar(region):
                return region
        raise WithoutAvailableRegion()
# [/book:geolocation_routing]
