# [book:new_topics]
PARTITIONS = {"A": 4, "B": 16, "C": 32}
instances = max(PARTITIONS.values())

instance_topics = [[t for t, p in PARTITIONS.items() if i < p] for i in range(instances)]
# [/book:new_topics]

if __name__ == "__main__":
    print(instance_topics[0], instance_topics[4], instance_topics[16])
