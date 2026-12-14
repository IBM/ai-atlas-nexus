import json
import unittest
from unittest.mock import Mock, patch

import httpx
from openai import APIConnectionError, AuthenticationError, NotFoundError

from ai_atlas_nexus.blocks.inference.openai import (
    DEFAULT_OPENAI_API_URL,
    OpenAIInferenceEngine,
)
from ai_atlas_nexus.blocks.inference.params import TextGenerationInferenceOutput
from ai_atlas_nexus.metadata_base import InferenceEngineType


def _make_engine(**attrs) -> OpenAIInferenceEngine:
    """Return an OpenAIInferenceEngine instance with __init__ bypassed."""
    with patch.object(OpenAIInferenceEngine, "__init__", lambda self, *a, **kw: None):
        engine = OpenAIInferenceEngine.__new__(OpenAIInferenceEngine)
    for key, value in attrs.items():
        setattr(engine, key, value)
    return engine


def _http_request() -> httpx.Request:
    """Return a real httpx request."""
    return httpx.Request("GET", "https://api.openai.com/v1/models")


def _http_response(status_code: int) -> httpx.Response:
    """Return an httpx response with a request attached."""
    return httpx.Response(status_code, request=_http_request())


def _mock_response(content, *, prompt=7, completion=3, logprobs=None):
    """Build a minimal OpenAI chat-completion response mock.

    `total_tokens` is derived so it stays distinct from `prompt_tokens`; tests assert on
    the prompt count to catch a regression back to reporting the total as input.
    """
    mock_usage = Mock()
    mock_usage.prompt_tokens = prompt
    mock_usage.completion_tokens = completion
    mock_usage.total_tokens = prompt + completion
    mock_choice = Mock()
    mock_choice.message.content = content
    mock_choice.finish_reason = "stop"
    mock_choice.logprobs = logprobs
    mock_response = Mock()
    mock_response.choices = [mock_choice]
    mock_response.usage = mock_usage
    return mock_response


