class EntityDoesNotExist(Exception):
    """Raised when entity was not found in database."""


class NotAuthorized(Exception):
    """Raised when a user tries to access a resource they do not own."""
