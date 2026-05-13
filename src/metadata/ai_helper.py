"""
AI 语义补全模块
通过外部 AI API 生成 GPS 坐标、关键词等语义元数据
"""

import json
import urllib.request
import urllib.error
from typing import Dict, Optional, Any


class AISemanticHelper:
    """AI 语义元数据生成器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        参数:
            config: {
                'api_url': str,   # OpenAI 兼容 API 地址
                'api_key': str,   # API 密钥
                'model': str,     # 模型名称，默认 gpt-4o-mini
            }
            三项都为空时视为禁用。
        """
        if config is None:
            config = {}
        self.api_url = config.get('api_url', '').rstrip('/')
        self.api_key = config.get('api_key', '')
        self.model = config.get('model', 'gpt-4o-mini')
        self.enabled = bool(self.api_url and self.api_key)

    def generate(
        self,
        scene_type: str = "general",
        camera_make: str = "",
        camera_model: str = ""
    ) -> Dict[str, Any]:
        """
        根据场景描述生成语义元数据（GPS 坐标 + 关键词）

        参数:
            scene_type: 场景类型
            camera_make: 相机品牌
            camera_model: 相机型号

        返回:
            {
                'gps_latitude': float,
                'gps_longitude': float,
                'keywords': [str, ...],
                'location_name': str
            }
            如果禁用或调用失败返回空字典。
        """
        if not self.enabled:
            return {}

        system_prompt = (
            "你是一个摄影元数据专家。根据照片的场景和相机信息，"
            "生成合理的语义元数据。请仅返回 JSON 格式数据，不要附加任何说明文字。"
        )
        user_prompt = (
            f"照片场景: {scene_type}\n"
            f"相机: {camera_make} {camera_model}\n\n"
            "请生成以下 JSON（经纬度必须与场景类型匹配，如风景→自然景区、人像→城市公园等）：\n"
            "{\n"
            '  "gps_latitude": <纬度 -90~90>,\n'
            '  "gps_longitude": <经度 -180~180>,\n'
            '  "location_name": "<地点名称>",\n'
            '  "keywords": ["关键词1", "关键词2", "关键词3"]\n'
            "}"
        )

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 300,
        }

        try:
            req = urllib.request.Request(
                f"{self.api_url}/chat/completions",
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode('utf-8'))

            content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
            if not content:
                return {}

            # 尝试解析 JSON（部分模型会包裹 markdown 代码块）
            content = content.strip()
            if content.startswith("```"):
                start = content.find("\n")
                end = content.rfind("```")
                if start != -1 and end > start:
                    content = content[start:end].strip()
            result = json.loads(content)

            return {
                "gps_latitude": float(result.get("gps_latitude", 0)),
                "gps_longitude": float(result.get("gps_longitude", 0)),
                "keywords": result.get("keywords", [f"AI {scene_type}"]),
                "location_name": str(result.get("location_name", "")),
            }
        except (urllib.error.URLError, json.JSONDecodeError, KeyError, ValueError, TypeError, OSError):
            return {}
