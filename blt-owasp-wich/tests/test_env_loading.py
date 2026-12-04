import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compliance_checker


class TestMainDotenvLoading(unittest.TestCase):
    def test_main_loads_project_dotenv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            project_dir = Path(tmpdir) / "blt-owasp-wich"
            project_dir.mkdir()
            (project_dir / ".env").write_text("GITHUB_TOKEN=test_project_token\n", encoding="utf-8")
            fake_file = str(project_dir / "compliance_checker.py")

            mock_checker = MagicMock()
            mock_checker.check_compliance.return_value = {
                "url": "https://github.com/OWASP/owasp-mastg",
                "score": 100,
                "max_score": 100,
                "percentage": 100,
                "categories": {},
            }

            clean_env = {k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"}
            with patch.dict(os.environ, clean_env, clear=True), \
                 patch.object(compliance_checker, "__file__", fake_file), \
                 patch.object(sys, "argv", ["compliance_checker.py", "https://github.com/OWASP/owasp-mastg", "--json"]), \
                 patch.object(compliance_checker, "OWASPComplianceChecker", return_value=mock_checker) as checker_cls:
                compliance_checker.main()

            checker_cls.assert_called_once_with(github_token="test_project_token")

    def test_main_ignores_parent_dotenv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            parent_dir = Path(tmpdir)
            (parent_dir / ".env").write_text("GITHUB_TOKEN=parent_token_should_not_load\n", encoding="utf-8")
            project_dir = parent_dir / "blt-owasp-wich"
            project_dir.mkdir()
            fake_file = str(project_dir / "compliance_checker.py")

            mock_checker = MagicMock()
            mock_checker.check_compliance.return_value = {
                "url": "https://github.com/OWASP/owasp-mastg",
                "score": 100,
                "max_score": 100,
                "percentage": 100,
                "categories": {},
            }

            clean_env = {k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"}
            with patch.dict(os.environ, clean_env, clear=True), \
                 patch.object(compliance_checker, "__file__", fake_file), \
                 patch.object(sys, "argv", ["compliance_checker.py", "https://github.com/OWASP/owasp-mastg", "--json"]), \
                 patch.object(compliance_checker, "OWASPComplianceChecker", return_value=mock_checker) as checker_cls:
                compliance_checker.main()

            checker_cls.assert_called_once_with(github_token=None)


if __name__ == "__main__":
    unittest.main()
