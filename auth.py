"""Shared admin password check for the command-line billing app."""

import getpass
import hmac
import os

from config import load_local_env

load_local_env()


def authenticate_admin():
    expected = os.environ.get("BILLING_ADMIN_PASSWORD", "")
    if not expected:
        print("Admin password is not configured.")
        print("Add BILLING_ADMIN_PASSWORD to the local .env file.")
        return False

    entered = getpass.getpass("Enter admin password: ")
    if not hmac.compare_digest(entered, expected):
        print("Incorrect password. Admin access denied.")
        return False
    return True
