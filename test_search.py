import sys
import os
sys.path.append(os.path.abspath("backend"))

from search_module import search_suggestions

corpus = ["Abdul Sami"]

print("Test 1: 'Abdul Sami'")
print(search_suggestions("Abdul Sami", corpus))

print("\nTest 2: 'abdul sami'")
print(search_suggestions("abdul sami", corpus))
