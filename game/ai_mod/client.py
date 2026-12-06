from __future__ import unicode_literals

import io
import json
import os
import subprocess
import sys
import tempfile

try:
    import urllib.request as url_request
    import urllib.error as url_error
except ImportError:
    import urllib2 as url_request
    import urllib2 as url_error

from .constants import _to_unicode, unicode_type
from .parser import _IncrementalBeatExtractor
from .storage import get_effective_api_key, is_api_ready

_CURL_PREFERRED_URLS = set()


def _build_headers(cfg):
    url = (cfg.get("url") or "").strip()
    api_key = get_effective_api_key(cfg)
    headers = {
        "Content-Type": "application/json",
    }
    if api_key:
        headers["Authorization"] = "Bearer " + str(api_key)
    return url, headers


def _extract_error_message(code, body_text):
    try:
        data = json.loads(body_text)
        if isinstance(data, dict) and "error" in data:
            err = data["error"]
            if isinstance(err, dict):
                msg = err.get("message") or json.dumps(err)
                return "HTTP %s: %s" % (code, msg)
            return "HTTP %s: %s" % (code, err)
    except Exception:
        pass
    snippet = (body_text or "").strip()[:300]
    return "HTTP %s: %s" % (code, snippet or "Unknown error")


def _http_post_urllib(url, headers, payload_bytes, timeout=60):
    req = url_request.Request(url, data=payload_bytes, headers=headers)
    try:
        resp = url_request.urlopen(req, timeout=timeout)
        code = resp.getcode()
        body = resp.read()
        if not isinstance(body, unicode_type):
            body = body.decode("utf-8", "replace")
        return True, code, body
    except url_error.HTTPError as e:
        err_body = ""
        try:
            raw = e.read()
            err_body = raw.decode("utf-8", "replace") if not isinstance(raw, unicode_type) else raw
        except Exception:
            err_body = _to_unicode(e)
        return False, getattr(e, "code", 500), err_body


def _write_curl_files(url, headers, payload_bytes, timeout):
    cfg_fd, cfg_path = tempfile.mkstemp(prefix="ddlc_ai_", suffix=".cfg")
    os.close(cfg_fd)
    data_fd, data_path = tempfile.mkstemp(prefix="ddlc_ai_", suffix=".json")
    os.close(data_fd)

    with open(data_path, "wb") as df:
        df.write(payload_bytes)

    cfg_lines = ['url = "%s"' % url.replace('"', '\\"')]
    for k, v in headers.items():
        safe_v = _to_unicode(v).replace("\\", "\\\\").replace('"', '\\"')
        cfg_lines.append('header = "%s: %s"' % (k, safe_v))
    cfg_lines.append('data-binary = "@%s"' % data_path.replace("\\", "/"))
    cfg_lines.append("silent")
    cfg_lines.append("show-error")
    cfg_lines.append("max-time = %d" % int(timeout))

    return cfg_path, data_path, cfg_lines


def _http_post_curl(url, headers, payload_bytes, timeout=60):
    curl_exe = "curl.exe" if sys.platform.startswith("win") else "curl"
    cfg_path, data_path, cfg_lines = _write_curl_files(url, headers, payload_bytes, timeout)
    cfg_lines.append('write-out = "\\n__HTTP_CODE__:%{http_code}"')
    try:
        with io.open(cfg_path, "w", encoding="utf-8") as cf:
            cf.write("\n".join(cfg_lines))

        popen_kwargs = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
        if sys.platform.startswith("win"):
            popen_kwargs["creationflags"] = 0x08000000

        proc = subprocess.Popen([curl_exe, "-K", cfg_path], **popen_kwargs)
        out, err = proc.communicate()
        out_u = out.decode("utf-8", "replace") if not isinstance(out, unicode_type) else out
        err_u = err.decode("utf-8", "replace") if not isinstance(err, unicode_type) else err

        if proc.returncode != 0 and "__HTTP_CODE__:" not in out_u:
            return False, 0, "curl error (%d): %s" % (proc.returncode, err_u.strip())

        parts = out_u.rsplit("\n__HTTP_CODE__:", 1)
        body = parts[0]
        code = 0
        if len(parts) == 2:
            try:
                code = int(parts[1].strip())
            except Exception:
                code = 0
        return (200 <= code < 300), code, body
    finally:
        for p in (cfg_path, data_path):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except Exception:
                pass


