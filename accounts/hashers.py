from django.contrib.auth.hashers import BCryptPasswordHasher


class DeviseBCryptHasher(BCryptPasswordHasher):
    """Checks passwords saved by the old Rails app, which only used the first 72 bytes."""

    def encode(self, password, salt):
        if isinstance(password, str):
            password = password.encode()
        encoded = self._load_library().hashpw(password[:72], salt)
        return f'{self.algorithm}${encoded.decode("ascii")}'
