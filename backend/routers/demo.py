"""Route-free compatibility predicates after demo removal."""
from sqlalchemy import true


def same_world(_column, _member):
    return true()


def guard_demo(_member, _target_is_demo: bool) -> None:
    return None
