# /// script
# requires-python = ">=3.10"
# dependencies = ["unicorn>=2.1.3", "pyelftools", "pillow>=12.1"]
# ///
"""Execute the built M33 render function and compare to the offline WASM and Chrome PNG."""
import base64, json, struct, subprocess, sys
from pathlib import Path
from elftools.elf.elffile import ELFFile
from PIL import Image
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS
from unicorn.arm_const import UC_CPU_ARM_CORTEX_M33,UC_ARM_REG_R0,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC

root=Path(__file__).resolve().parents[1]
machine=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
machine.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M33)
machine.mem_map(0x10000000,0x400000)
machine.mem_map(0x20000000,0x80000)
with open(sys.argv[1],"rb") as f:
    elf=ELFFile(f)
    symbols={s.name:s for s in elf.get_section_by_name('.symtab').iter_symbols()}
    for seg in elf.iter_segments():
        if seg['p_type']=='PT_LOAD' and seg['p_filesz']:
            machine.mem_write(seg['p_vaddr'],seg.data())
def call(name):
    exit_pc=0x103fff00
    machine.reg_write(UC_ARM_REG_SP,0x2007fff0)
    machine.reg_write(UC_ARM_REG_LR,exit_pc|1)
    machine.emu_start(symbols[name]['st_value']|1,exit_pc,count=1_000_000)
    assert machine.reg_read(UC_ARM_REG_PC)==exit_pc
    return machine.reg_read(UC_ARM_REG_R0)
view,fb=call('view'),call('pixels')
sc=next(s for k,s in symbols.items() if '6scenesE' in k)
data=machine.mem_read(sc['st_value'],sc['st_size'])
cases=[bytes(data[i:i+485]) for i in range(0,len(data),485)]
for p in range(1,100):
    n=[1,2,4,8,16,32][p%6]
    bar=p%n+1
    fields=[f'{n} BARS > 32','PTN 99 IN 32 BARS','# STOP ~ BPM',f'{40+p*2}.2','BEAT ~ 16B RAMP',
            ['OFF > /16','7:4 > *24','> 178.0','16 BARS'][p%4],['OUT A /16 > *24 ~ BEAT IN 32 BARS +5','A/16 B/16 C/16 D/16 E/16 F/16','= SELECT JACK ~ PRESS FOR *1'][p%3]]
    cases.append(bytes([p,bar,1+p%16,n,(p*29)%256,p%2])+b''.join(s.encode().ljust(64,b'\0') for s in fields)+bytes([0,0,16])+bytes(28))
js="""
const fs=require('fs');
const b=fs.readFileSync('Tapage.html','utf8').split('/* LCD WASM */')[1].split("'")[1];
const d=new WebAssembly.Instance(new WebAssembly.Module(Buffer.from(b,'base64'))).exports;
const frames=fs.readFileSync(0);
for(let i=0;i<frames.length;i+=485){
  new Uint8Array(d.memory.buffer,d.view(),485).set(frames.subarray(i,i+485));
  if(d.render())throw Error('LCD overflow on frame '+(i/485));
  process.stdout.write(Buffer.from(new Uint8Array(d.memory.buffer,d.pixels(),40960)));
}
"""
wasm=subprocess.check_output(['node','-e',js],cwd=root,input=b''.join(cases))
assert len(wasm)==len(cases)*40960
for i,case in enumerate(cases):
    machine.mem_write(view,case)
    assert call('render')==0,i
    arm=machine.mem_read(fb,40960)
    assert arm==wasm[i*40960:(i+1)*40960],i
    if i==1:
        image=Image.open(root/'LCD-160x128.png').convert('RGB')
        assert image.size==(160,128)
        words=[(r>>3)<<11|(g>>2)<<5|b>>3 for r,g,b in image.get_flattened_data()]
        assert arm==struct.pack('<20480H',*words),'bench scene 2 differs from Chrome'
print(f'ARM M33 emulation and WASM match on {len(cases)} frames. Scene 2 matches the 20,480 Chrome pixels.')
