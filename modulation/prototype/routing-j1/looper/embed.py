"""Re-embed the shared C++ recorder in the standalone file."""
from pathlib import Path
import base64
page=Path('../../studies/joystick/Rastouille-J.html')
s=page.read_text()
a=s.index("/* WASM */")+len('/* WASM */')
b=s.index('/* END WASM */',a)
page.write_text(s[:a]+"'"+base64.b64encode(Path('build/gesture.wasm').read_bytes()).decode()+"'"+s[b:])