def _consume_sse_lines(line_iter, active_characters, on_event, cancel_check=None):
    extractor = _IncrementalBeatExtractor(active_characters)
    raw_chunks = []
    non_sse_lines = []

    for raw_line in line_iter:
        if cancel_check and cancel_check():
            return False, "Cancelled by player.", ""
        line = _to_unicode(raw_line).rstrip("\r\n")
        if not line:
            continue
        if line.startswith("data:"):
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                evt = json.loads(data_str)
                choices = evt.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    piece = delta.get("content")
                    if piece is None and "message" in choices[0]:
                        piece = (choices[0]["message"] or {}).get("content")
                    if piece:
                        piece_u = _to_unicode(piece)
                        raw_chunks.append(piece_u)
                        events = extractor.feed(piece_u)
                        if on_event:
                            for ev in events:
                                on_event(ev[0], ev[1])
            except Exception:
                pass
        else:
            non_sse_lines.append(line)

    full_text = "".join(raw_chunks)
    if not full_text and non_sse_lines:
        joined = "\n".join(non_sse_lines)
        try:
            obj = json.loads(joined)
            if isinstance(obj, dict) and "error" in obj:
                return False, _extract_error_message(400, joined), ""
            if isinstance(obj, dict) and obj.get("choices"):
                content = ((obj["choices"][0] or {}).get("message") or {}).get("content") or ""
                return True, _to_unicode(content), extractor.emitted_beats
        except Exception:
            pass
        return False, "Unexpected response: " + joined[:260], []

    return True, full_text, extractor.emitted_beats


def _http_stream_urllib(url, headers, payload_bytes, active_characters, on_event, timeout=60, cancel_check=None):
    req = url_request.Request(url, data=payload_bytes, headers=headers)
    try:
        resp = url_request.urlopen(req, timeout=timeout)
        return _consume_sse_lines(resp, active_characters, on_event, cancel_check=cancel_check)
    except url_error.HTTPError as e:
        err_body = ""
        try:
            raw = e.read()
            err_body = raw.decode("utf-8", "replace") if not isinstance(raw, unicode_type) else raw
        except Exception:
            err_body = _to_unicode(e)
        return False, _extract_error_message(getattr(e, "code", 500), err_body), []


def _http_stream_curl(url, headers, payload_bytes, active_characters, on_event, timeout=60, cancel_check=None):
    curl_exe = "curl.exe" if sys.platform.startswith("win") else "curl"
    cfg_path, data_path, cfg_lines = _write_curl_files(url, headers, payload_bytes, timeout)
    cfg_lines.append("no-buffer")
    try:
        with io.open(cfg_path, "w", encoding="utf-8") as cf:
            cf.write("\n".join(cfg_lines))

        popen_kwargs = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
        if sys.platform.startswith("win"):
            popen_kwargs["creationflags"] = 0x08000000

        proc = subprocess.Popen([curl_exe, "-K", cfg_path], **popen_kwargs)

        def _iter_stdout():
            while True:
                if cancel_check and cancel_check():
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    break
                line = proc.stdout.readline()
                if not line:
                    break
                yield line

        ok, res, emitted = _consume_sse_lines(_iter_stdout(), active_characters, on_event, cancel_check=cancel_check)
        proc.wait()
        if not ok and proc.returncode != 0 and not res:
            err_u = _to_unicode(proc.stderr.read()).strip()
            return False, "curl error (%d): %s" % (proc.returncode, err_u), []
        return ok, res, emitted
    finally:
        for p in (cfg_path, data_path):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except Exception:
                pass


