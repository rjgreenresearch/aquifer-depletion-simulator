"""Compound Depletion Index."""
import numpy as np

def compute_cdi(scores, weights=None):
    if weights is None: weights = [1.0]*len(scores)
    cdi = 1.0
    for d,w in zip(scores,weights): cdi *= (1+d*w)
    return cdi
