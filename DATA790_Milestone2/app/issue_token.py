"""Operator CLI: python -m app.issue_token --sub alice --role trainer --doc-ids 2,3"""
import argparse

from .auth import issue_token
from .config import Settings

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sub", required=True)
    ap.add_argument("--role", required=True, choices=["public", "coach", "staff", "trainer"])
    ap.add_argument("--doc-ids", default="", help="comma-separated; trainers only")
    ap.add_argument("--ttl", type=int, default=3600, help="seconds")
    a = ap.parse_args()
    ids = [d for d in a.doc_ids.split(",") if d]
    print(issue_token(Settings.from_env(), a.sub, a.role, ids, a.ttl))
