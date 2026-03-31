from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

# 生成私钥
private_key = ed25519.Ed25519PrivateKey.generate()

# 导出私钥 PEM
private_pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
)

# 导出公钥 PEM
public_key = private_key.public_key()
public_pem = public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
)

with open("ed25519-private.pem", "wb") as f:
    f.write(private_pem)

with open("ed25519-public.pem", "wb") as f:
    f.write(public_pem)

print("已生成:")
print(" - ed25519-private.pem")
print(" - ed25519-public.pem")