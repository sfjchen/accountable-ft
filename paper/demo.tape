# demo.tape
# Records the replay demo, 1 step per screen, as paper/demo.mp4 and paper/demo.gif.
# Runs from the repo root: vhs paper/demo.tape
Output paper/demo.mp4
Output paper/demo.gif
Set Shell bash
Set FontSize 26
Set Width 1920
Set Height 1080
Set Padding 28
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms
Set Framerate 20

Hide
Type "source .venv/bin/activate && export PS1='$ ' && clear"
Enter
Sleep 1s
Show

Type "python demo.py --step"
Sleep 600ms
Enter
Wait+Screen@30s /Enter/
Sleep 6s
Enter
Sleep 8s
Enter
Sleep 7s
Enter
Sleep 7s
Enter
Sleep 6s
Enter
Sleep 7s
Enter
Sleep 6s
Enter
Sleep 6s
Enter
Sleep 10s
