"""사용 지표와 관리자의 환경 설정. 이우영 담당."""
from pydantic_settings import BaseSettings


class AdminSettings(BaseSettings):
    metrics_db: str = ""  # 사용 지표 파일. 비우면 backend/data/metrics.sqlite3
    llm_input_price: float = 0.10  # 100만 토큰당 달러. 관리자 화면의 비용 추정에만 쓴다 (Haiku 5.5 기준)
    llm_output_price: float = 0.50
    admin_users: str = ""  # 관리자 화면을 볼 사용자 id. 쉼표로 구분 (예: github:12345)
