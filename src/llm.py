"""
FAZ 5 — Tek ortak LLM çağrısı: call_llm(system_prompt, user_content, schema, tag)

- Ayarlar config.yaml'dan (model, temperature = 0, fiyatlar, zaman aşımı, tekrar).
- OpenAI Structured Outputs (strict JSON şeması) ile çağrı; dönen JSON şemaya göre
  ayrıca doğrulanır.
- Önbellek: anahtar = sha256(model + system_prompt + user_content + şema),
  dosya = outputs/cache/<hash>.json. Aynı girdi ikinci kez ödenmez.
- Her çağrı outputs/llm_log.jsonl'a yazılır: zaman, tag, model, token, maliyet, süre,
  önbellek isabeti. Önbellekten gelen çağrıda ödenen maliyet 0'dır; ilk (ücretli) çağrının
  token, maliyet ve süresi orig_* alanlarında tutulur (sistemler arası maliyet karşılaştırması için).
- Hata / zaman aşımında 3 kez artan beklemeyle (2, 4, 8 sn) tekrar dener.
- Güvenlik: config.yaml'da model_verified = false iken gerçek API çağrısı yapılmaz
  (önbellekten okuma serbest).
- Model profilleri (config.yaml > llm_profiles; etkin profil llm_profile, LLM_PROFIL ortam değişkeni
  veya set_profile()): "gpt4omini" pilotun OpenAI ayarlarıdır (üst düzey anahtarlar; pilotun önbellek
  anahtarları değişmez); "sonnet" ana çalışmanın Anthropic modelidir. Anthropic'te temperature
  gönderilmez (desteklenmiyor); şema, "boş olabilir" alanları anyOf'a çevrilerek aynı yapıyla gönderilir;
  önbellek anahtarına effort eklenir; maliyet, prompt önbelleği okuma/yazma fiyatlarını içerir.

Testler gerçek API yerine `_request` fonksiyonunu sahte bir fonksiyonla değiştirir.
"""
import copy
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from schemas import response_format, validate

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs"          # testler geçici bir klasöre yönlendirir
RETRY_WAIT = (2, 4, 8)

_cfg = None
_client = None
_profile_override = None


class LLMError(RuntimeError):
    pass


def cfg():
    """config.yaml + etkin model profili (profil anahtarları üst düzey anahtarların üzerine yazılır)."""
    global _cfg
    if _cfg is None:
        with open(ROOT / "config.yaml", encoding="utf-8") as f:
            base = yaml.safe_load(f)
        name = _profile_override or os.environ.get("LLM_PROFIL") or base.get("llm_profile")
        profiles = base.get("llm_profiles") or {}
        if name and name not in profiles:
            raise LLMError(f"config.yaml: '{name}' adlı model profili yok ({sorted(profiles)})")
        _cfg = {**base, **(profiles.get(name) or {}), "llm_profile": name, "provider":
                (profiles.get(name) or {}).get("provider", base.get("provider", "openai"))}
    return _cfg


def set_profile(name):
    """Etkin model profilini değiştirir (pipeline/baseline --profil)."""
    global _cfg, _client, _profile_override
    _profile_override, _cfg, _client = name, None, None
    cfg()


