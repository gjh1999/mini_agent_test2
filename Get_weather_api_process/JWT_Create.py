import jwt
import time

# 读取私钥
with open("ed25519-private.pem", "rb") as f:
    private_key = f.read()

now = int(time.time())

payload = {
    "sub": "29E48PW8A5",
    "iat": now - 30,
    "exp": now + 3600
}

headers = {
    "alg": "EdDSA",
    "kid": "TMWDY8HRKA"
}

token = jwt.encode(
    payload,
    private_key,
    algorithm="EdDSA",
    headers=headers
)

print(token)