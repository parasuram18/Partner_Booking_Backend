from users.jwt import custom_decode_handler


def get_role_from_token(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None
    token = auth_header.split(' ')[1]
    payload = custom_decode_handler(token)

    return payload.get('role')

def has_special_char(password):
    return not password.isalnum()
def has_upper(password):
    has_capital = any(char.isupper() for char in password)
    return has_capital

def is_strong_password(psword):
    password=str(psword)
    if len(password)>=8 and has_special_char(password) and has_upper(password):
        return password
    return False