#!/usr/bin/env python3
import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
import base64

def generate_correct_ed25519_keys():
    """生成 WinSparkle 兼容的 Ed25519 密钥对"""
    
    os.makedirs("./private", exist_ok=True)
    
    # 生成私钥
    private_key = ed25519.Ed25519PrivateKey.generate()
    
    # 保存私钥
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    with open("./private/ed25519_private.pem", "wb") as f:
        f.write(private_pem)
    
    # 关键：获取原始32字节公钥（不是OpenSSH格式）
    public_key = private_key.public_key()
    public_raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    
    # Base64编码
    public_key_b64 = base64.b64encode(public_raw).decode('utf-8')
    
    with open("./private/ed25519_public.txt", "w") as f:
        f.write(public_key_b64)
    
    print("✅ 正确的 Ed25519 密钥对生成成功!")
    print(f"🔑 公钥 (复制到代码中): {public_key_b64}")
    
    return private_key, public_key_b64

if __name__ == "__main__":
    private_key, public_key_b64 = generate_correct_ed25519_keys()