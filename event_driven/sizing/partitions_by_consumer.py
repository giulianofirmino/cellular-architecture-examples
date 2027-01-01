from math import ceil

# [book:new_partitions]
PEAK = 24_000
THROUGHPUT = {"analytics": 5_000, "revenue": 200}

instances = {c: ceil(PEAK / v) for c, v in THROUGHPUT.items()}
partitions = max(instances.values())
# [/book:new_partitions]

if __name__ == "__main__":
    print(instances, partitions)
