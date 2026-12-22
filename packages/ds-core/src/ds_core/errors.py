"""Exceptions that are expected and shown to the user without a traceback."""


class DsError(Exception):
    """Invalid configuration, invalid data or a violated pipeline precondition."""
