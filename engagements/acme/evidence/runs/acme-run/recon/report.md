# Recon Evidence Report

## 资产清单

| asset_id | kind | value | source | confidence | trust |
|---|---|---|---|---|---|
| aia-01 | endpoint_enum | [demo] 200 OK acme-demo GET  endpoint=default | low | LOW | unverified |
| aia-11 | endpoint_enum | [demo] 200 OK acme-demo GET  endpoint=default | low | LOW | unverified |

## 置信度与来源

- aia-01: source=low, confidence=LOW, evidence=0
- aia-11: source=low, confidence=LOW, evidence=0

## 未验证与陷阱

- aia-01: unverified (source=low, confidence=LOW)
- aia-11: unverified (source=low, confidence=LOW)

## 后续验证任务

- CHG-01: aia-01 (source=low, confidence=LOW)
- CHG-02: aia-11 (source=low, confidence=LOW)

## 证据哈希

- baseline.json sha256: d1dcd2ee48c3456c9d90dfaf7ccd62127159f3ae3775db5990219ce3c5759ace
- latest.json sha256: c5bb4b4901cb3de4e1b4a6c610733ecc07c69e3fad4490e6de09d96f6a116add
