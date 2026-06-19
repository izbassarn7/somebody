"""Runtime config from environment / .env."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    bot_token: str = ""
    db_url: str = "sqlite+aiosqlite:///hsk.db"
    anthropic_api_key: str = ""
    enrich_model: str = "claude-haiku-4-5-20251001"  # cheap model, facts fed in
    enrich_rate_delay: float = 1.0  # seconds to pause between enrichment API calls

    # data files
    cedict_path: str = "bot/data/cedict.u8"
    mmah_path: str = "bot/data/mmah.txt"
    tatoeba_path: str = "bot/data/tatoeba_cmn_eng.tsv"

    # open HSK 1-4 word lists (one simplified word per line; first column used)
    hsk1_path: str = "bot/data/hsk1.txt"
    hsk2_path: str = "bot/data/hsk2.txt"
    hsk3_path: str = "bot/data/hsk3.txt"
    hsk4_path: str = "bot/data/hsk4.txt"
    # word frequency list, most-frequent first (one word per line). Optional:
    # if the file is absent, frequency_rank stays 0.
    freq_path: str = "bot/data/freq.txt"

    @property
    def hsk_paths(self) -> dict[int, str]:
        """HSK level -> word-list path, in ascending level order."""
        return {
            1: self.hsk1_path,
            2: self.hsk2_path,
            3: self.hsk3_path,
            4: self.hsk4_path,
        }


settings = Settings()
