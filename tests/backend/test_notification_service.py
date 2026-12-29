"""
NotificationService 單元測試
"""

from unittest.mock import patch

import pytest
from apprise import NotifyFormat, NotifyType

from backend.services.notification_service import NotificationService

URLS = "json://localhost/a, json://localhost/b"


class TestNotificationService:
    """測試 Apprise 通知服務"""

    @patch.dict("os.environ", {}, clear=True)
    def test_disabled_without_urls(self):
        """未設定 URL 時停用，且不呼叫 Apprise"""
        service = NotificationService()
        with patch("apprise.Apprise.notify") as mock_notify:
            assert service.enabled is False
            assert service.notify_success("標題", "內容") is False
        mock_notify.assert_not_called()

    @patch.dict("os.environ", {"APPRISE_URLS": URLS})
    def test_reads_urls_from_env(self):
        """未傳入 URL 時讀取環境變數，並支援多組 URL"""
        service = NotificationService()
        assert service.enabled is True
        assert len(service._apprise) == 2

    @pytest.mark.parametrize(
        ("method", "notify_type"),
        [
            ("notify_success", NotifyType.SUCCESS),
            ("notify_failure", NotifyType.FAILURE),
        ],
    )
    def test_sends_with_type(self, method, notify_type):
        """通知類型正確，內容以純文字格式送出"""
        service = NotificationService(URLS)
        with patch("apprise.Apprise.notify", return_value=True) as mock_notify:
            assert getattr(service, method)("標題", "a_b_c.mkv") is True
        mock_notify.assert_called_once_with(
            title="標題",
            body="a_b_c.mkv",
            notify_type=notify_type,
            body_format=NotifyFormat.TEXT,
        )

    def test_send_failure_returns_false(self):
        """Apprise 回報失敗時回傳 False"""
        service = NotificationService(URLS)
        with patch("apprise.Apprise.notify", return_value=False):
            assert service.notify_success("標題", "內容") is False

    def test_exception_is_swallowed_without_leaking_details(self):
        """發送拋出例外時不中斷呼叫端，日誌也不含例外內容"""
        service = NotificationService(URLS)
        with (
            patch("apprise.Apprise.notify", side_effect=RuntimeError("s3cret")),
            patch("backend.services.notification_service.logger") as mock_logger,
        ):
            assert service.notify_failure("標題", "內容") is False
        assert "s3cret" not in str(mock_logger.mock_calls)

    def test_invalid_url_keeps_valid_ones_without_leaking(self):
        """部分 URL 無效時保留有效者，警告不含 URL"""
        with patch("backend.services.notification_service.logger") as mock_logger:
            service = NotificationService("json://localhost, bogus://s3cret")
        assert len(service._apprise) == 1
        mock_logger.warning.assert_called_once()
        assert "s3cret" not in str(mock_logger.mock_calls)

    def test_uses_movera_identity(self):
        """通知以 Movera 名義送出，而非 Apprise 預設值"""
        service = NotificationService(URLS)
        assert {target.app_id for target in service._apprise} == {"Movera"}