class TestOpenAIInferenceEngine(unittest.TestCase):
    """Test cases for OpenAIInferenceEngine."""

    # prepare_credentials

    @patch.dict("os.environ", {}, clear=True)
    def test_prepare_credentials_missing_api_key(self):
        """Credential preparation fails without api_key."""
        engine = _make_engine(_inference_engine_type=InferenceEngineType.OPENAI)
        with self.assertRaises(AssertionError):
            engine.prepare_credentials({})

    @patch.dict("os.environ", {"OPENAI_API_KEY": "sk-test"}, clear=True)
    def test_prepare_credentials_from_env(self):
        """Credential preparation reads api_key from env."""
        engine = _make_engine(_inference_engine_type=InferenceEngineType.OPENAI)
        creds = engine.prepare_credentials({})
        self.assertEqual(creds["api_key"], "sk-test")
        self.assertEqual(creds["api_url"], DEFAULT_OPENAI_API_URL)

    def test_prepare_credentials_from_dict(self):
        """Credential preparation reads api_key from passed dict."""
        engine = _make_engine(_inference_engine_type=InferenceEngineType.OPENAI)
        creds = engine.prepare_credentials(
            {"api_key": "sk-explicit", "api_url": "https://custom.openai.com/v1"}
        )
        self.assertEqual(creds["api_key"], "sk-explicit")
        self.assertEqual(creds["api_url"], "https://custom.openai.com/v1")

    # ping

    def test_ping_success(self):
        """Successful ping when model is in available list."""
        mock_model = Mock()
        mock_model.id = "gpt-4o"
        mock_client = Mock()
        mock_client.models.list.return_value = Mock(data=[mock_model])
        engine = _make_engine(model_name_or_path="gpt-4o", client=mock_client)
        engine.ping()

    def test_ping_model_not_found(self):
        """ping raises when model is not in the available list."""
        mock_model = Mock()
        mock_model.id = "gpt-4o"
        mock_client = Mock()
        mock_client.models.list.return_value = Mock(data=[mock_model])
        engine = _make_engine(model_name_or_path="gpt-fake-99", client=mock_client)
        with self.assertRaises(Exception) as ctx:
            engine.ping()
        self.assertIn("gpt-fake-99", str(ctx.exception))
        self.assertIn("not found", str(ctx.exception))

    def test_ping_connection_error(self):
        """ping raises on APIConnectionError."""
        mock_client = Mock()
        mock_client.models.list.side_effect = APIConnectionError(
            request=_http_request()
        )
        engine = _make_engine(model_name_or_path="gpt-4o", client=mock_client)
        with self.assertRaises(Exception) as ctx:
            engine.ping()
        self.assertIn("Connection error", str(ctx.exception))

    def test_ping_not_found_treated_as_connection_error(self):
        """ping maps NotFoundError (bad base URL) to a connection error."""
        mock_client = Mock()
        mock_client.models.list.side_effect = NotFoundError(
            message="Not Found", response=_http_response(404), body={}
        )
        engine = _make_engine(model_name_or_path="gpt-5-mini", client=mock_client)
        with self.assertRaises(Exception) as ctx:
            engine.ping()
        self.assertIn("Connection error", str(ctx.exception))

    def test_ping_authentication_error(self):
        """ping raises on AuthenticationError."""
        mock_client = Mock()
        mock_client.models.list.side_effect = AuthenticationError(
            message="invalid key", response=_http_response(401), body={}
        )
        engine = _make_engine(model_name_or_path="gpt-4o", client=mock_client)
        with self.assertRaises(Exception) as ctx:
            engine.ping()
        self.assertIn("Authentication failed", str(ctx.exception))

    # create_client — URL normalisation

    def test_create_client_url_normalisation(self):
        """api_url is always normalised to end with exactly /v1."""
        cases = [
            ("no suffix",       "https://api.openai.com",    "https://api.openai.com/v1"),
            ("trailing slash",  "https://api.openai.com/",   "https://api.openai.com/v1"),
            ("already has /v1", "https://api.openai.com/v1", "https://api.openai.com/v1"),
        ]
        for label, input_url, expected in cases:
            with self.subTest(label):
                engine = _make_engine(
                    credentials={"api_key": "sk-test", "api_url": input_url}
                )
                with patch("ai_atlas_nexus.blocks.inference.openai.OpenAI") as mock_openai:
                    engine.create_client()
                    self.assertEqual(
                        mock_openai.call_args.kwargs["base_url"], expected
                    )

    # _prepare_chat_output

    def test_prepare_chat_output_with_response_object(self):
        """_prepare_chat_output extracts prediction, token counts, and stop reason."""
        engine = _make_engine(
            model_name_or_path="gpt-4o",
            _inference_engine_type=InferenceEngineType.OPENAI,
        )
        result = engine._prepare_chat_output(_mock_response("generated text", prompt=80, completion=40))
        self.assertIsInstance(result, TextGenerationInferenceOutput)
        self.assertEqual(result.prediction, "generated text")
        # prompt_tokens, not total_tokens (which would be 120)
        self.assertEqual(result.input_tokens, 80)
        self.assertEqual(result.output_tokens, 40)
        self.assertEqual(result.stop_reason, "stop")
        self.assertIsNone(result.logprobs)

    def test_prepare_chat_output_with_logprobs(self):
        """_prepare_chat_output maps logprobs token→logprob correctly."""
        engine = _make_engine(
            model_name_or_path="gpt-4o",
            _inference_engine_type=InferenceEngineType.OPENAI,
        )
        lp1, lp2 = Mock(), Mock()
        lp1.token, lp1.logprob = "foo", -0.5
        lp2.token, lp2.logprob = "bar", -1.2
        mock_logprobs = Mock()
        mock_logprobs.content = [lp1, lp2]
        result = engine._prepare_chat_output(
            _mock_response("foo bar", prompt=8, completion=2, logprobs=mock_logprobs)
        )
        self.assertEqual(result.logprobs["foo"], -0.5)
        self.assertEqual(result.logprobs["bar"], -1.2)

    # _create_schema_format

    def test_create_schema_format_with_object_schema(self):
        """Object-type schemas pass through unwrapped."""
        engine = _make_engine()
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        result = engine._create_schema_format(schema)
        self.assertEqual(result["type"], "json_schema")
        self.assertEqual(result["json_schema"]["name"], "openai_schema")
        self.assertEqual(result["json_schema"]["schema"], schema)

    def test_create_schema_format_wraps_root_array(self):
        """Root-array schemas are wrapped in an object so OpenAI accepts them."""
        engine = _make_engine()
        array_schema = {"type": "array", "items": {"enum": ["A", "B"]}}
        result = engine._create_schema_format(array_schema)
        outer = result["json_schema"]["schema"]
        self.assertEqual(outer["type"], "object")
        self.assertIn("items", outer["properties"])
        self.assertEqual(outer["properties"]["items"], array_schema)
        self.assertEqual(outer["required"], ["items"])

    def test_create_schema_format_none(self):
        """_create_schema_format returns None when no format given."""
        engine = _make_engine()
        self.assertIsNone(engine._create_schema_format(None))

    # array envelope unwrapping

    def test_prepare_chat_output_unwraps_array_envelope(self):
        """_prepare_chat_output unwraps the {"items": [...]} envelope."""
        engine = _make_engine(
            model_name_or_path="gpt-4o",
            _inference_engine_type=InferenceEngineType.OPENAI,
        )
        wrapped = json.dumps({"items": ["Risk A", "Risk B"]})
        result = engine._prepare_chat_output(_mock_response(wrapped, prompt=15, completion=5))
        self.assertEqual(result.prediction, json.dumps(["Risk A", "Risk B"]))

    def test_prepare_chat_output_leaves_non_envelope_objects_intact(self):
        """_prepare_chat_output does NOT unwrap objects with multiple keys."""
        engine = _make_engine(
            model_name_or_path="gpt-4o",
            _inference_engine_type=InferenceEngineType.OPENAI,
        )
        multi_key = json.dumps({"items": ["A"], "extra": "value"})
        result = engine._prepare_chat_output(_mock_response(multi_key))
        self.assertEqual(result.prediction, multi_key)


if __name__ == "__main__":
    unittest.main()
