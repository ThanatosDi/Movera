"""外部通知服務。

Why: 封裝 Apprise，讓呼叫端不需處理 URL 解析與發送錯誤。
Apprise URL 內含 token 或密碼，因此僅從環境變數讀取，且不寫入日誌。
"""

from apprise import Apprise, AppriseAsset, NotifyFormat, NotifyType

from backend.utils.env_config import get_env_apprise_urls
from backend.utils.logger import logger


class NotificationService:
    def __init__(self, urls: str | None = None):
        """建立通知服務。

        Args:
            urls: 逗號或空白分隔的 Apprise URL；未提供時讀取環境變數 APPRISE_URLS
        """
        if urls is None:
            urls = get_env_apprise_urls()
        self._apprise = Apprise(
            asset=AppriseAsset(
                app_id="Movera",
                app_desc="Movera Notifications",
                app_url="https://github.com/ThanatosDi/Movera",
            )
        )
        if urls and not self._apprise.add(urls):
            logger.warning("APPRISE_URLS 含有無效的通知 URL，已略過無效項目")

    @property
    def enabled(self) -> bool:
        """是否至少有一個有效的通知目標。"""
        return len(self._apprise) > 0

    def notify_success(self, title: str, body: str) -> bool:
        """發送成功通知，全部目標送達時回傳 True。"""
        return self._notify(title, body, NotifyType.SUCCESS)

    def notify_failure(self, title: str, body: str) -> bool:
        """發送失敗通知，全部目標送達時回傳 True。"""
        return self._notify(title, body, NotifyType.FAILURE)

    def _notify(self, title: str, body: str, notify_type: NotifyType) -> bool:
        """發送通知，任何錯誤都只記錄日誌。

        Why: 通知是附加功能，發送失敗不應影響檔案處理流程。
        指定純文字格式，避免檔名中的底線等字元被當成 Markdown 解析。
        """
        if not self.enabled:
            return False
        try:
            sent = self._apprise.notify(
                title=title,
                body=body,
                notify_type=notify_type,
                body_format=NotifyFormat.TEXT,
            )
        except Exception as e:  # noqa: BLE001
            # 只記錄例外類型，例外訊息可能包含帶有 token 的 URL
            logger.error(f"通知發送時發生例外: {type(e).__name__}")
            return False
        if not sent:
            logger.warning("通知發送失敗，至少一個通知目標未送達")
        return bool(sent)
