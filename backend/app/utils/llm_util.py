import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

GLM_API_KEY = os.environ.get("GLM_API_KEY", "c36d7dd3df274b41a149a34321fbbcc8.9twoVpOihMcc5ZQS")
GLM_API_URL = os.environ.get("GLM_API_URL", "https://open.bigmodel.cn/api/paas/v4/chat/completions")
GLM_MODEL = os.environ.get("GLM_MODEL", "glm-5.1")
GLM4_AIR_MODEL = os.environ.get("GLM4_AIR_MODEL", "glm-4-air")


class LLMUtil:
    def __init__(self, model_name=None, api_key=None, api_url=None):
        self.model_name = model_name or GLM_MODEL
        self.api_key = api_key or GLM_API_KEY
        self.api_url = api_url or GLM_API_URL
        self.last_error = None
        if not self.api_key:
            print("Warning: GLM_API_KEY is not set. LLM calls will fail.")

    def _build_messages(self, prompt, system_prompt=None):
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return messages

    def _build_headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def _post_chat_completion(self, data, timeout=120, error_label="LLM"):
        self.last_error = None
        try:
            response = requests.post(
                self.api_url,
                headers=self._build_headers(),
                json=data,
                timeout=timeout
            )
            response.raise_for_status()
            response_json = response.json()

            if response_json and response_json.get("choices"):
                message = response_json["choices"][0].get("message", {})
                return (message.get("content") or "").strip()

            print(f"{error_label} response did not contain choices: {response_json}")
            return ""
        except requests.exceptions.Timeout:
            self.last_error = "timeout"
            print(f"Error calling {error_label}: Request timed out.")
            return ""
        except requests.exceptions.RequestException as e:
            self.last_error = str(e)
            print(f"Error calling {error_label}: {e}")
            print(f"Response content: {response.text if 'response' in locals() else 'N/A'}")
            return ""
        except Exception as e:
            self.last_error = str(e)
            print(f"An unexpected error occurred during {error_label} call: {e}")
            return ""

    def get_completion(self, prompt, temperature=0.7, system_prompt=None,
                       max_tokens=8192, thinking_enabled=False):
        """基础调用：等待模型生成完成后一次性返回完整内容。"""
        data = {
            "model": self.model_name,
            "messages": self._build_messages(prompt, system_prompt),
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        if thinking_enabled:
            data["thinking"] = {"type": "enabled"}

        return self._post_chat_completion(data, error_label="LLM")

    def get_glm4_air_completion(self, prompt, temperature=0.7, system_prompt=None,
                                max_tokens=4096):
        """使用 glm-4-air 基础调用，保留默认 GLM-5.1 调用不变。"""
        data = {
            "model": GLM4_AIR_MODEL,
            "messages": self._build_messages(prompt, system_prompt),
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        return self._post_chat_completion(data, error_label="glm-4-air")

    def stream_completion(self, prompt, temperature=0.7, system_prompt=None,
                          max_tokens=8192, thinking_enabled=False):
        """流式调用：逐段 yield 模型返回的增量文本。"""
        data = {
            "model": self.model_name,
            "messages": self._build_messages(prompt, system_prompt),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True
        }

        if thinking_enabled:
            data["thinking"] = {"type": "enabled"}

        try:
            with requests.post(
                self.api_url,
                headers=self._build_headers(),
                json=data,
                stream=True,
                timeout=120
            ) as response:
                response.raise_for_status()
                for raw_line in response.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        continue

                    payload = line[len("data:"):].strip()
                    if payload == "[DONE]":
                        break

                    try:
                        chunk = json.loads(payload)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices") or []
                    if not choices:
                        continue

                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        yield content
        except requests.exceptions.Timeout:
            print("Error calling streaming LLM: Request timed out.")
        except requests.exceptions.RequestException as e:
            print(f"Error calling streaming LLM: {e}")
            print(f"Response content: {response.text if 'response' in locals() else 'N/A'}")
        except Exception as e:
            print(f"An unexpected error occurred during streaming LLM call: {e}")
