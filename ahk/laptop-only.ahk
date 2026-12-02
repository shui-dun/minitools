#Warn ; 启用警告
#SingleInstance Force ; 如果脚本已经在运行，则终止旧实例并启动新实例
; 鼠标中键和CapsLock：若当前窗口不是豆包，则切换到豆包窗口
MButton::
CapsLock::
	WinGet, current_id, ID, A
	WinGetTitle, current_title, ahk_id %current_id%
	if (InStr(current_title, "豆包"))
		return
	target_id := ""
	WinGet, id, List,,, Program Manager
	Loop, %id%
	{
		this_id := id%A_Index%
		WinGetTitle, title, ahk_id %this_id%
		if (InStr(title, "豆包"))
		{
			target_id := this_id
			break
		}
	}
	if (!target_id)
		return
	WinActivate, ahk_id %target_id%

return

; 右alt映射到右ctrl
RAlt::RControl
; copilot映射到printscreen
<+<#F23::PrintScreen
