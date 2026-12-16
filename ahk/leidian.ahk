; 雷电模拟器相关设置
#IfWinActive, ahk_exe dnplayer.exe

; 向上滚动滚轮：模拟从上 1/4 处匀速滑到下 1/4 处（通常对应内容向下拉）
WheelUp::SwipeLeidian("down")

; 向下滚动滚轮：模拟从下 1/4 处匀速滑到上 1/4 处（通常对应内容向上拉）
WheelDown::SwipeLeidian("up")

SwipeLeidian(direction)
{
    ; 设置坐标模式为相对于当前激活窗口
    CoordMode, Mouse, Window
    
    ; 保存当前鼠标位置
    MouseGetPos, oldX, oldY
    
    ; 获取当前窗口的宽高
    WinGetPos, , , W, H, A
    
    ; 计算关键坐标点
    centerX := W / 2
    
    if (direction = "up") {
        startY := H * 5 / 6
        endY := 0
    } else {
        startY := H / 5
        endY := H
    }

    ; --- 执行动作 ---
    ; 1. 快速移动到起点
    MouseMove, centerX, startY, 0
    ; 2. 按下鼠标
    Click, Down
    ; 3. 匀速滑动到终点 (速度参数 10 可以根据需要调整，0最快，数值越大越慢越匀速)
    MouseMove, centerX, endY, 9
    ; 4. 松开鼠标
    Click, Up
    ; 5. 回到之前鼠标所在的地方
    MouseMove, oldX, oldY, 0
    
    return
}

; 自动滑动
^l::
	if (leidianIsMoving = 0)
    {
        leidianIsMoving := 1
        SetTimer, LeidianMoveDown, 9000
        MirrorStart()
        ; 注意使用TrayTip时，文件编码必须是UTF-8 with BOM
        TrayTip, 自动刷鼠标, 向上移动已启动!
    }
    else
    {
        leidianIsMoving := 0
        SetTimer, LeidianMoveDown, Off
        MirrorStop()
        TrayTip, 自动刷鼠标, 向上移动已停止!
    }
return

LeidianMoveDown:
{
    SwipeLeidian("up")
    return
}

; --- 屏幕三分镜像 ---
; 把当前窗口竖直切分为左/中/右三份，将中间一份原样复制显示到左右两侧
; 用 DWM 缩略图实现：由桌面合成器随窗口画面自动刷新，不需要定时截屏，
; 画面无额外延迟且几乎不占 CPU
; (全局变量 leidianMirrorOn 的初始化在 leidian.global.ahk)

MirrorStart()
{
    global leidianMirrorOn, leidianMirrorLeftHwnd, leidianMirrorRightHwnd
    global leidianMirrorLeftThumb, leidianMirrorRightThumb

    ; 获取当前窗口（雷电模拟器）的句柄、位置和大小
    WinGet, srcHwnd, ID, A
    WinGetPos, winX, winY, winW, winH, A

    thirdW := winW // 3
    midW := winW - 2 * thirdW
    rightX := winX + thirdW + midW

    ; 创建左右两个覆盖窗口：无边框、置顶、鼠标穿透、不抢焦点
    ; 必须加 -DPIScale，否则高分屏下 Gui 会把 w/h 按系统缩放比例放大，与 WinGetPos 返回的物理像素对不上
    Gui, LeidianMirrorLeft: +AlwaysOnTop -Caption -SysMenu +ToolWindow +E0x20 -DPIScale +HwndleidianMirrorLeftHwnd
    Gui, LeidianMirrorLeft: Color, Black
    Gui, LeidianMirrorLeft: Show, NoActivate x%winX% y%winY% w%thirdW% h%winH%, LeidianMirrorLeft
    WinSet, Transparent, 255, ahk_id %leidianMirrorLeftHwnd%

    Gui, LeidianMirrorRight: +AlwaysOnTop -Caption -SysMenu +ToolWindow +E0x20 -DPIScale +HwndleidianMirrorRightHwnd
    Gui, LeidianMirrorRight: Color, Black
    Gui, LeidianMirrorRight: Show, NoActivate x%rightX% y%winY% w%thirdW% h%winH%, LeidianMirrorRight
    WinSet, Transparent, 255, ahk_id %leidianMirrorRightHwnd%

    ; 注册 DWM 缩略图：把源窗口画面实时映射到两个覆盖窗口
    ; 注意：Ptr* 输出参数必须预先赋值，否则 #Warn 会报 "has not been assigned a value"
    leidianMirrorLeftThumb := 0
    leidianMirrorRightThumb := 0
    DllCall("dwmapi\DwmRegisterThumbnail", "Ptr", leidianMirrorLeftHwnd, "Ptr", srcHwnd, "Ptr*", leidianMirrorLeftThumb, "Int")
    DllCall("dwmapi\DwmRegisterThumbnail", "Ptr", leidianMirrorRightHwnd, "Ptr", srcHwnd, "Ptr*", leidianMirrorRightThumb, "Int")

    ; DWM_THUMBNAIL_PROPERTIES 结构（48 字节）：
    ;   dwFlags(0) / rcDestination(4) / rcSource(20) / opacity(36) / fVisible(40) / fSourceClientAreaOnly(44)
    ; 源窗口按 1:1 映射到目标矩形（宽度都是 winW），把目标矩形整体左移一个 thirdW，
    ; 覆盖窗口里就只露出源窗口的中间 1/3 区域；窗口宽度不能整除 3 时把多出的 1~2 像素居中裁掉
    cropX := thirdW + (midW - thirdW) // 2
    VarSetCapacity(props, 48, 0)
    NumPut(0x1 | 0x4 | 0x8, props, 0, "UInt")      ; DWM_TNP_RECTDESTINATION | DWM_TNP_OPACITY | DWM_TNP_VISIBLE
    NumPut(-cropX, props, 4, "Int")                ; rcDestination.left
    NumPut(0, props, 8, "Int")                     ; rcDestination.top
    NumPut(winW - cropX, props, 12, "Int")         ; rcDestination.right
    NumPut(winH, props, 16, "Int")                 ; rcDestination.bottom
    NumPut(255, props, 36, "UChar")                ; opacity
    NumPut(1, props, 40, "Int")                    ; fVisible
    DllCall("dwmapi\DwmUpdateThumbnailProperties", "Ptr", leidianMirrorLeftThumb, "Ptr", &props, "Int")
    DllCall("dwmapi\DwmUpdateThumbnailProperties", "Ptr", leidianMirrorRightThumb, "Ptr", &props, "Int")

    leidianMirrorOn := 1
}

MirrorStop()
{
    global leidianMirrorOn, leidianMirrorLeftThumb, leidianMirrorRightThumb

    if (!leidianMirrorOn)
        return
    leidianMirrorOn := 0

    ; 注销 DWM 缩略图，再销毁覆盖窗口
    DllCall("dwmapi\DwmUnregisterThumbnail", "Ptr", leidianMirrorLeftThumb)
    DllCall("dwmapi\DwmUnregisterThumbnail", "Ptr", leidianMirrorRightThumb)
    Gui, LeidianMirrorLeft: Destroy
    Gui, LeidianMirrorRight: Destroy
}

#IfWinActive