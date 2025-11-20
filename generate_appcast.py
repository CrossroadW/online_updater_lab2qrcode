#!/usr/bin/env python3
import os
import base64
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

def load_config():
    """加载环境配置 - 强制所有字段"""
    load_dotenv()
    
    required_vars = {
        "APP_NAME": os.getenv("APP_NAME"),
        "BASE_URL": os.getenv("BASE_URL"),
        "EXE_FILE": os.getenv("EXE_FILE"),
        "OUTPUT_FILE": os.getenv("OUTPUT_FILE"),
        "VERSION": os.getenv("VERSION"),
        "PRIVATE_KEY_FILE": os.getenv("PRIVATE_KEY_FILE")
    }
    
    # 检查所有必需变量
    missing_vars = []
    for var_name, var_value in required_vars.items():
        if not var_value:
            missing_vars.append(var_name)
    
    if missing_vars:
        raise ValueError(f"缺少必要的环境变量: {', '.join(missing_vars)}")
    
    return {
        "app_name": required_vars["APP_NAME"],
        "base_url": required_vars["BASE_URL"],
        "exe_file": required_vars["EXE_FILE"],
        "output_file": required_vars["OUTPUT_FILE"],
        "version": required_vars["VERSION"],
        "private_key_file": required_vars["PRIVATE_KEY_FILE"]
    }

def load_private_key(private_key_file):
    """加载私钥"""
    if not os.path.exists(private_key_file):
        raise FileNotFoundError(f"私钥文件不存在: {private_key_file}")
    
    with open(private_key_file, "rb") as f:
        private_key = serialization.load_pem_private_key(f.read(), password=None)
    
    return private_key

def generate_winsparkle_signature(private_key, file_path):
    """为 WinSparkle 生成正确的 Ed25519 签名"""
    with open(file_path, "rb") as f:
        file_data = f.read()
    
    # WinSparkle 可能需要特定的哈希处理
    # 方法1：直接签名文件内容（标准方式）
    signature = private_key.sign(file_data)
    
    # 或者方法2：先计算 SHA256 哈希再签名（某些实现需要）
    # sha256_hash = hashlib.sha256(file_data).digest()
    # signature = private_key.sign(sha256_hash)
    
    # Base64 编码签名
    signature_b64 = base64.b64encode(signature).decode('utf-8')
    
    return signature_b64


def validate_version(version):
    """验证版本号格式"""
    if not version:
        raise ValueError("版本号不能为空")
    
    # 简单的版本号格式检查
    parts = version.split('.')
    if len(parts) < 2:
        raise ValueError(f"版本号格式错误: {version}，应该类似 1.0.0")
    
    for part in parts:
        if not part.isdigit():
            raise ValueError(f"版本号包含非数字字符: {version}")

def validate_url(url):
    """验证URL格式"""
    if not url:
        raise ValueError("URL不能为空")
    
    if not (url.startswith('http://') or url.startswith('https://')):
        raise ValueError(f"URL必须以 http:// 或 https:// 开头: {url}")

def generate_appcast():
    """生成 appcast.xml - 强制所有字段和签名"""
    
    try:
        # 加载配置
        config = load_config()
        
        # 验证配置
        validate_version(config["version"])
        validate_url(config["base_url"])
        
        # 检查文件是否存在
        exe_path = Path(config["exe_file"])
        if not exe_path.exists():
            raise FileNotFoundError(f"安装包文件不存在: {config['exe_file']}")
        
        # 获取文件信息
        file_size = exe_path.stat().st_size
        if file_size == 0:
            raise ValueError(f"安装包文件为空: {config['exe_file']}")
        
        current_time = datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0800")
        
        # 强制生成签名
        private_key = load_private_key(config["private_key_file"])
        signature = generate_winsparkle_signature(private_key, config["exe_file"])
        
        # 生成 XML 内容
        appcast_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle" version="2.0">
<channel>
    <title>{config["app_name"]} Updates</title>
    <link>{config["base_url"]}/download/latest</link>
    <description>{config["app_name"]} Automatic Updates</description>
    <language>en</language>
    <item>
        <title>{config["app_name"]} Version {config["version"]}</title>
        <sparkle:releaseNotesLink>{config["base_url"]}/release-notes.html</sparkle:releaseNotesLink>
        <pubDate>{current_time}</pubDate>
        <enclosure 
            url="{config["base_url"]}/download/latest"
            sparkle:version="{config["version"]}"
            sparkle:shortVersionString="{config["version"]}"
            sparkle:edSignature="{signature}"
            length="{file_size}"
            type="application/octet-stream" />
    </item>
</channel>
</rss>'''
        
        # 写入文件
        output_path = Path(config["output_file"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(appcast_content)
        
        print("✅ appcast.xml 生成成功!")
        print(f"📁 文件: {config['output_file']}")
        print(f"📦 版本: {config['version']}")
        print(f"📊 大小: {file_size} 字节")
        print(f"🔐 签名: {signature[:20]}...")
        print(f"🌐 地址: {config['base_url']}/appcast.xml")
        
        return True
        
    except Exception as e:
        print(f"❌ 生成失败: {e}")
        print("\n💡 请检查以下内容:")
        print("1. .env 文件是否存在且包含所有必需变量")
        print("2. 安装包文件是否存在且不为空")
        print("3. 私钥文件是否存在")
        print("4. 版本号和URL格式是否正确")
        return False

if __name__ == "__main__":
    success = generate_appcast()
    sys.exit(0 if success else 1)