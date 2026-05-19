#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI API Key 测试脚本
"""

import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
API_ENDPOINT = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
MODEL = "qwen3-max-preview"

def test_api_key():
    """测试 API Key 是否有效"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": "你好，请回复'API Key正常'，只需要回复这四个字。"
            }
        ],
        "max_tokens": 100
    }

    print("=" * 50)
    print("AI API Key 测试")
    print("=" * 50)
    print()
    print("API Endpoint: " + API_ENDPOINT)
    print("Model: " + MODEL)
    print("API Key: " + API_KEY[:10] + "..." + API_KEY[-4:])
    print()

    try:
        response = requests.post(
            API_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=30
        )

        print("状态码: " + str(response.status_code))
        print()

        if response.status_code == 200:
            result = response.json()
            print("[OK] API Key 正常!")
            print()
            print("响应内容:")
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0]['message']['content']
                print("AI回复: " + content)
        else:
            print("[ERROR] API Key 可能有问题")
            print()
            error_info = response.json() if response.content else {}
            print("错误信息: " + str(error_info))

    except requests.exceptions.Timeout:
        print("[ERROR] 请求超时，请检查网络连接")
    except requests.exceptions.ConnectionError:
        print("[ERROR] 无法连接到API服务，请检查网络或API地址")
    except Exception as e:
        print("[ERROR] 发生错误: " + str(e))

if __name__ == '__main__':
    test_api_key()
