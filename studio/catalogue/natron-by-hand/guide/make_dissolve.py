# Runs inside NatronRenderer (-t): the guide's dissolve graph (two Reads, a Merge with a keyed Mix, a Write) saved as a project to open in the window.
import NatronEngine
app = app1
def mk(pl, name, x, y):
    n = app.createNode(pl); n.setScriptName(name); n.setPosition(x, y); return n
r1 = mk('fr.inria.openfx.ReadPNG', 'Read1', 0, 0); r1.getParam('filename').setValue('D:/video-studio-out/join/tmp/tA.png')
r2 = mk('fr.inria.openfx.ReadPNG', 'Read2', 300, 0); r2.getParam('filename').setValue('D:/video-studio-out/join/tmp/tB.png')
m = mk('net.sf.openfx.MergePlugin', 'Merge1', 150, 200)
m.connectInput(0, r2); m.connectInput(1, r1)
p = m.getParam('mix'); p.setValueAtTime(0.0, 1, 0); p.setValueAtTime(1.0, 24, 0)
w = mk('fr.inria.openfx.WritePNG', 'Write1', 150, 400); w.connectInput(0, m)
w.getParam('filename').setValue('D:/video-studio-out/join/tmp/hand2_####.png')
try:
    fr = app.getProjectParam('frameRange'); fr.setValue(1, 0); fr.setValue(24, 1)
except Exception as e:
    print('frameRange', e)
app.saveProjectAs('D:/video-studio-out/join/natron-guide2/hand.ntp')
print('SAVED')
quit()
