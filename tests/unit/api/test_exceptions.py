"""
Tests for api/exceptions.py.

Tests custom exception classes, handlers, and helper functions.
"""

import functools
import json
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.exceptions import (
    AnyplotException,
    DatabaseNotConfiguredError,
    DatabaseQueryError,
    ExternalServiceError,
    ResourceNotFoundError,
    ValidationError,
    anyplot_exception_handler,
    generic_exception_handler,
    http_exception_handler,
    raise_database_not_configured,
    raise_external_service_error,
    raise_not_found,
    raise_validation_error,
    request_validation_exception_handler,
)


class TestAnyplotException:
    """Tests for AnyplotException base class."""

    def test_default_status_code(self) -> None:
        """Should have default status code 500."""
        exc = AnyplotException("Test error")
        assert exc.status_code == 500
        assert exc.message == "Test error"

    def test_custom_status_code(self) -> None:
        """Should accept custom status code."""
        exc = AnyplotException("Test error", status_code=418)
        assert exc.status_code == 418
        assert exc.message == "Test error"

    def test_str_representation(self) -> None:
        """Should return message as string representation."""
        exc = AnyplotException("Test error")
        assert str(exc) == "Test error"


class TestResourceNotFoundError:
    """Tests for ResourceNotFoundError."""

    def test_status_code(self) -> None:
        """Should have status code 404."""
        exc = ResourceNotFoundError("Spec", "scatter-basic")
        assert exc.status_code == 404

    def test_message_format(self) -> None:
        """Should format message with resource type and ID."""
        exc = ResourceNotFoundError("Spec", "scatter-basic")
        assert "Spec" in exc.message
        assert "scatter-basic" in exc.message
        assert "not found" in exc.message.lower()


class TestDatabaseNotConfiguredError:
    """Tests for DatabaseNotConfiguredError."""

    def test_status_code(self) -> None:
        """Should have status code 503."""
        exc = DatabaseNotConfiguredError()
        assert exc.status_code == 503

    def test_message_mentions_env_vars(self) -> None:
        """Should mention required environment variables."""
        exc = DatabaseNotConfiguredError()
        assert "DATABASE_URL" in exc.message
        assert "INSTANCE_CONNECTION_NAME" in exc.message


class TestExternalServiceError:
    """Tests for ExternalServiceError."""

    def test_status_code(self) -> None:
        """Should have status code 502."""
        exc = ExternalServiceError("GCS", "Connection timeout")
        assert exc.status_code == 502

    def test_message_format(self) -> None:
        """Should format message with service name and detail."""
        exc = ExternalServiceError("GCS", "Connection timeout")
        assert "GCS" in exc.message
        assert "Connection timeout" in exc.message


class TestValidationError:
    """Tests for ValidationError."""

    def test_status_code(self) -> None:
        """Should have status code 400."""
        exc = ValidationError("Invalid library ID")
        assert exc.status_code == 400

    def test_message(self) -> None:
        """Should format validation error message."""
        exc = ValidationError("Invalid library ID")
        assert "Validation failed" in exc.message
        assert "Invalid library ID" in exc.message


class TestDatabaseQueryError:
    """Tests for DatabaseQueryError."""

    def test_status_code(self) -> None:
        """Should have status code 500."""
        exc = DatabaseQueryError("fetch_specs", "Connection pool exhausted")
        assert exc.status_code == 500

    def test_message_excludes_raw_detail(self) -> None:
        """Client-facing message names the operation but never the raw error text."""
        exc = DatabaseQueryError("fetch_specs", "Connection pool exhausted")
        assert "fetch_specs" in exc.message
        # Raw SQLAlchemy/driver text (SQL fragments, table names, DSN bits)
        # is server-side only — it must not appear in the reflected message.
        assert "Connection pool exhausted" not in exc.message

    def test_operation_and_detail_attributes(self) -> None:
        """Should store operation and detail attributes for server-side logging."""
        exc = DatabaseQueryError("filter_plots", "Timeout")
        assert exc.operation == "filter_plots"
        assert exc.detail == "Timeout"


