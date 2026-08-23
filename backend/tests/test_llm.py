import pytest
from unittest.mock import patch
from app.llm import parse_json_response, call_llm_with_fallback, ProviderError

def test_parse_json_response_clean():
    clean_json = '{"test": "value"}'
    assert parse_json_response(clean_json) == {"test": "value"}

def test_parse_json_response_markdown():
    markdown_json = '```json\n{"test": "value"}\n```'
    assert parse_json_response(markdown_json) == {"test": "value"}

@patch("app.llm.call_gemini")
@patch("app.llm.call_groq")
def test_fallback_logic_fast(mock_call_groq, mock_call_gemini):
    mock_call_gemini.return_value = '{"success": true}'
    result, provider = call_llm_with_fallback("system", "user", "fast")
    assert provider == "gemini"
    assert mock_call_groq.call_count == 0

@patch("app.llm.call_gemini")
@patch("app.llm.call_groq")
def test_fallback_logic_fast_failure(mock_call_groq, mock_call_gemini):
    mock_call_gemini.side_effect = ProviderError("Gemini down")
    mock_call_groq.return_value = '{"success": true}'
    
    result, provider = call_llm_with_fallback("system", "user", "fast")
    assert provider == "groq"
    assert mock_call_groq.call_count == 1
