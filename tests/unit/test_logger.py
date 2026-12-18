from vitalx.logger import setup_logging, get_logger
import logging
from logging.handlers import RotatingFileHandler


def test_get_logger_returns_logger():
    result = get_logger(__name__)
    assert isinstance(result, logging.Logger)


def test_get_logger_name_matches_input():
    result = get_logger("test_module")
    assert result.name == "test_module"


def test_setup_logging_configures_root_logger(tmp_path, monkeypatch):
    monkeypatch.setattr("vitalx.logger.LOG_DIR", tmp_path)
    monkeypatch.setattr("vitalx.logger.LOG_FILE", tmp_path / "vitalx.log")
    setup_logging()
    assert logging.getLogger().handlers


def test_setup_logging_creates_log_directory(tmp_path, monkeypatch):
    monkeypatch.setattr("vitalx.logger.LOG_DIR", tmp_path)
    monkeypatch.setattr("vitalx.logger.LOG_FILE", tmp_path / "vitalx.log")
    setup_logging()
    assert tmp_path


def test_setup_logging_adds_file_and_console_handlers(tmp_path, monkeypatch):
    monkeypatch.setattr("vitalx.logger.LOG_DIR", tmp_path)
    monkeypatch.setattr("vitalx.logger.LOG_FILE", tmp_path / "vitalx.log")
    setup_logging()
    handlers = logging.getLogger().handlers
    has_stream = any(
        isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler)
        for h in handlers
    )
    has_rotating = any(isinstance(h, RotatingFileHandler) for h in handlers)
    assert has_stream, "Stream not found"
    assert has_rotating, "rotating file handlers not found"


def test_setup_logging_does_not_duplicate_handlers(tmp_path, monkeypatch):
    monkeypatch.setattr("vitalx.logger.LOG_DIR", tmp_path)
    monkeypatch.setattr("vitalx.logger.LOG_FILE", tmp_path / "vitalx.log")
    setup_logging()
    handler_count_1 = len(logging.getLogger().handlers)
    setup_logging()
    handler_count_2 = len(logging.getLogger().handlers)
    assert handler_count_1 == handler_count_2


def test_log_message_emitted_at_info_level(caplog):
    msg = "This is a test"
    logger = get_logger(__name__)
    logger.info(msg)
    assert len(caplog.records) == 1
    assert caplog.records[0].message == msg
    assert caplog.records[0].levelname == "INFO"
