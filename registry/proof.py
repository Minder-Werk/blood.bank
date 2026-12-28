import hashlib


def identity(row):
    return hashlib.sha256('\0'.join(map(str,row)).encode()).hexdigest()
