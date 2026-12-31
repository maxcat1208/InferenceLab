"""Only retain request timing, counts and a closed set of response classifications."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import http.client as http
import json
import time
from urllib.parse import urlsplit


PROMPT = "Write a numbered list of eight concise tips for organizing a desk. Use English."
PATH = "/chat/completions"


@dataclass(frozen=True)
class Sample:
    start: int  # monotonic microseconds, including connection establishment
    end: int
    first: int = 0  # microseconds from start until first non-blank content
    inputs: int = 0
    outputs: int = 0
    error: str = ""
    limited: bool = False


def endpoint(url):
    if any(c.isspace() or ord(c) < 32 for c in url):
        raise ValueError
    u = urlsplit(url)
    if (u.scheme not in ("https", "http") or not u.hostname or u.username is not None
            or u.query or u.fragment or u.port == 0 or "\\" in url):
        raise ValueError
    path = u.path.rstrip("/") or "/v1"
    return u, path if path.endswith(PATH) else path + PATH


def clock():
    return time.perf_counter_ns() // 1000


def events(response, deadline):
    """Read SSE frames with a bounded line and response size, including multi-line data."""
    size, lines = 0, []
    while True:
        line = response.readline(1_048_577)
        if clock() > deadline:
            raise TimeoutError
        if not line:
            if lines:
                yield "\n".join(lines)
            return
        size += len(line)
        if size > 16_777_216 or len(line) > 1_048_576:
            raise ValueError
        line = line.decode("utf-8").rstrip("\r\n")
        if not line:
            if lines:
                yield "\n".join(lines)
                lines.clear()
        elif line.startswith("data:"):
            lines.append(line[5:].lstrip(" "))


def read_stream(response, start, deadline):
    first = usage = finish = None
    for frame in events(response, deadline):
        if frame.strip() == "[DONE]":
            break
        data = json.loads(frame)
        if not isinstance(data, dict):
            raise ValueError
        if data.get("error") is not None:
            return Sample(start, clock(), error="stream_error")
        if data.get("usage") is not None:
            usage = data["usage"]
        for part in data.get("choices") or []:
            if part.get("index", 0) != 0:
                continue
            content = (part.get("delta") or {}).get("content")
            if content is not None and not isinstance(content, str):
                raise ValueError
            if first is None and content and content.strip():
                first = clock() - start
            finish = part.get("finish_reason") or finish
    else:
        return Sample(start, clock(), error="incomplete")
    end = clock()
    if finish not in ("length", "stop"):
        return Sample(start, end, error="unexpected_finish")
    if first is None:
        return Sample(start, end, error="empty", limited=finish == "length")
    inputs, outputs = (usage or {}).get("prompt_tokens"), (usage or {}).get("completion_tokens")
    if not (type(inputs) is int and 0 <= inputs <= 100_000_000
            and type(outputs) is int and 0 < outputs <= 100_000_000):
        return Sample(start, end, error="missing_usage")
    if end <= start or (outputs > 1 and end - start <= first):
        return Sample(start, end, error="timing")
    return Sample(start, end, first, inputs, outputs, limited=finish == "length")


def requester(url, model, key, limit, timeout):
    u, path = endpoint(url)
    conn_type = http.HTTPSConnection if u.scheme == "https" else http.HTTPConnection
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": PROMPT}],
                          "temperature": 0, "max_tokens": limit, "stream": True,
                          "stream_options": {"include_usage": True}}).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    if key:
        headers["Authorization"] = "Bearer " + key

    def request():
        start = clock()
        conn = conn_type(u.hostname, u.port, timeout=timeout)
        try:
            conn.request("POST", path, body=payload, headers=headers)
            with conn.getresponse() as res:
                if res.status != 200:
                    return Sample(start, clock(), error=f"http_{res.status}")
                if res.headers.get_content_type() != "text/event-stream":
                    return Sample(start, clock(), error="not_sse")
                return read_stream(res, start, start + round(timeout * 1_000_000))
        except TimeoutError:
            code = "timeout"
        except (ValueError, TypeError, AttributeError, OverflowError, RecursionError):
            code = "invalid_sse"
        except (OSError, http.HTTPException):
            code = "network"
        finally:
            conn.close()
        return Sample(start, clock(), error=code)

    return request


def measure(request, concurrency, count):
    with ThreadPoolExecutor(max_workers=concurrency) as workers:
        jobs = [workers.submit(request) for _ in range(count)]
        return [job.result() for job in jobs]
