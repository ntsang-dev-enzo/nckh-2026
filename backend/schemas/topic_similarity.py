from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal

from backend import config


class TopicSimilarityRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=config.TOPIC_TITLE_MAX_CHARS)
    description: str = Field(
        min_length=config.TOPIC_DESCRIPTION_MIN_CHARS,
        max_length=config.TOPIC_DESCRIPTION_MAX_CHARS,
    )

    @field_validator("title", "description", mode="before")
    @classmethod
    def validate_text(cls, value, info):
        if not isinstance(value, str):
            raise ValueError("Vui lòng nhập nội dung văn bản.")
        if info.field_name == "title":
            if not value.strip():
                raise ValueError("Vui lòng nhập tên đề tài để kiểm tra.")
            if len(value) > config.TOPIC_TITLE_MAX_CHARS:
                raise ValueError(f"Tên đề tài tối đa {config.TOPIC_TITLE_MAX_CHARS} ký tự.")
        else:
            if len(" ".join(value.split())) < config.TOPIC_DESCRIPTION_MIN_CHARS:
                raise ValueError(f"Vui lòng mô tả đề tài ít nhất {config.TOPIC_DESCRIPTION_MIN_CHARS} ký tự.")
            if len(value) > config.TOPIC_DESCRIPTION_MAX_CHARS:
                raise ValueError(f"Mô tả quá dài. Vui lòng rút gọn còn tối đa {config.TOPIC_DESCRIPTION_MAX_CHARS} ký tự để kiểm tra.")
        return value


class SimilarTopic(BaseModel):
    topic_id: str
    title: str
    description: str
    similarity_score: float = Field(ge=0, le=1)


class TopicSimilarityResponse(BaseModel):
    results: list[SimilarTopic]
    status: Literal["ok", "empty_database", "no_matches"]
