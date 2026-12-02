# 来源与改动说明

- 上游仓库：https://github.com/ltczding-gif/ref-downloader
- 上游路径：skills/ref-downloader/
- 上游许可：MIT（版权与许可全文见同目录 `LICENSE`）
- 本地改动：8 个文件中 6 个逐字节一致；改动两处——scripts/run_ref_downloader.py 新增 detect_zotero_db() 按 ZOTERO_DATADIR 与各平台默认目录自动探测 zotero.sqlite（上游要求手写路径），config.example.toml 的路径示例改为自动探测说明。

本目录内容并非本项目原创。分发或二次修改时，须同时保留同目录的 `LICENSE`（上游 MIT 原文）
与本说明，不得删除或替换为其他许可。汇总登记见仓库根目录 `THIRD_PARTY_NOTICES.md` §3。
