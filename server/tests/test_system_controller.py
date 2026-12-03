
import unittest
from pathlib import Path
from unittest.mock import Mock

from system_controller import SystemController


class TestSystemController(unittest.TestCase):

    def setUp(self):
        self.snapshot_callback = Mock(
            return_value=Path("captured_images/test.jpg")
        )
        self.send_photo_callback = Mock(
            return_value={"telegram": True}
        )
        self.set_motion_callback = Mock(return_value=True)
        self.get_status_callback = Mock(
            return_value={
                "camera_online": True,
                "stream_connected": True,
                "motion_enabled": True,
                "frames": 100,
                "notify": "Telegram",
            }
        )
        self.log = Mock()

        self.controller = SystemController(
            snapshot_callback=self.snapshot_callback,
            send_photo_callback=self.send_photo_callback,
            set_motion_callback=self.set_motion_callback,
            get_status_callback=self.get_status_callback,
            log=self.log,
        )

    def test_start_command(self):
        result = self.controller.handle_command("/start")

        self.assertIn("/snapshot", result)
        self.assertIn("/status", result)
        self.assertIn("/on", result)
        self.assertIn("/off", result)

    def test_snapshot_success(self):
        result = self.controller.handle_command("/snapshot")

        self.snapshot_callback.assert_called_once()
        self.send_photo_callback.assert_called_once_with(
            "captured_images/test.jpg",
            "Anh chup thu cong tu ESP32-CAM",
            only="telegram",
        )
        self.assertIn("thanh cong", result)

    def test_snapshot_when_camera_offline(self):
        self.snapshot_callback.return_value = None

        result = self.controller.handle_command("/snapshot")

        self.send_photo_callback.assert_not_called()
        self.assertIn("camera offline", result)

    def test_snapshot_when_telegram_delivery_fails(self):
        self.send_photo_callback.return_value = {"telegram": False}

        result = self.controller.handle_command("/snapshot")

        self.assertIn("khong gui duoc", result)

    def test_motion_on(self):
        result = self.controller.handle_command("/on")

        self.set_motion_callback.assert_called_once_with(True)
        self.assertIn("BAT", result)

    def test_motion_off(self):
        result = self.controller.handle_command("/off")

        self.set_motion_callback.assert_called_once_with(False)
        self.assertIn("TAT", result)

    def test_motion_change_failure(self):
        self.set_motion_callback.return_value = False

        result = self.controller.handle_command("/on")

        self.assertIn("Khong the thay doi", result)

    def test_status(self):
        result = self.controller.handle_command("/status")

        self.get_status_callback.assert_called_once()
        self.assertIn("Camera: ONLINE", result)
        self.assertIn("Stream: CONNECTED", result)
        self.assertIn("Motion Detection: ON", result)
        self.assertIn("Frames received: 100", result)

    def test_unknown_command(self):
        result = self.controller.handle_command("/unknown")

        self.assertIn("Lenh khong hop le", result)


if __name__ == "__main__":
    unittest.main()
