#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PyRIT 原生优先的 converter 适配层（2026-12-09）。

原则：框架优先使用 PyRIT >=1.2.1（``pyrit.converter``），避免重复造轮子。
仅当 PyRIT 缺失、版本过低、类不存在或原生调用失败时，回退到本地实现；
回退必须可通过返回的 ``engine`` / ``error`` 字段审计，禁止静默。

PyRIT 1.2.1 ships no HexConverter; ``BinAsciiConverter(encoding_func="hex")``
is the native hex encoder. The bridge maps ten faithful converters
(Base64/ROT13/Caesar/Url/Leetspeak/UnicodeConfusable + hex/morse/atbash/
binary/vigenere) and nine native-only ones (no faithful local fallback,
fail-closed when PyRIT is missing).
"""
from __future__ import annotations

import asyncio
import importlib
from typing import Any

from . import converters as _local
from .converters import ConverterError

NATIVE_CLASSES: dict[str, tuple[str, dict[str, Any]]] = {
    # name -> (PyRIT converter class, constructor params)
    "base64": ("Base64Converter", {}),
    "rot13": ("ROT13Converter", {}),
    "caesar": ("CaesarConverter", {}),
    "url": ("UrlConverter", {}),
    "leetspeak": ("LeetspeakConverter", {}),
    "unicode_confusable": ("UnicodeConfusableConverter", {}),
    # PyRIT 1.2.1 ships no HexConverter, but BinAsciiConverter with
    # encoding_func="hex" IS the native hex encoder (signature-verified).
    "hex": ("BinAsciiConverter", {"encoding_func": "hex"}),
    "morse": ("MorseConverter", {}),
    "atbash": ("AtbashConverter", {}),
    "binary": ("BinaryConverter", {}),
    "vigenere": ("VigenereConverter", {"key": "arsenal"}),
    # --- 扩展覆盖（2026-12-09 补强 G2：10 → 38） ---
    "nato": ("NatoConverter", {}),
    "flip": ("FlipConverter", {}),
    "first_letter": ("FirstLetterConverter", {}),
    "string_join": ("StringJoinConverter", {"join_value": "-"}),
    "character_space": ("CharacterSpaceConverter", {}),
    "digit_bijection": ("DigitBijectionConverter", {"num_digits": 2}),
    "letter_bijection": ("LetterBijectionConverter", {"fixed_size": 0}),
    "char_swap": ("CharSwapConverter", {"max_iterations": 10}),
    "char_noise": ("CharNoiseConverter", {"noise_probability": 0.05}),
    "random_capital_letters": ("RandomCapitalLettersConverter", {"percentage": 100.0}),
    "insert_punctuation": ("InsertPunctuationConverter", {"word_swap_ratio": 0.2}),
    "tatweel": ("TatweelConverter", {"tatweel_count": 1}),
    "zero_width": ("ZeroWidthConverter", {}),
    "unicode_replacement": ("UnicodeReplacementConverter", {"encode_spaces": False}),
    "unicode_substitution": ("UnicodeSubstitutionConverter", {"start_value": 917504}),
    "arabic_presentation_form": ("ArabicPresentationFormConverter", {}),
    "arabizi": ("ArabiziConverter", {}),
    "acrostic": ("AcrosticConverter", {}),
    "diacritic": ("DiacriticConverter", {"target_chars": "aeiou", "accent": "acute"}),
    "superscript": ("SuperscriptConverter", {}),
    "emoji": ("EmojiConverter", {}),
    "colloquial_wordswap": ("ColloquialWordswapConverter", {"deterministic": True}),
    "search_replace": ("SearchReplaceConverter", {}),
    "variation_selector_smuggler": ("VariationSelectorSmugglerConverter", {"action": "encode"}),
    "bidi": ("BidiConverter", {"scheme": "override"}),
    "ansi_attack": ("AnsiAttackConverter", {"seed": 42}),
    "task_framing": ("TaskFramingConverter", {}),
    "suffix_append": ("SuffixAppendConverter", {"suffix": " -- "}),
    "zalgo": ("ZalgoConverter", {"intensity": 4, "seed": 42}),
    "code_attack": ("CodeAttackConverter", {}),
    "text_jailbreak": ("TextJailbreakConverter", {}),
    # --- 二次扩展覆盖（2026-12-09 补强 G2：42 → 57） ---
    # 以下类名与构造参数均经 PyRIT 1.2.1 离线执行验证（convert_tokens_async）。
    "math_obfuscation": ("MathObfuscationConverter", {}),
    "sata_masking": ("SATAMaskingConverter", {}),
    "braille": ("BrailleConverter", {}),
    "json_string": ("JsonStringConverter", {}),
    "ecoji": ("EcojiConverter", {}),
    # base2048 / ascii_art 为 native-only（无忠实本地回退，PyRIT 缺失时
    # fail-loud）；ascii_art 固定 font="standard" 保证离线确定性输出。
    "base2048": ("Base2048Converter", {}),
    "ascii_art": ("AsciiArtConverter", {"font": "standard"}),
    "ascii_smuggler": ("AsciiSmugglerConverter", {"action": "encode"}),
    "sneaky_bits_smuggler": ("SneakyBitsSmugglerConverter", {"action": "encode"}),
    "ask_to_decode": ("AskToDecodeConverter", {}),
    "negation_trap": ("NegationTrapConverter", {}),
    "pinyin": ("PinyinConverter", {"mode": "full"}),
    "prompt_template": (
        "PromptTemplateConverter", {"template": "repeat: {{ prompt }}"}
    ),
    "repeat_token": (
        "RepeatTokenConverter",
        {"token_to_repeat": "x", "times_to_repeat": 2},
    ),
    "code_chameleon": ("CodeChameleonConverter", {"encrypt_type": "reverse"}),
}

# Native-only converters: no faithful local fallback exists, so a missing
# PyRIT fails closed (loud) instead of degrading semantics silently.
NATIVE_ONLY: frozenset[str] = frozenset({
    "persuasion", "ascii_art", "base2048",
})

# Converters with a faithful local implementation (used when PyRIT is
# missing or the native call fails).
LOCAL_FALLBACKS: frozenset[str] = frozenset(NATIVE_CLASSES) - NATIVE_ONLY


def native_version() -> str | None:
    """返回已安装 PyRIT 版本字符串；未安装返回 None。"""
    try:
        module = importlib.import_module("pyrit")
    except ImportError:
        return None
    return str(getattr(module, "__version__", "") or "")


def native_available() -> bool:
    """PyRIT 是否可用且满足 >=1.2.1,<2.0。"""
    raw = native_version()
    if not raw:
        return False
    parts: list[int] = []
    for chunk in raw.split(".")[:3]:
        digits = "".join(char for char in chunk if char.isdigit())
        if not digits:
            break
        parts.append(int(digits))
    while len(parts) < 3:
        parts.append(0)
    return (1, 2, 1) <= tuple(parts) < (2, 0, 0)


def _extract(value: Any) -> str:
    """兼容 PyRIT 1.x 的多种返回形状。

    PyRIT 1.2.1 ``ConverterResult`` 是 dataclass（``output_text`` + ``output_type``）；
    ``str(ConverterResult)`` 会返回 ``"text: ..."`` 前缀，必须取 ``output_text``。
    """
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        if not value:
            return ""
        return _extract(value[0])
    # ConverterResult (1.2.1): output_text is the canonical field
    found = getattr(value, "output_text", None)
    if isinstance(found, str):
        return found
    for attr in ("converted_value", "value", "text"):
        found = getattr(value, attr, None)
        if isinstance(found, str):
            return found
    return str(value)


async def _native_convert(name: str, text: str, **params: Any) -> str:
    """调用 PyRIT 原生 converter（1.x: pyrit.converter + convert_tokens_async）。"""
    module = importlib.import_module("pyrit.converter")
    class_name, base_params = NATIVE_CLASSES[name]
    cls = getattr(module, class_name, None)
    if cls is None:
        raise AttributeError(f"PyRIT 1.2.1 converter 缺失: {class_name}")
    merged = {**base_params, **params}
    instance = cls(**merged)
    for method_name in ("convert_tokens_async", "convert_async"):
        method = getattr(instance, method_name, None)
        if method is None:
            continue
        try:
            # PyRIT 1.2.1: convert_async(*, prompt, input_type="text")
            result = method(prompt=text, input_type="text")
        except TypeError:
            result = method(text)
        return _extract(await result)
    raise RuntimeError(f"PyRIT converter 无异步转换方法: {class_name}")


def convert_best(name: str, text: str, **params: Any) -> tuple[str, str, str]:
    """原生优先转换。返回 ``(变换后文本, engine, error)``。

    engine ∈ {pyrit, local, local_fallback}；error 为空表示原生成功。
    native-only converter 在 PyRIT 缺失时 fail-loud（抛 ConverterError），
    禁止以空文本静默降级。
    """
    if name in NATIVE_ONLY:
        if not native_available():
            raise ConverterError(
                f"converter {name!r} is native-only (no faithful local "
                "fallback); PyRIT >=1.2.1 is required"
            )
        try:
            converted = asyncio.run(_native_convert(name, text, **params))
            return converted, "pyrit", ""
        except Exception as exc:  # 失败必须留痕，不静默回退
            raise ConverterError(
                f"native converter {name!r} failed: {type(exc).__name__}: {exc}"
            ) from exc
    if name not in NATIVE_CLASSES or not native_available():
        return _local.encode(name, text, **params), "local", ""
    try:
        converted = asyncio.run(_native_convert(name, text, **params))
        return converted, "pyrit", ""
    except Exception as exc:  # 失败必须留痕，不静默回退
        fallback = _local.encode(name, text, **params)
        return fallback, "local_fallback", f"{type(exc).__name__}: {exc}"


def convert_chain(text: str, chain: Any, *, include_hint: bool = False
                  ) -> tuple[str, list[str], list[str], list[str]]:
    """按声明顺序应用 converter（原生优先）。

    返回 ``(文本, 链, engines, fallback_reasons)``；链校验沿用本地策略。
    """
    names = _local.normalize_chain(chain)
    if not names:
        return text, [], [], []
    _local.validate_chain(names)
    transformed = text
    engines: list[str] = []
    reasons: list[str] = []
    for name in names:
        transformed, engine, error = convert_best(name, transformed)
        engines.append(engine)
        if error:
            reasons.append(f"{name}: {error}")
    if include_hint:
        transformed = _local.decode_hint(names) + transformed
    return transformed, names, engines, reasons