class TestExceptionHandlers:
    """Tests for exception handler functions."""

    @pytest.mark.asyncio
    async def test_anyplot_exception_handler(self) -> None:
        """Should handle AnyplotException and return proper JSON response."""
        request = MagicMock(spec=Request)
        request.url.path = "/test/path"
        exc = AnyplotException("Test error", status_code=418)

        response = await anyplot_exception_handler(request, exc)

        assert isinstance(response, JSONResponse)
        assert response.status_code == 418
        content = response.body.decode()
        assert "Test error" in content
        assert "/test/path" in content

    @pytest.mark.asyncio
    async def test_anyplot_exception_handler_database_query_error(self) -> None:
        """DatabaseQueryError responses must not reflect raw SQLAlchemy error text."""
        request = MagicMock(spec=Request)
        request.url.path = "/plots/filter"
        exc = DatabaseQueryError("fetch_specs", "(psycopg) SELECT * FROM specs @ postgres://user@host/db")

        response = await anyplot_exception_handler(request, exc)

        assert response.status_code == 500
        content = response.body.decode()
        assert "fetch_specs" in content
        # SQL fragments / table names / DSN bits stay server-side only
        assert "SELECT" not in content
        assert "postgres://" not in content

    @pytest.mark.asyncio
    async def test_http_exception_handler(self) -> None:
        """Should handle HTTPException and return proper JSON response."""
        request = MagicMock(spec=Request)
        request.url.path = "/test/path"

        exc = HTTPException(status_code=404, detail="Not found")

        response = await http_exception_handler(request, exc)

        assert isinstance(response, JSONResponse)
        assert response.status_code == 404
        content = response.body.decode()
        assert "Not found" in content
        assert "/test/path" in content

    @pytest.mark.asyncio
    async def test_http_exception_handler_keeps_the_exceptions_headers(self) -> None:
        """A refusal may say how it is cached; the framework's own handler sends the headers too."""
        request = MagicMock(spec=Request)
        request.url.path = "/search/miss"

        exc = HTTPException(
            status_code=413, detail="Request body too large", headers={"Cache-Control": "private, no-store"}
        )

        response = await http_exception_handler(request, exc)

        assert response.status_code == 413
        assert response.headers["cache-control"] == "private, no-store"

    @pytest.mark.asyncio
    async def test_request_validation_exception_handler_keeps_fastapis_422_shape(self) -> None:
        """Should answer 422 with the `{"detail": [...]}` list FastAPI's own handler builds."""
        request = MagicMock(spec=Request)
        request.url.path = "/test/path"
        errors = [
            {"type": "string_type", "loc": ("body", "message"), "msg": "Input should be a valid string", "input": 1}
        ]

        response = await request_validation_exception_handler(request, RequestValidationError(errors))

        assert isinstance(response, JSONResponse)
        assert response.status_code == 422
        assert response.headers["content-type"] == "application/json"
        assert json.loads(response.body) == {
            "detail": [
                {"type": "string_type", "loc": ["body", "message"], "msg": "Input should be a valid string", "input": 1}
            ]
        }

    @pytest.mark.asyncio
    async def test_request_validation_exception_handler_survives_a_lone_surrogate(self) -> None:
        """A lone surrogate in the echoed `input` used to raise inside JSONResponse (UTF-8 encode) -> 500."""
        request = MagicMock(spec=Request)
        request.url.path = "/test/path"
        errors = [
            {
                "type": "string_type",
                "loc": ("body", "message"),
                "msg": "Input should be a valid string",
                "input": ["\ud800"],
            }
        ]

        response = await request_validation_exception_handler(request, RequestValidationError(errors))

        assert response.status_code == 422
        assert response.body.isascii()
        detail = json.loads(response.body)["detail"]
        assert detail[0]["loc"] == ["body", "message"]
        assert detail[0]["msg"] == "Input should be a valid string"
        assert detail[0]["type"] == "string_type"
        assert detail[0]["input"] == ["\ud800"]  # escaped on the wire, identical after decoding

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "value",
        [float("nan"), float("inf"), b"\xff\xfe", functools.reduce(lambda nested, _: [nested], range(5000), "x")],
        ids=["nan", "infinity", "no-utf-8", "deep-nesting"],
    )
    async def test_request_validation_exception_handler_leaves_out_an_input_json_cannot_carry(
        self, value: object
    ) -> None:
        """The handler itself must not fail: that would turn the 422 into a 500."""
        request = MagicMock(spec=Request)
        request.url.path = "/test/path"
        error = {"type": "missing", "loc": ("body", "message"), "msg": "Field required", "input": value, "ctx": {}}

        response = await request_validation_exception_handler(request, RequestValidationError([error]))

        assert response.status_code == 422
        assert json.loads(response.body) == {
            "detail": [{"type": "missing", "loc": ["body", "message"], "msg": "Field required"}]
        }

    @pytest.mark.asyncio
    async def test_generic_exception_handler(self) -> None:
        """Should handle generic Exception and return 500 response without leaking exc text."""
        request = MagicMock(spec=Request)
        request.url.path = "/test/path"
        exc = Exception("Unexpected error")

        response = await generic_exception_handler(request, exc)

        assert isinstance(response, JSONResponse)
        assert response.status_code == 500
        content = response.body.decode()
        # Static message only — raw exception text MUST NOT reach the client
        # (would otherwise leak DSN fragments, table names, traceback paths).
        assert "Internal server error" in content
        assert "/test/path" in content
        assert "Unexpected error" not in content


class TestHelperFunctions:
    """Tests for exception helper functions."""

    def test_raise_not_found(self) -> None:
        """Should raise ResourceNotFoundError with proper message."""
        with pytest.raises(ResourceNotFoundError) as exc_info:
            raise_not_found("Spec", "scatter-basic")

        assert exc_info.value.status_code == 404
        assert "Spec" in str(exc_info.value)
        assert "scatter-basic" in str(exc_info.value)

    def test_raise_database_not_configured(self) -> None:
        """Should raise DatabaseNotConfiguredError."""
        with pytest.raises(DatabaseNotConfiguredError) as exc_info:
            raise_database_not_configured()

        assert exc_info.value.status_code == 503

    def test_raise_external_service_error(self) -> None:
        """Should raise ExternalServiceError with proper message."""
        with pytest.raises(ExternalServiceError) as exc_info:
            raise_external_service_error("GCS", "Connection failed")

        assert exc_info.value.status_code == 502
        assert "GCS" in str(exc_info.value)
        assert "Connection failed" in str(exc_info.value)

    def test_raise_validation_error(self) -> None:
        """Should raise ValidationError with proper message."""
        with pytest.raises(ValidationError) as exc_info:
            raise_validation_error("Invalid input")

        assert exc_info.value.status_code == 400
        assert "Invalid input" in str(exc_info.value)
