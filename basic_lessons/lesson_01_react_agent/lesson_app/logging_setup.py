"""Loguru 配置。"""

import sys

from loguru import logger


def configure_logging(level: str) -> None:
    """配置标准错误输出日志，不记录密钥或完整提示词。"""
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    )
