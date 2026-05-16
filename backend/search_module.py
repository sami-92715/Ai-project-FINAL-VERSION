from rank_bm25 import BM25Okapi
from rapidfuzz import process, fuzz
import numpy as np

def search_suggestions(query, corpus, top_n=7):
    """
    Hybrid search: 60% Fuzzy, 40% BM25
    corpus is a list of strings
    """
    if not corpus:
        return []
        
    # BM25
    tokenized_corpus = [doc.lower().split() for doc in corpus]
    bm25 = BM25Okapi(tokenized_corpus)
    tokenized_query = query.lower().split()
    bm25_scores = bm25.get_scores(tokenized_query)
    # Normalize BM25
    bm25_scores = np.maximum(bm25_scores, 0)
    if np.max(bm25_scores) > 0:
        bm25_scores = bm25_scores / np.max(bm25_scores)
    
    # Fuzzy
    fuzzy_results = process.extract(query, corpus, scorer=fuzz.WRatio, limit=len(corpus))
    # map fuzzy results back to original indices to combine with bm25
    fuzzy_scores = np.zeros(len(corpus))
    for res in fuzzy_results:
        idx = res[2]
        fuzzy_scores[idx] = res[1] / 100.0
        
    # Combine scores (Fallback to purely fuzzy if database is tiny)
    if len(corpus) <= 2:
        combined_scores = fuzzy_scores
    else:
        combined_scores = (0.6 * fuzzy_scores) + (0.4 * bm25_scores)
    
    # Get top_n
    top_indices = np.argsort(combined_scores)[::-1][:top_n]
    
    results = []
    for idx in top_indices:
        if combined_scores[idx] > 0.1: # Threshold
            results.append({
                "value": corpus[idx],
                "confidence": round(combined_scores[idx] * 100, 1)
            })
            
    return results
