# 正常完成后设置返回重读
codex/audio-completed-settings-273 从 ad194ad 隔离，保留已核取消修复9ffc5eb，正式ff838cf的ReadingLamp与56b5fb9相同。未应用session-intent。
1bbbf31 夹具；ff769fb [Duo 52355397955](https://github.com/jinzhx2026/duo-reader/actions/runs/52355397955/job/161942913951)，首轮161933418894零步骤未分配，第二轮实测红。g9首句和g12末句均正常finished，29263.130ms 已读完与100%检查通过，32490.576打开设置，32490.832清空，返回未保留。39957.118手动重读，g14 lastText误读末句。43674.026播放中开设置，43674.426 cancel，无自动重播，53757.239关闭，53765.185父页面才disappeared。XCTest L57 exit65。设置预览另有sample.stop，clearedPage探针非实例独占。原片18077396941解码2086帧，末92.937s/120.783s，最大16.923s，无音轨。未全片复看。
仅修已复现的闲置设置入口，保持清理与默认停止。相同自编两句EPUB第三段，系统自然完成，不注入完成或取消。
