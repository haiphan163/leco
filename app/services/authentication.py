from app.db.errors import EntityDoesNotExist
from app.db.repositories.users import UserRepository


def check_username_is_taken(repo: UserRepository, username: str) -> bool:
    try:
        repo.get_user_by_username(username=username)
    except EntityDoesNotExist:
        return False

    return True


def check_email_is_taken(repo: UserRepository, email: str) -> bool:
    try:
        repo.get_user_by_email(email=email)
    except EntityDoesNotExist:
        return False

    return True
