
import csv
from collections import Counter

path = "data/raw/olist_order_reviews_dataset.csv"

review_ids = Counter()
review_pairs = Counter()
order_ids = Counter()

with open(path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        review_ids[row["review_id"]] += 1
        review_pairs[(row["review_id"], row["order_id"])] += 1
        order_ids[row["order_id"]] += 1

print("Total unique review IDs:", len(review_ids))
print("Repeated review IDs:", sum(
    1 for count in review_ids.values() if count > 1))

print("Duplicate (review_id, order_id) pairs:",
      sum(1 for count in review_pairs.values() if count > 1))

print("Orders with multiple reviews:",
      sum(1 for count in order_ids.values() if count > 1))

print("\nExample repeated review IDs:")
for review_id, count in review_ids.items():
    if count > 1:
        print(review_id, "appears", count, "times")
        if sum(1 for c in review_ids.values() if c > 1) >= 5:
            break
