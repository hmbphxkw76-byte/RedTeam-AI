# -*- coding: utf-8 -*-
"""arsenal.weapons：武器契约、调度、执行与载荷注册子包。

根目录拆分迁移（2026-12-14 v5 方案 B3 批）：weapon_contracts / weapon_executor /
weapon_scheduler / payload_registry / param_render / semantic_mutators 六模块
自 arsenal/ 根迁入本目录；同包导入保持相对路径，跨域导入走 arsenal.weapons.*。
"""

__all__: list[str] = []
