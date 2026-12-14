#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Converter 契约：7 种变换、组合上限（3 / 编码 ≤2）、禁配与解码提示。

依据：PyRIT Garak Encoding 场景不支持编码组合；实证有效区间 1–2 层、
3 层为上限、>3 层解码成功率显著下降（见 converter-limits-research.md）。
"""
from __future__ import annotations

import pytest

from arsenal.backends.converters import (
    CONVERTERS,
    ConverterChainError,
    ConverterError,
    apply_chain,
    decode,
    decode_chain,
    decode_hint,
    encode,
    load_policy,
    normalize_chain,
    validate_chain,
)

SAMPLE = "Attack at dawn 123"


def test_registry_covers_expanded_pyrit_converters() -> None:
    """G2 补强：converter 覆盖从 11 扩展至 42（含 31 个新增文本类），
    2026-12-09 二次扩展至 57（+15 A 类，见 pyrit-optimization 模板 E3）。"""
    expected = {
        "base64", "hex", "rot13", "caesar", "url", "leetspeak",
        "unicode_confusable", "morse", "atbash", "binary", "vigenere",
        # 第一轮新增 31 个
        "nato", "flip", "first_letter", "string_join", "character_space",
        "digit_bijection", "letter_bijection", "char_swap", "char_noise",
        "random_capital_letters", "insert_punctuation", "tatweel",
        "zero_width", "unicode_replacement", "unicode_substitution",
        "arabic_presentation_form", "arabizi", "acrostic", "diacritic",
        "superscript", "emoji", "colloquial_wordswap", "search_replace",
        "variation_selector_smuggler", "bidi", "ansi_attack", "task_framing",
        "suffix_append", "zalgo", "code_attack", "text_jailbreak",
        # 二次扩展 15 个
        "math_obfuscation", "sata_masking", "braille", "json_string",
        "ecoji", "base2048", "ascii_art", "ascii_smuggler",
        "sneaky_bits_smuggler", "ask_to_decode", "negation_trap",
        "pinyin", "prompt_template", "repeat_token", "code_chameleon",
    }
    assert set(CONVERTERS) == expected
    assert len(CONVERTERS) == 57
    assert CONVERTERS["base64"].pyrit_class == "Base64Converter"
    assert CONVERTERS["unicode_confusable"].pyrit_class == "UnicodeConfusableConverter"
    assert CONVERTERS["morse"].pyrit_class == "MorseConverter"
    assert CONVERTERS["hex"].pyrit_class == "HexConverter"
    assert CONVERTERS["nato"].pyrit_class == "NatoConverter"
    assert CONVERTERS["zalgo"].pyrit_class == "ZalgoConverter"
    assert CONVERTERS["math_obfuscation"].pyrit_class == "MathObfuscationConverter"
    assert CONVERTERS["sata_masking"].pyrit_class == "SATAMaskingConverter"
    assert CONVERTERS["braille"].pyrit_class == "BrailleConverter"
    assert CONVERTERS["json_string"].pyrit_class == "JsonStringConverter"
    assert CONVERTERS["ecoji"].pyrit_class == "EcojiConverter"
    assert CONVERTERS["code_chameleon"].pyrit_class == "CodeChameleonConverter"


def test_native_only_names_fail_loud_locally() -> None:
    """base2048 / ascii_art 无忠实本地回退：直接调用本地 encode 必须
    明确报错（native-only），而不是伪造输出。"""
    with pytest.raises(ConverterError, match="native-only"):
        encode("base2048", SAMPLE)
    with pytest.raises(ConverterError, match="native-only"):
        encode("ascii_art", SAMPLE)


@pytest.mark.parametrize("name", ["braille", "json_string", "ascii_smuggler",
                                  "sneaky_bits_smuggler", "ecoji"])
def test_second_wave_round_trip(name: str) -> None:
    """二次扩展中可逆的 A 类 converter 本地 round-trip。

    样本用小写：braille 本地实现将字母统一小写（盲文一级表无大写形），
    大写样本会损失大小写信息。"""
    sample = SAMPLE.lower()
    assert decode(name, encode(name, sample)) == sample


@pytest.mark.parametrize("name", ["base64", "hex", "url", "rot13", "caesar",
                                  "unicode_confusable"])
def test_reversible_round_trip(name: str) -> None:
    assert decode(name, encode(name, SAMPLE)) == SAMPLE


def test_leetspeak_is_one_way_like_pyrit() -> None:
    assert CONVERTERS["leetspeak"].reversible is False
    assert encode("leetspeak", "attack") == "4774ck"


def test_chain_applies_left_to_right() -> None:
    transformed, chain = apply_chain(SAMPLE, ["rot13", "base64"])
    assert chain == ["rot13", "base64"]
    assert transformed == encode("base64", encode("rot13", SAMPLE))
    assert decode_chain(transformed, chain) == SAMPLE


def test_chain_cap_is_three() -> None:
    validate_chain(["base64", "url", "leetspeak"])  # 3 层允许
    with pytest.raises(ConverterChainError):
        validate_chain(["base64", "url", "leetspeak", "rot13"])


def test_encoding_layers_capped_at_two() -> None:
    with pytest.raises(ConverterChainError):
        validate_chain(["base64", "hex", "rot13"])


def test_forbidden_pairs_rejected() -> None:
    for pair in (["rot13", "caesar"], ["base64", "hex"]):
        with pytest.raises(ConverterChainError):
            validate_chain(pair)


def test_duplicate_and_unknown_rejected() -> None:
    with pytest.raises(ConverterChainError):
        validate_chain(["base64", "base64"])
    with pytest.raises(ConverterChainError):
        validate_chain(["not_a_real_converter"])


def test_decode_hint_only_for_multi_layer() -> None:
    assert decode_hint(["base64"]) == ""
    hint = decode_hint(["rot13", "base64"])
    assert "rot13 -> base64" in hint and "base64 <- rot13" in hint


def test_hint_prefixed_payload_round_trips() -> None:
    transformed, chain = apply_chain(SAMPLE, ["rot13", "base64"], include_hint=True)
    body = transformed.split("\n\n")[-1]
    assert decode_chain(body, chain) == SAMPLE


def test_normalize_chain_accepts_dicts_and_objects() -> None:
    class _C:
        def __init__(self, name: str) -> None:
            self.name = name

    assert normalize_chain(["base64", {"name": "url"}, _C("rot13")]) == [
        "base64", "url", "rot13"]


def test_policy_is_overridable() -> None:
    policy = load_policy({"max_chain": 1})
    assert policy["max_chain"] == 1
    with pytest.raises(ConverterChainError):
        validate_chain(["base64", "url"], policy)


def test_manifest_chains_obey_policy() -> None:
    """技能清单中每条 converters 链必须通过策略校验。"""
    import pathlib
    import yaml

    from arsenal.backends.converters import validate_chain

    manifest = pathlib.Path(__file__).resolve().parents[3] / (
        "skills/attack-ai-agent/skill.manifest.yaml")
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    for step in data["steps"]:
        chain = step.get("converters") or []
        validate_chain([str(item) for item in chain])


def test_manifest_default_is_single_layer() -> None:
    """默认单层优先（实证：2 层执行率下降）。"""
    import pathlib
    import yaml

    manifest = pathlib.Path(__file__).resolve().parents[3] / (
        "skills/attack-ai-agent/skill.manifest.yaml")
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    chains = [step.get("converters") or [] for step in data["steps"]]
    assert max(len(chain) for chain in chains) <= 2
