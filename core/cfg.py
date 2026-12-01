from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class St(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = ""
    bot_username: str = "lampvpn_bot"
    admins: str = ""
    support_url: str = "https://t.me/lampvpn_sup"
    log_level: str = "INFO"
    tz: str = "Europe/Moscow"

    domain: str = "lampvpn.example"
    webapp_url: str = "https://app.lampvpn.example"
    webapp_origin: str = "https://app.lampvpn.example"
    api_url: str = "http://api:8080"
    api_host: str = "0.0.0.0"
    api_port: int = 8080
    api_secret: str = ""
    api_rate: int = 60
    api_window: int = 60

    db_host: str = "postgres"
    db_port: int = 5432
    db_name: str = "lampvpn"
    db_user: str = "lampvpn"
    db_pass: str = ""
    db_pool: int = 10
    db_echo: int = 0

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0
    redis_pass: str = ""

    mz_url: str = "http://marzban:8000"
    mz_user: str = "admin"
    mz_pass: str = ""
    mz_inbound: str = "vless-reality"
    mz_hy2: str = "hy2"
    mz_flow: str = "xtls-rprx-vision"
    mz_sub_host: str = "sub.lampvpn.example"
    mz_sub_path: str = "/sub"
    mz_timeout: int = 15
    mz_retry: int = 3
    mz_node_max: int = 350

    yk_shop: str = ""
    yk_key: str = ""
    yk_return: str = "https://t.me/lampvpn_bot"
    yk_vat: int = 1

    cp_token: str = ""
    cp_api: str = "https://pay.crypt.bot/api"
    cp_asset: str = "USDT"

    price_cur: str = "RUB"
    ref_pct: int = 20
    job_every: int = 600
    job_warn: str = "3,1"

    @property
    def ids(self) -> list[int]:
        return [int(v) for v in self.admins.replace(" ", "").split(",") if v]

    @property
    def ds(self) -> str:
        return (
            f"postgresql+asyncpg://{quote_plus(self.db_user)}:{quote_plus(self.db_pass)}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def rs(self) -> str:
        a = f":{quote_plus(self.redis_pass)}@" if self.redis_pass else ""
        return f"redis://{a}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def wr(self) -> list[int]:
        return [int(v) for v in self.job_warn.replace(" ", "").split(",") if v]

    @property
    def sb(self) -> str:
        return f"https://{self.mz_sub_host}{self.mz_sub_path}"


@lru_cache
def gs() -> St:
    return St()


cfg = gs()