def cache_key(model, system_prompt, user_content, schema):
    blob = json.dumps({"model": model, "system": system_prompt, "user": user_content, "schema": schema},
                      ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def model_tag(c):
    """Önbellek anahtarındaki model alanı: OpenAI'da model adı (pilotla aynı), Anthropic'te + effort."""
    return c["model"] if c["provider"] == "openai" else f"{c['model']}|effort={c.get('effort')}"


def cost_usd(usage):
    c = cfg()
    pin, pout = c.get("price_input_per_1m"), c.get("price_output_per_1m")
    if pin is None or pout is None or not usage:
        return None
    cw, cr = usage.get("cache_write_tokens", 0) or 0, usage.get("cache_read_tokens", 0) or 0
    plain = usage["input_tokens"] - cw - cr
    return round(plain * pin / 1e6 + cw * c.get("price_cache_write_per_1m", pin) / 1e6
                 + cr * c.get("price_cache_read_per_1m", pin) / 1e6 + usage["output_tokens"] * pout / 1e6, 8)


def to_anthropic_schema(schema):
    """Şemayı Anthropic yapılandırılmış çıktısına uyarlar: {"type": [t, "null"], "enum": [..., None]}
    -> anyOf [{t, enum}, {null}]. Diğer her şey aynen kalır (iki sistem aynı dönüşümü kullanır)."""
    s = copy.deepcopy(schema)

    def walk(node):
        if isinstance(node, dict):
            for k in ("properties",):
                if k in node:
                    node[k] = {n: walk(v) for n, v in node[k].items()}
            if "items" in node:
                node["items"] = walk(node["items"])
            t = node.get("type")
            if isinstance(t, list) and "null" in t:
                real = [x for x in t if x != "null"]
                inner = {k: v for k, v in node.items() if k not in ("type", "enum", "description")}
                inner["type"] = real[0] if len(real) == 1 else real
                if "enum" in node:
                    inner["enum"] = [v for v in node["enum"] if v is not None]
                out = {"anyOf": [inner, {"type": "null"}]}
                if "description" in node:
                    out["description"] = node["description"]
                return out
        return node
    return walk(s)


def _get_client():
    global _client
    if _client is None:
        from dotenv import dotenv_values
        env = dotenv_values(ROOT / ".env")
        if cfg()["provider"] == "anthropic":
            import anthropic
            key = env.get("ANTHROPIC_API_KEY")
            if not key:
                raise LLMError(".env içinde ANTHROPIC_API_KEY yok")
            _client = anthropic.Anthropic(api_key=key, max_retries=0)   # tekrar denemeyi burada yapıyoruz
        else:
            from openai import OpenAI
            key = env.get("OPENAI_API_KEY")
            if not key or key == "sk-...":
                raise LLMError(".env içinde OPENAI_API_KEY yok")
            _client = OpenAI(api_key=key, max_retries=0)  # tekrar denemeyi burada kendimiz yapıyoruz
    return _client


def _request_anthropic(model, system_prompt, user_content, schema, timeout):
    c = cfg()
    resp = _get_client().messages.create(
        model=model,
        max_tokens=c.get("max_tokens", 16000),
        system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user_content}],
        output_config={"format": {"type": "json_schema", "schema": to_anthropic_schema(schema["schema"])},
                       "effort": c.get("effort", "medium")},
        timeout=timeout,
    )
    if resp.stop_reason == "refusal":
        raise LLMError(f"Model reddetti: {getattr(resp, 'stop_details', None)}")
    if resp.stop_reason == "max_tokens":
        raise LLMError("Yanıt token sınırında kesildi")
    text = next((b.text for b in resp.content if b.type == "text"), None)
    if text is None:
        raise LLMError("Yanıtta metin bloğu yok")
    u = resp.usage
    cw, cr = getattr(u, "cache_creation_input_tokens", 0) or 0, getattr(u, "cache_read_input_tokens", 0) or 0
    usage = {"input_tokens": u.input_tokens + cw + cr, "output_tokens": u.output_tokens,
             "cache_write_tokens": cw, "cache_read_tokens": cr, "model_returned": resp.model}
    return text, usage


def _request(model, system_prompt, user_content, schema, temperature, timeout):
    """Gerçek API çağrısı. (içerik metni, usage) döndürür."""
    if cfg()["provider"] == "anthropic":
        return _request_anthropic(model, system_prompt, user_content, schema, timeout)
    resp = _get_client().chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}],
        response_format=response_format(schema),
        timeout=timeout,
    )
    msg = resp.choices[0].message
    if getattr(msg, "refusal", None):
        raise LLMError(f"Model reddetti: {msg.refusal}")
    if resp.choices[0].finish_reason == "length":
        raise LLMError("Yanıt token sınırında kesildi")
    usage = {"input_tokens": resp.usage.prompt_tokens, "output_tokens": resp.usage.completion_tokens,
             "model_returned": resp.model}
    return msg.content, usage


