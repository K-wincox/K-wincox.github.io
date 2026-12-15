"""Recompute paper-figure retrieval ranks from a frozen, token-indexed feature set."""
from collections import Counter
from pathlib import Path
import csv
import json
import math
import random


HERE = Path(__file__).resolve().parent


def rank_queries(dataset):
    documents = dataset["documents"]
    average_length = sum(doc["length"] for doc in documents) / len(documents)
    frequencies = Counter(term for doc in documents for term in doc["tf"])
    idf = {term: math.log(1 + (len(documents) - count + 0.5) / (count + 0.5))
           for term, count in frequencies.items()}

    def bm25(doc, terms):
        norm = 1.2 * (0.25 + 0.75 * doc["length"] / average_length)
        counts = doc["tf"]
        return math.fsum(idf[term] * 2.2 * counts[term] / (counts[term] + norm)
                         for term in terms if term in counts)

    results = []
    for query in dataset["queries"]:
        terms = set(query["terms"])
        target = query["target"]
        result = {"query": query["id"], "target": target}
        pools = {"overlap": {}, "bm25": {}, "given_paper": {}}
        for doc in documents:
            key = doc["id"]
            pools["overlap"][key] = len(terms.intersection(doc["tf"]))
            pools["bm25"][key] = bm25(doc, terms)
            if key.split("/")[0] == target.split("/")[0]:
                pools["given_paper"][key] = pools["bm25"][key]
        for method, scores in pools.items():
            order = sorted(scores, key=lambda key: (-scores[key], key))
            result[method] = order.index(target) + 1
            result[f"{method}_first"] = order[0]
            result[f"{method}_ties"] = sum(value == scores[order[0]] for value in scores.values())
        results.append(result)
    return results


def summarize(rows):
    groups = {}
    for item in rows:
        groups.setdefault(item["target"].split("/")[0], []).append(item)
    if any(len(group) != 2 for group in groups.values()):
        raise ValueError("Expected two questions per queried paper")
    metrics = {}
    for method in ("overlap", "bm25", "given_paper"):
        metrics[method] = {
            "top1": sum(item[method] == 1 for item in rows),
            "top3": sum(item[method] <= 3 for item in rows),
            "strict_top1": sum(item[method] == 1 and item[method + "_ties"] == 1 for item in rows),
            "ties_at_first": sum(item[method + "_ties"] > 1 for item in rows),
            "both_top1": sum(all(item[method] == 1 for item in group) for group in groups.values())
        }
    differences = [sum(int(item["bm25"] == 1) - int(item["overlap"] == 1)
                       for item in group) / 2 for group in groups.values()]
    generator = random.Random(20261214)
    samples = sorted(sum(generator.choices(differences, k=len(groups))) / len(groups)
                     for repeat in range(10000))
    metrics["top1_change"] = {
        "gains": sum(item["bm25"] == 1 and item["overlap"] != 1 for item in rows),
        "losses": sum(item["bm25"] != 1 and item["overlap"] == 1 for item in rows),
        "percentage_points": round(100 * sum(differences) / len(groups), 1),
        "paired_bootstrap_95_pp": [round(100 * samples[249], 1), round(100 * samples[9749], 1)]
    }
    mistakes = [item for item in rows if item["bm25"] > 1]
    metrics["bm25_misses"] = {
        "other_paper": sum(item["target"].split("/")[0] != item["bm25_first"].split("/")[0]
                           for item in mistakes),
        "same_paper": sum(item["target"].split("/")[0] == item["bm25_first"].split("/")[0]
                          for item in mistakes),
        "fixed_by_given_paper": sum(item["given_paper"] == 1 for item in mistakes)
    }
    return metrics


def main():
    dataset = json.loads((HERE / "features.json").read_text(encoding="utf-8"))
    ranks = rank_queries(dataset)
    summary = summarize(ranks)
    with (HERE / "ranks.csv").open(encoding="utf-8", newline="") as handle:
        reference = list(csv.DictReader(handle))
    for index, row in enumerate(ranks):
        if index >= len(reference) or {key: str(value) for key, value in row.items()} != reference[index]:
            raise SystemExit(f"Rank mismatch for {row['query']}")
    if len(reference) != len(ranks) or len(ranks) != 46 or len(dataset["documents"]) != 122:
        raise SystemExit("Unexpected number of records")
    print(json.dumps(summary, indent=2))
    if json.loads((HERE / "expected.json").read_text(encoding="utf-8")) != summary:
        raise SystemExit("Summary differs from the reference")
    print("Verified all 46 queries, 3 retrieval settings and the grouped bootstrap.")


if __name__ == "__main__":
    main()
