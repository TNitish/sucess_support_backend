from abc import ABC, abstractmethod
from typing import Dict, List, Tuple
from django.conf import settings
import openai
import anthropic
import google.generativeai as genai

class AIProviderInterface(ABC):
    @abstractmethod
    def generate_response(self, messages: List[Dict], system_prompt: str, **kwargs) -> Tuple[str, Dict]:
        """Return (response_text, metadata)"""
        pass


class OpenAIProvider(AIProviderInterface):
    def __init__(self, model="gpt-4o", temperature=0.7, max_tokens=1000):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_response(self, messages, system_prompt, **kwargs):
        openai_messages = [{"role": "system", "content": system_prompt}]
        for msg in messages:
            role = "user" if msg["sender"] == "user" else "assistant"
            openai_messages.append({"role": role, "content": msg["content"]})
        response = self.client.chat.completions.create(
            model=self.model,
            messages=openai_messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **kwargs
        )
        text = response.choices[0].message.content
        metadata = {
            "model": self.model,
            "tokens": response.usage.total_tokens,
            "finish_reason": response.choices[0].finish_reason,
        }
        return text, metadata


class AnthropicProvider(AIProviderInterface):
    def __init__(self, model="claude-3-sonnet-20240229", temperature=0.7, max_tokens=1000):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_response(self, messages, system_prompt, **kwargs):
        anthropic_messages = []
        for msg in messages:
            role = "user" if msg["sender"] == "user" else "assistant"
            anthropic_messages.append({"role": role, "content": msg["content"]})
        response = self.client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=anthropic_messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **kwargs
        )
        text = response.content[0].text
        metadata = {
            "model": self.model,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
            "finish_reason": response.stop_reason,
        }
        return text, metadata


class GeminiProvider(AIProviderInterface):
    def __init__(self, model="gemini-1.5-pro", temperature=0.7, max_tokens=1000):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(model)
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_response(self, messages, system_prompt, **kwargs):
        # Gemini doesn't have system prompt; we prepend it.
        full_prompt = f"{system_prompt}\n\n"
        for msg in messages:
            role = "user" if msg["sender"] == "user" else "model"
            full_prompt += f"{role}: {msg['content']}\n"
        response = self.model.generate_content(
            full_prompt,
            generation_config={"temperature": self.temperature, "max_output_tokens": self.max_tokens}
        )
        text = response.text
        metadata = {
            "model": self.model,
            "tokens": getattr(response, 'usage_metadata', {}).get('total_token_count', 0),
            "finish_reason": "stop",
        }
        return text, metadata