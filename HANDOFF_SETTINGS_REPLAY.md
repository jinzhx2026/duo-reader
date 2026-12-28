# 正常完成后设置返回重读
codex/audio-completed-settings-273 从 ad194ad 隔离，保留已核取消修复9ffc5eb，正式ff838cf的ReadingLamp与56b5fb9相同。未应用session-intent。
1bbbf31 夹具；ff769fb [Duo 52355397955](https://github.com/jinzhx2026/duo-reader/actions/runs/52355397955/job/161942913951)，首轮161933418894零步骤未分配，第二轮实测红。g9首句和g12末句均正常finished，29263.130ms 已读完与100%检查通过，32490.576打开设置，32490.832清空，返回未保留。39957.118手动重读，g14 lastText误读末句。43674.026播放中开设置，43674.426 cancel，无自动重播，53757.239关闭，53765.185父页面才disappeared。XCTest L57 exit65。设置预览另有sample.stop，clearedPage探针非实例独占。原片18077396941解码2086帧，末92.937s/120.783s，最大16.923s，无音轨。未全片复看。
仅修已复现的闲置设置入口，保持清理与默认停止。相同自编两句EPUB第三段，系统自然完成，不注入完成或取消。

89940748f3e41a8d182af20fafae7dbeedd156fc [Duo 52360663553](https://github.com/jinzhx2026/duo-reader/actions/runs/52360663553/job/161951493041) 首次14步全绿，Xcode/SDK/boot 27.3 24C64，未注入编译通过。g9/g12自然完成，100%与重读提示保留，49124.225ms重读，g14首句，49543.654范围，设置56640.869 cancel，57116.185 didCancel，无自动重播并返回原段。原片18077698687解码1938帧，末198.27s/213.122s，最大46.847s，无音轨。手机相同对照随后。
