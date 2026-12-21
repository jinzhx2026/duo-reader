# 导入书非首段听书 · codex/a04-import-audio
从 1dc9c7c 分出。#330、#332 手机 EPUB 首段已有，不重复。自编 EPUB / TXT 由临时入口传 CollectionStore.receive，注入已存位置 2，正式 VolumeText → 听书 → 暂停 → 下一句跨第 4 段章标题 → 第 5 段再播放 → 暂停 → 返回。独立进程检查段号。实际 speak 只采提交、didStart、range 元数据。另用相同首句、系统音色及速率在独立校验进程测 write 交付，不回灌 UI、不保存音频。模拟器不计实际出声、音质、首声目标、断网或长听。未跑 Files 或 3D。
