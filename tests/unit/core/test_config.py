"""
Tests for core/config.py.

Tests the Settings configuration class and environment variable handling.
"""

import os
from unittest.mock import patch

from core.config import Settings


class TestSettings:
    """Tests for Settings class."""

    def test_default_environment(self) -> None:
        """Should default to development environment."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.environment == "development"

    def test_custom_environment(self) -> None:
        """Should accept custom environment."""
        with patch.dict(os.environ, {"ENVIRONMENT": "production"}, clear=True):
            settings = Settings()
            assert settings.environment == "production"


class TestSettingsProperties:
    """Tests for Settings property methods."""

    def test_is_production(self) -> None:
        """Should return True when environment is production."""
        with patch.dict(os.environ, {"ENVIRONMENT": "production"}, clear=True):
            settings = Settings()
            assert settings.is_production is True

    def test_other_environments_are_not_production(self) -> None:
        """Should return False for every other environment."""
        for environment in ("development", "test"):
            with patch.dict(os.environ, {"ENVIRONMENT": environment}, clear=True):
                settings = Settings()
                assert settings.is_production is False


class TestSettingsDefaults:
    """Tests for Settings default values."""

    def test_default_cors_origins(self) -> None:
        """Should have default CORS origins."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert isinstance(settings.cors_origins, list)
            assert len(settings.cors_origins) > 0

    def test_default_cache_ttl(self) -> None:
        """Should have default cache TTL."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.cache_ttl == 86400  # 24 hours

    def test_custom_cache_ttl(self) -> None:
        """Should accept custom cache TTL."""
        with patch.dict(os.environ, {"CACHE_TTL": "600"}, clear=True):
            settings = Settings()
            assert settings.cache_ttl == 600


class TestSettingsSingleton:
    """Tests for settings singleton pattern."""

    def test_settings_import(self) -> None:
        """Should be able to import settings instance."""
        from core.config import settings

        assert isinstance(settings, Settings)

    def test_settings_is_singleton(self) -> None:
        """Settings should be a single instance."""
        from core.config import settings as settings1
        from core.config import settings as settings2

        assert settings1 is settings2
