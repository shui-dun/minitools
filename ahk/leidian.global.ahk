; 初始化一个全局变量来跟踪状态 (0=停止, 1=运行)
leidianIsMoving := 0

; 屏幕三分镜像状态 (0=关闭, 1=开启) 和刷新间隔(毫秒)
; 注意：ahk.ahk 是在快捷键定义之后 #Include leidian.ahk 的，
; 所以全局变量初始化必须放在这里(所有快捷键/标签之前)才会被执行
leidianMirrorOn := 0
leidianMirrorInterval := 50  ; 越小越流畅，CPU 占用也越高