def call_chat_api(cfg, messages, timeout=60, max_tokens_override=None):
    url = (cfg.get("url") or "").strip()
    model = (cfg.get("model") or "").strip()
    if not url:
        return False, "Missing API URL. Set it in Settings -> AI API."
    if not model:
        return False, "Missing Model ID. Set it in Settings -> AI API."
    if not is_api_ready(cfg):
        return False, "Missing API Key. Set it in Settings -> AI API or environment variable."

    url, headers = _build_headers(cfg)

    body = {
        "model": model,
        "messages": messages,
        "temperature": float(cfg.get("temperature", 0.85)),
        "max_tokens": int(max_tokens_override or cfg.get("max_tokens", 1100)),
    }

    payload_text = json.dumps(body, ensure_ascii=False)
    payload_bytes = payload_text.encode("utf-8") if isinstance(payload_text, unicode_type) else payload_text

    ok = False
    code = 0
    resp_body = ""
    urllib_err = None

    if url in _CURL_PREFERRED_URLS:
        try:
            ok, code, resp_body = _http_post_curl(url, headers, payload_bytes, timeout=timeout)
        except Exception as ce:
            return False, "Network error (curl: %s)" % _to_unicode(ce)
    else:
        try:
            ok, code, resp_body = _http_post_urllib(url, headers, payload_bytes, timeout=timeout)
        except Exception as e:
            urllib_err = _to_unicode(e)
            try:
                ok, code, resp_body = _http_post_curl(url, headers, payload_bytes, timeout=timeout)
                _CURL_PREFERRED_URLS.add(url)
            except Exception as ce:
                return False, "Network error (urllib: %s | curl: %s)" % (urllib_err, _to_unicode(ce))

    if not ok:
        return False, _extract_error_message(code, resp_body)

    try:
        parsed = json.loads(resp_body)
        choices = parsed.get("choices") or []
        if not choices:
            return False, "API returned no choices: " + resp_body[:240]
        choice0 = choices[0] or {}
        msg = choice0.get("message") or {}
        content = msg.get("content")
        if content is None or not _to_unicode(content).strip():
            finish_reason = choice0.get("finish_reason") or ""
            if msg.get("reasoning") or msg.get("reasoning_content"):
                return False, "Reasoning cutoff before reply (finish_reason=%s)" % (finish_reason or "unknown")
            if finish_reason:
                return False, "Empty message content (finish_reason=%s)" % finish_reason
            return False, "API returned empty message content."
        return True, _to_unicode(content)
    except Exception as e:
        return False, "Failed to parse API JSON response: %s" % _to_unicode(e)


def call_chat_stream(cfg, messages, active_characters, on_event=None, timeout=60, cancel_check=None):
    if not cfg.get("stream", True):
        ok, res = call_chat_api(cfg, messages, timeout=timeout)
        if not ok:
            return False, res, []
        return True, res, []

    url = (cfg.get("url") or "").strip()
    model = (cfg.get("model") or "").strip()
    if not url:
        return False, "Missing API URL. Set it in Settings -> AI API.", []
    if not model:
        return False, "Missing Model ID. Set it in Settings -> AI API.", []
    if not is_api_ready(cfg):
        return False, "Missing API Key. Set it in Settings -> AI API or environment variable.", []

    url, headers = _build_headers(cfg)

    body = {
        "model": model,
        "messages": messages,
        "temperature": float(cfg.get("temperature", 0.85)),
        "max_tokens": int(cfg.get("max_tokens", 1100)),
        "stream": True,
    }

    payload_text = json.dumps(body, ensure_ascii=False)
    payload_bytes = payload_text.encode("utf-8") if isinstance(payload_text, unicode_type) else payload_text

    if url in _CURL_PREFERRED_URLS:
        try:
            return _http_stream_curl(
                url, headers, payload_bytes, active_characters, on_event,
                timeout=timeout, cancel_check=cancel_check,
            )
        except Exception as ce:
            return False, "Stream error (curl: %s)" % _to_unicode(ce), []

    try:
        return _http_stream_urllib(
            url, headers, payload_bytes, active_characters, on_event,
            timeout=timeout, cancel_check=cancel_check,
        )
    except Exception as e:
        urllib_err = _to_unicode(e)
        try:
            res = _http_stream_curl(
                url, headers, payload_bytes, active_characters, on_event,
                timeout=timeout, cancel_check=cancel_check,
            )
            _CURL_PREFERRED_URLS.add(url)
            return res
        except Exception as ce:
            return False, "Stream error (urllib: %s | curl: %s)" % (urllib_err, _to_unicode(ce)), []


def test_connection(cfg):
    url = (cfg.get("url") or "").strip()
    model = (cfg.get("model") or "").strip()
    if not url:
        return False, "API URL is not set. (Enter your Chat Completions URL above)"
    if not model:
        return False, "Model ID is not set. (Enter your Model ID above)"
    test_msgs = [
        {"role": "system", "content": "Reply with exactly: OK"},
        {"role": "user", "content": "Ping"},
    ]
    ok, res = call_chat_api(cfg, test_msgs, timeout=25, max_tokens_override=256)
    if ok:
        reply = res.strip()[:80]
        return True, "Connection OK! (%s | Reply: %s)" % (model, reply)
    if "Reasoning cutoff" in res or "Empty message content" in res:
        return True, "Connection OK, but model spent all test tokens thinking, raise Max Tokens to play. (%s | %s)" % (model, res)
    if "Missing API Key" in res:
        return False, "API key is missing. (%s)" % res
    return False, "Connection failed, check URL, key, or model. (%s)" % res
