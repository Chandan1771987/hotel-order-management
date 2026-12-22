import os

from django.core.management.utils import get_random_secret_key


def saved_secret_key(path):
    """The key kept in this file. The first call makes one, so every install has its own."""
    try:
        handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        key = path.read_text().strip()
        if not key:
            raise RuntimeError(f'{path} is empty. Delete it to make a new key.') from None
        return key
    with os.fdopen(handle, 'w') as file:
        key = get_random_secret_key()
        file.write(key)
    return key
