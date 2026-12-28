"""Reviewer-only comparison rules for the synthetic Night Ferry check."""


def shift_four(pier, sprite):
    return pier - len(sprite["rows"][0]) + 4


def fixed_51(pier, sprite):
    return pier - sprite["left"] - 51


def reference(pier, sprite):
    return pier - max(len(row.rstrip(".")) for row in sprite["rows"])