def _retryable(exc):
    kinds = []
    for mod_name in ("openai", "anthropic"):
        try:
            mod = __import__(mod_name)
        except ImportError:
            continue
        kinds += [getattr(mod, n) for n in ("APITimeoutError", "APIConnectionError", "RateLimitError",
                                            "InternalServerError") if hasattr(mod, n)]
    return isinstance(exc, tuple(kinds)) or isinstance(exc, TimeoutError)


def _log(entry):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "llm_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def call_llm(system_prompt, user_content, schema, tag):
    """Şemaya uyan JSON'u (dict) döndürür. Önbellekte varsa API çağrısı yapmaz."""
    c = cfg()
    model = c["model"]
    key = cache_key(model_tag(c), system_prompt, user_content, schema)
    path = OUT_DIR / "cache" / f"{key}.json"
    entry = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tag": tag, "model": model,
             "profil": c.get("llm_profile"), "cache_key": key}

    if path.exists():
        with open(path, encoding="utf-8") as f:
            cached = json.load(f)
        usage = cached.get("usage") or {}
        _log({**entry, "cache_hit": True, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "sure_sn": 0.0,
              "orig_input_tokens": usage.get("input_tokens"), "orig_output_tokens": usage.get("output_tokens"),
              "orig_cost_usd": cached.get("cost_usd"), "orig_sure_sn": cached.get("sure_sn")})
        return cached["response"]

    if _request is _REAL_REQUEST and not c.get("model_verified"):
        raise LLMError("config.yaml: model_verified = false. Model erişimi doğrulanmadan gerçek API çağrısı "
                       "yapılmaz.")

    last = None
    t0 = time.perf_counter()
    for attempt in range(c.get("llm_retries", 3) + 1):
        try:
            content, usage = _request(model, system_prompt, user_content, schema, c.get("temperature", 0),
                                      c.get("llm_timeout", 120))
            break
        except Exception as exc:  # noqa: BLE001
            last = exc
            if not _retryable(exc) or attempt >= c.get("llm_retries", 3):
                _log({**entry, "cache_hit": False, "error": f"{type(exc).__name__}: {exc}", "attempt": attempt + 1})
                raise
            time.sleep(RETRY_WAIT[min(attempt, len(RETRY_WAIT) - 1)])
    else:  # pragma: no cover
        raise LLMError(f"Çağrı başarısız: {last}")
    dur = round(time.perf_counter() - t0, 3)       # tekrar denemeler ve beklemeler dahil

    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        _log({**entry, "cache_hit": False, "error": "JSON çözülemedi", **usage})
        raise LLMError(f"[{tag}] JSON çözülemedi: {exc}") from exc
    errs = validate(data, schema["schema"])
    if errs:
        _log({**entry, "cache_hit": False, "error": "şema ihlali", "detail": errs[:5], **usage})
        raise LLMError(f"[{tag}] yanıt şemaya uymuyor: {errs[:5]}")

    cost = cost_usd(usage)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "model": model, "usage": usage, "cost_usd": cost, "sure_sn": dur,
                   "created": entry["time"],
                   "request": {"system": system_prompt, "user": user_content, "schema": schema["name"]},
                   "response": data}, f, ensure_ascii=False, indent=2)
    _log({**entry, "cache_hit": False, "input_tokens": usage["input_tokens"],
          "output_tokens": usage["output_tokens"], "cost_usd": cost, "sure_sn": dur,
          "model_returned": usage.get("model_returned")})
    return data


_REAL_REQUEST = _request
