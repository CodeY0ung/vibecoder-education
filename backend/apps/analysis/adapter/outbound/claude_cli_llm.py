"""개발용: 이 컴퓨터에 로그인된 Claude Code를 헤드리스(`claude -p`)로 부른다. 배포에는 쓰지 않는다.

분석 대상 코드는 믿을 수 없는 입력이므로 도구, MCP, 설정, 훅, 스킬을 모두 끄고 빈 폴더에서 실행한다.
그래도 Claude Code는 계정 이메일과 실행 환경 정보를 프롬프트에 붙이며(2.1.337에서 확인) 끌 수 없다.
남의 저장소를 분석하면 결과에 섞일 수 있으므로 본인 개발에만 쓴다.
"""
import asyncio
import json
import logging
import shutil
import subprocess
import tempfile

from apps.analysis.app.ports.output import LlmClient
from apps.analysis.domain.errors import LlmFailed
from apps.analysis.domain.llm import LlmReply, LlmRequest

_ISOLATION = (
    "--safe-mode", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
    "--disable-slash-commands", "--no-session-persistence",
)
logger = logging.getLogger(__name__)
_FAILED = "AI 호출에 실패했습니다. Claude Code 로그인 상태를 확인해 주세요."


class ClaudeCliLlm(LlmClient):
    def __init__(self, model: str, command: tuple[str, ...] = ()) -> None:
        self._model = model
        self._command = command

    async def generate(self, request: LlmRequest) -> LlmReply:
        command = self._command
        if not command:
            found = shutil.which("claude")
            if not found:
                raise LlmFailed("claude 명령을 찾을 수 없습니다.")
            command = (found,)
        arguments = [
            *command, "-p",
            "--model", self._model,
            "--effort", request.effort,
            "--output-format", "json",
            "--system-prompt", request.system,
            "--json-schema", json.dumps(request.schema, ensure_ascii=False),
            *_ISOLATION,
        ]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
            # 서버의 이벤트 루프 종류에 상관없이 돌도록 스레드에서 기다린다
            process = subprocess.Popen(
                arguments, cwd=empty, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
            )
            running = asyncio.ensure_future(asyncio.to_thread(process.communicate, request.prompt.encode("utf-8")))
            try:
                output, _ = await asyncio.shield(running)
            except asyncio.CancelledError:
                process.kill()
                await asyncio.wait([running])
                raise
        return self._reply(process.returncode, output)

    def _reply(self, returncode: int, output: bytes) -> LlmReply:
        try:
            body = json.loads(output.decode("utf-8"))
            data = body.get("structured_output")
            usage = body.get("usage") or {}
        except (ValueError, AttributeError) as error:
            raise LlmFailed(_FAILED) from error
        if body.get("stop_reason") == "refusal":
            raise LlmFailed("AI가 결과를 끝까지 만들지 못했습니다. (refusal)")
        if returncode != 0 or body.get("is_error") or not isinstance(data, dict):
            raise LlmFailed(_FAILED)
        if (body.get("num_turns") or 0) > 2:  # 보통은 2번. 더 많으면 안에서 다시 물은 것이고 입력 토큰이 겹쳐 세어진다
            logger.info("llm turns=%s", body.get("num_turns"))
        read = sum(usage.get(key) or 0 for key in
                   ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        return LlmReply(data=data, input_tokens=read, output_tokens=usage.get("output_tokens") or 0)
