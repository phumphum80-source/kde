"""
KDE AI Client
Deepseek API (메인) + Ollama (폴백) 통합 클라이언트
Tech Spec Appendix F - AI Prompt Contract
"""
import os
import json
from openai import OpenAI


class AIClient:
    """
    Deepseek API를 기본으로 사용하고,
    실패 시 로컬 Ollama로 폴백하는 통합 클라이언트
    """

    def __init__(self):
        self.deepseek_key = os.getenv("DEEPSEEK_API_KEY", "")
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "deepseek-r1:7b")
        self.deepseek_model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

        # Deepseek API 클라이언트 (OpenAI 호환)
        self._deepseek = OpenAI(
            api_key=self.deepseek_key,
            base_url="https://api.deepseek.com",
        ) if self.deepseek_key else None

        # Ollama 클라이언트 (OpenAI 호환 API)
        self._ollama = OpenAI(
            api_key="ollama",
            base_url=f"{self.ollama_url}/v1",
        )

    def chat(self, system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
        """AI 호출. Deepseek 실패 시 Ollama 폴백."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        kwargs = {"model": self.deepseek_model, "messages": messages, "max_tokens": 1500}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        # 1순위: Deepseek API
        if self._deepseek:
            try:
                resp = self._deepseek.chat.completions.create(**kwargs)
                return resp.choices[0].message.content.strip()
            except Exception as e:
                print(f"[AIClient] Deepseek 실패, Ollama로 폴백: {e}")

        # 2순위: Ollama 로컬
        try:
            kwargs["model"] = self.ollama_model
            if json_mode:
                kwargs.pop("response_format", None)
            resp = self._ollama.chat.completions.create(**kwargs)
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"[AIClient] Ollama도 실패: {e}")
            return ""

    def parse_json(self, text: str) -> dict:
        """JSON 파싱 (안전하게)"""
        try:
            return json.loads(text)
        except Exception:
            # JSON 블록만 추출 시도
            import re
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except Exception:
                    pass
        return {}
