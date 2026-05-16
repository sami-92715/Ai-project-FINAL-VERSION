import sys
import os
sys.path.append(os.path.abspath("backend"))

from search_module import search_suggestions
from rank_bm25 import BM25Okapi
from rapidfuzz import process, fuzz
import numpy as np

query = "Abdul Sami"
corpus = ["Abdul Sami", "John Doe", "Another Person"]

tokenized_corpus = [doc.lower().split() for doc in corpus]
bm25 = BM25Okapi(tokenized_corpus)
tokenized_query = query.lower().split()
bm25_scores = bm25.get_scores(tokenized_query)

print("BM25 Scores:", bm25_scores)

fuzzy_results = process.extract(query, corpus, scorer=fuzz.WRatio, limit=len(corpus))
print("Fuzzy Results:", fuzzy_results)

fuzzy_scores = np.zeros(len(corpus))
for res in fuzzy_results:
    idx = corpus.index(res[0])
    fuzzy_scores[idx] = res[1] / 100.0
    
print("Fuzzy Scores:", fuzzy_scores)
print("Combined Scores:", (0.6 * fuzzy_scores) + (0.4 * bm25_scores))
