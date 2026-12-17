import json
import unittest

from fastapi import HTTPException, Request

from api.routes.system.user import forget_password
from middleware.exceptions import http_exception_handler
from utils.audit import sanitize_params


class PasswordRecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_unavailable_recovery_returns_a_business_error(self) -> None:
        """缺少身份验证时，密码找回不能被当作成功操作。"""
        with self.assertRaises(HTTPException) as error:
            await forget_password(
                {
                    "username": "admin",
                    "newPassword": "Newpass123",
                    "confirmPassword": "Newpass123",
                    "phone": 13800138000,
                    "verification": 123456,
                }
            )
        request = Request({"type": "http", "state": {}, "headers": []})
        response = await http_exception_handler(request, error.exception)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            json.loads(response.body),
            {"code": 500, "message": "暂未开通密码找回，请联系管理员"},
        )
        self.assertEqual(request.state.audit_code, 500)

    async def test_recovery_fields_are_redacted_from_audit_logs(self) -> None:
        """密码找回请求中的密码、手机号和验证码均不落入明文日志。"""
        params = sanitize_params(
            json.dumps(
                {
                    "newPassword": "never-store",
                    "confirmPassword": "never-store",
                    "phone": "never-store",
                    "verification": "never-store",
                }
            )
        )
        self.assertNotIn("never-store", params)
        self.assertTrue(
            all(value == "[REDACTED]" for value in json.loads(params).values())
        )
