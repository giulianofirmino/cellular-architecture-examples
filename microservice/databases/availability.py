from dataclasses import dataclass


# [book:db_availability]
def in_series(*availabilities: float) -> float:
    total = 1.0
    for d in availabilities:
        total *= d
    return total


def in_parallel(availability: float, copies: int) -> float:
    return 1 - (1 - availability) ** copies


SERVICE, DATABASE, API_MANAGEMENT = 0.9995, 0.999, 0.999

database_shared = in_series(SERVICE, DATABASE)
purchase_with_api = in_series(SERVICE, DATABASE, API_MANAGEMENT)
database_replicated = in_series(SERVICE, in_parallel(DATABASE, 2))
# [/book:db_availability]


# [book:db_criticality]
@dataclass(frozen=True)
class Criticality:
    level: int
    slo: float
    rpo: str
    rto: str
    segregation: str
    replication: str


CRITICALITY = {
    "ticket_purchase": Criticality(1, 0.9995, "zero", "minutes", "dedicated instance",
                                    "synchronous replica in another zone, automatic failover"),
    "movie_management": Criticality(2, 0.999, "minutes", "< 1 hour", "dedicated instance",
                                 "asynchronous replica"),
    "point_accrual": Criticality(3, 0.99, "24 hours", "< 1 day", "schema in a shared instance",
                                  "daily backup"),
}
# [/book:db_criticality]
