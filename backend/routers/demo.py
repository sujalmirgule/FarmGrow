"""Compatibility access helpers after demo-mode removal.

No routes, credentials, tokens or demo records remain. Existing workflow query code
uses these helpers while historical `is_demo` columns are retained for migrations.
"""
from sqlalchemy import true


def same_world(_column, _member):
    return true()


def guard_demo(_member, _target_is_demo: bool) -> None:
    return None