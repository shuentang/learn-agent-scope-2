"""标准库日志配置。"""

import logging
import sys


def configure_logging(level: str) -> None:
    """配置标准错误输出日志，不记录密钥或完整提示词。"""
    logging.basicConfig(
        stream=sys.stderr,
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s",
        force=True,
    )
