from langchain.chat_models import init_chat_model

from app.conf.app_config import app_config


def create_chat_model(
    model: str,
    model_provider: str,
    api_key: str,
    base_url: str,
    temperature: float,
):
    """Build a chat model instance without failing import when api_key is unset."""
    kwargs: dict = {
        "model": model,
        "model_provider": model_provider,
        "api_key": api_key or "EMPTY",
        "temperature": temperature,
    }
    if base_url:
        kwargs["base_url"] = base_url
    return init_chat_model(**kwargs)


strong_llm = create_chat_model(
    model=app_config.llm.strong_model,
    model_provider=app_config.llm.model_provider,
    api_key=app_config.llm.api_key,
    base_url=app_config.llm.base_url,
    temperature=app_config.llm.temperature,
)

fast_llm = create_chat_model(
    model=app_config.llm.fast_model,
    model_provider=app_config.llm.model_provider,
    api_key=app_config.llm.api_key,
    base_url=app_config.llm.base_url,
    temperature=app_config.llm.temperature,
)

if any((app_config.llm.sql_model, app_config.llm.sql_base_url, app_config.llm.sql_api_key)):
    sql_llm = create_chat_model(
        model=app_config.llm.sql_model or app_config.llm.strong_model,
        model_provider=app_config.llm.model_provider,
        api_key=app_config.llm.sql_api_key or app_config.llm.api_key,
        base_url=app_config.llm.sql_base_url or app_config.llm.base_url,
        temperature=app_config.llm.temperature,
    )
else:
    sql_llm = strong_llm

# Backwards-compatible alias until Wave 2B finishes migrating all nodes.
llm = strong_llm

if __name__ == '__main__':
    result = strong_llm.invoke("你是什么模型？")
    print(result.content)