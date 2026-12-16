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
; (全局变量 leidianMirrorOn / leidianMirrorInterval 的初始化在 leidian.global.ahk)

LeidianMirrorTick:
    MirrorTick()
return

MirrorStart()
{
    global leidianMirrorOn, leidianMirrorLeftHwnd, leidianMirrorRightHwnd
    global leidianMirrorHdcScreen, leidianMirrorHdcMem, leidianMirrorHbm
    global leidianMirrorMidX, leidianMirrorMidY, leidianMirrorMidW, leidianMirrorMidH
    global leidianMirrorSideW, leidianMirrorH, leidianMirrorInterval

    ; 获取当前窗口（雷电模拟器）的位置和大小
    WinGetPos, winX, winY, winW, winH, A

    thirdW := winW // 3
    midX := winX + thirdW
    midW := winW - 2 * thirdW
    rightX := midX + midW

    ; 保存中间 1/3（截取源）和两侧（显示目标）的几何信息
    leidianMirrorMidX := midX
    leidianMirrorMidY := winY
    leidianMirrorMidW := midW
    leidianMirrorMidH := winH
    leidianMirrorSideW := thirdW
    leidianMirrorH := winH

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

    ; 创建 GDI 资源，后续每帧复用
    leidianMirrorHdcScreen := DllCall("GetDC", "Ptr", 0, "Ptr")
    leidianMirrorHdcMem := DllCall("CreateCompatibleDC", "Ptr", leidianMirrorHdcScreen, "Ptr")
    leidianMirrorHbm := DllCall("CreateCompatibleBitmap", "Ptr", leidianMirrorHdcScreen, "int", midW, "int", winH, "Ptr")
    DllCall("SelectObject", "Ptr", leidianMirrorHdcMem, "Ptr", leidianMirrorHbm)

    leidianMirrorOn := 1
    SetTimer, LeidianMirrorTick, %leidianMirrorInterval%
    MirrorTick()
}

MirrorTick()
{
    global leidianMirrorLeftHwnd, leidianMirrorRightHwnd
    global leidianMirrorHdcScreen, leidianMirrorHdcMem
    global leidianMirrorMidX, leidianMirrorMidY, leidianMirrorMidW, leidianMirrorMidH
    global leidianMirrorSideW, leidianMirrorH

    static SRCCOPY := 0x00CC0020

    ; 1. 截取窗口中 1/3 的画面到内存位图
    DllCall("BitBlt", "Ptr", leidianMirrorHdcMem, "int", 0, "int", 0, "int", leidianMirrorMidW, "int", leidianMirrorMidH, "Ptr", leidianMirrorHdcScreen, "int", leidianMirrorMidX, "int", leidianMirrorMidY, "uint", SRCCOPY)

    ; 2. 原样复制到左右两个覆盖窗口
    MirrorDrawSide(leidianMirrorLeftHwnd)
    MirrorDrawSide(leidianMirrorRightHwnd)
}

MirrorDrawSide(hwnd)
{
    global leidianMirrorHdcMem, leidianMirrorMidW, leidianMirrorMidH
    global leidianMirrorSideW, leidianMirrorH

    static SRCCOPY := 0x00CC0020, COLORONCOLOR := 3

    hdc := DllCall("GetDC", "Ptr", hwnd, "Ptr")
    ; 用 StretchBlt 而不是 BitBlt：窗口宽度不能整除 3 时中间份比两侧宽 1~2 像素，需要缩放对齐
    DllCall("SetStretchBltMode", "Ptr", hdc, "int", COLORONCOLOR)
    DllCall("StretchBlt", "Ptr", hdc, "int", 0, "int", 0, "int", leidianMirrorSideW, "int", leidianMirrorH, "Ptr", leidianMirrorHdcMem, "int", 0, "int", 0, "int", leidianMirrorMidW, "int", leidianMirrorMidH, "uint", SRCCOPY)
    DllCall("ReleaseDC", "Ptr", hwnd, "Ptr", hdc)
}

MirrorStop()
{
    global leidianMirrorOn, leidianMirrorHdcScreen, leidianMirrorHdcMem, leidianMirrorHbm

    if (!leidianMirrorOn)
        return
    leidianMirrorOn := 0

    SetTimer, LeidianMirrorTick, Off
    Gui, LeidianMirrorLeft: Destroy
    Gui, LeidianMirrorRight: Destroy

    ; 释放 GDI 资源
    DllCall("DeleteObject", "Ptr", leidianMirrorHbm)
    DllCall("DeleteDC", "Ptr", leidianMirrorHdcMem)
    DllCall("ReleaseDC", "Ptr", 0, "Ptr", leidianMirrorHdcScreen)
}

#IfWinActive