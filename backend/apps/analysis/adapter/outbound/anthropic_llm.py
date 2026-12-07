"""Anthropic API 어댑터. 도구를 주지 않고 JSON 스키마로 결과를 받는다."""
import json

import anthropic

from apps.analysis.app.ports.output import LlmClient
from apps.analysis.domain.errors import LlmFailed
from apps.analysis.domain.llm import LlmReply, LlmRequest

_FAILED = "AI 호출에 실패했습니다. 잠시 후 다시 시도해 주세요."


class AnthropicLlm(LlmClient):
    def __init__(self, api_key: str, model: str, client: anthropic.AsyncAnthropic | None = None) -> None:
        self._api_key = api_key
        self._model = model
        self._client = client

    async def generate(self, request: LlmRequest) -> LlmReply:
        if self._client is None:
            if not self._api_key:
                raise LlmFailed("AI 설정이 없어 분석할 수 없습니다.")
            self._client = anthropic.AsyncAnthropic(api_key=self._api_key)
        try:
            async with self._client.messages.stream(
                model=self._model,
                max_tokens=request.max_tokens,
                system=request.system,
                messages=[{"role": "user", "content": request.prompt}],
                output_config={
                    "effort": request.effort,
                    "format": {"type": "json_schema", "schema": request.schema},
                },
            ) as stream:
                message = await stream.get_final_message()
        except anthropic.AnthropicError as error:
            raise LlmFailed(_FAILED) from error

        if message.stop_reason != "end_turn":  # refusal, max_tokens 등은 결과를 쓰지 않는다
            raise LlmFailed(f"AI가 결과를 끝까지 만들지 못했습니다. ({message.stop_reason})")
        try:
            data = json.loads(next(block.text for block in message.content if block.type == "text"))
        except (StopIteration, ValueError) as error:
            raise LlmFailed(_FAILED) from error
        usage = message.usage
        read = usage.input_tokens + (usage.cache_creation_input_tokens or 0) + (usage.cache_read_input_tokens or 0)
        return LlmReply(data=data, input_tokens=read, output_tokens=usage.output_tokens)
