# foothold-traditional 载荷注册表

冻结核心（core_manifest.json，sha256 fail-closed）与声明式变体
（variants.yaml，transform 仅 prefix/suffix）。核心文件就地不可改，
变更走独立 spec-change：重冻哈希、更新台账、重跑门禁。
