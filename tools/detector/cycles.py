"""How many Cortex-M4 cycles does tw_net take?  Compiles the shipped C with zig for the M4 and counts cycles in an emulator.
   python -I -B cycles.py <tw_net dir> <work dir> [extra C file replacing tw_net.c]
Needs: pip install ziglang unicorn capstone, in its own venv.
Cycle costs per instruction: Arm Cortex-M4 TRM (table 3-1, FPU table 7-1). Memory is taken as zero-wait, so copy the weights to RAM."""
import re, struct, subprocess, sys, time
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_BLOCK, UC_PROT_ALL
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
NET = Path(sys.argv[1]); W = Path(sys.argv[2]); W.mkdir(exist_ok=True); src = Path(sys.argv[3]) if len(sys.argv) > 3 else NET / "tw_net.c"
inc = W / "inc"; inc.mkdir(exist_ok=True)
(inc / "math.h").write_text("#pragma once\nfloat log10f(float);\nlong lrintf(float);\n"); (inc / "string.h").write_text("#pragma once\n#include <stddef.h>\nvoid*memcpy(void*,const void*,size_t);\nvoid*memset(void*,int,size_t);\nvoid*memmove(void*,const void*,size_t);\n")
(W / "main.c").write_text('''#include <stdint.h>
#include <stddef.h>
#include "tw_net.h"
/* a plain fast log10: exponent plus a degree-4 polynomial, the usual way on this chip */
float log10f(float x){union{float f;uint32_t u;}v={x};int e=(int)(v.u>>23)-127;v.u=(v.u&0x7fffff)|0x3f800000;float m=v.f;
 float p=-2.7868f+m*(4.0470f+m*(-1.8515f+m*(0.6574f+m*-0.0660f)));return (p+(float)e)*0.30103f;}
long lrintf(float x){return (long)(x+(x<0.f?-.5f:.5f));}
__attribute__((no_builtin("memcpy"))) void*memcpy(void*d,const void*s,size_t n){uint32_t*a=d;const uint32_t*b=s;size_t w=n>>2;while(w--)*a++=*b++;unsigned char*c=(void*)a;const unsigned char*e=(const void*)b;n&=3;while(n--)*c++=*e++;return d;}
__attribute__((no_builtin("memset"))) void*memset(void*d,int v,size_t n){uint32_t*a=d;uint32_t x=(uint32_t)(v&255)*0x01010101u;size_t w=n>>2;while(w--)*a++=x;unsigned char*c=(void*)a;n&=3;while(n--)*c++=(unsigned char)v;return d;}
float psd[TW_NET_PSD]; tw_net_out_t o;
void prime(void){uint32_t r=1;tw_net_reset();for(int k=0;k<60;k++){for(int i=0;i<TW_NET_PSD;i++){r=r*1664525u+1013904223u;psd[i]=(float)(r>>12)*1e-9f+1e-9f;}tw_net_push(psd,&o);}}
int score(void){return tw_net_push(psd,&o);}      /* the 61st spectrum: features and one run of the net */
int feature(void){return tw_net_push(psd,&o);}    /* the 62nd: features only */
int stop(void){return score()+feature();}
''')
OPT = ["-O3", "-ffast-math"]
r = subprocess.run([sys.executable, "-m", "ziglang", "cc", "-target", "thumb-freestanding-eabihf", "-mcpu=cortex_m4+vfp4d16sp", *OPT, "-fno-sanitize=all", "-fno-stack-protector", f"-I{inc}", f"-I{NET / 'include'}", f"-I{NET}", "-nostdlib", "-static", "-Wl,-e,prime", "-o", str(W / "m4.elf"), str(W / "main.c"), str(src)], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-3000:])
E = (W / "m4.elf").read_bytes(); phoff, shoff = struct.unpack_from("<II", E, 28); phn = struct.unpack_from("<H", E, 44)[0]; shn = struct.unpack_from("<H", E, 48)[0]
uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB); uc.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15); segs = []
for i in range(phn):
    ty, off, va, _, fs, ms, *_ = struct.unpack_from("<8I", E, phoff + 32 * i)
    if ty == 1 and ms: segs.append((va, off, fs, ms))
lo = min(s[0] for s in segs) & ~0xFFF; hi = (max(s[0] + s[3] for s in segs) + 0xFFF) & ~0xFFF; uc.mem_map(lo, hi - lo, UC_PROT_ALL)
for va, off, fs, ms in segs: uc.mem_write(va, E[off:off + fs])
STACK = 0x70000000; uc.mem_map(STACK, 0x20000); RET = 0x60000000; uc.mem_map(RET, 0x1000); uc.mem_write(RET, b"\xfe\xe7")
sec = [struct.unpack_from("<10I", E, shoff + 40 * i) for i in range(shn)]; sym = {}
for s in sec:
    if s[1] == 2:
        st = sec[s[6]][4]
        for a in range(s[4], s[4] + s[5], 16): n, v, sz, info = struct.unpack_from("<IIIB", E, a)[:4]; e = E.index(b"\0", st + n); sym[E[st + n:e].decode()] = v
uc.reg_write(UC_ARM_REG_C1_C0_2, uc.reg_read(UC_ARM_REG_C1_C0_2) | (0xF << 20)); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS); cost = {}; mix = {}
LOAD = re.compile(r"^(ldr|str|vldr|vstr)")


def price(m, ops, prev):
    m = m.split(".")[0] if not m.startswith("v") else m; regs = ops.split("{")[1].split("}")[0] if "{" in ops else ""
    if regs:
        n = 0
        for q in regs.split(","):
            q = q.strip()
            if "-" in q: a, b = q.split("-"); n += int(b.strip()[1:]) - int(a[1:]) + 1
            else: n += 1
        return 1 + n * (2 if regs.strip().startswith("d") else 1) + (3 if "pc" in regs else 0)
    if m.startswith(("vfma", "vfms", "vmla", "vmls", "vfnm", "vnml")): return 3
    if m.startswith(("vdiv", "vsqrt")): return 14
    if m.startswith(("ldrd", "strd")): return 3
    if LOAD.match(m): return 1 if prev and LOAD.match(prev) else 2
    if m.startswith(("sdiv", "udiv")): return 8
    if m in ("b", "bl", "bx", "blx") or m.startswith(("b.", "bl.", "cbz", "cbnz")) or re.fullmatch(r"b(eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)", m): return 3
    return 1


def block(u, a, size, _):
    c = cost.get((a, size))
    if c is None:
        c = 0; prev = None
        for i in cs.disasm(bytes(u.mem_read(a, size)), a): c += price(i.mnemonic, i.op_str, prev); prev = i.mnemonic
        cost[a, size] = c
    tot[0] += c; mix[a] = mix.get(a, 0) + c


uc.hook_add(UC_HOOK_BLOCK, block); tot = [0]; out = {}
for f in ("prime", "score", "feature"):
    tot[0] = 0; mix.clear(); uc.reg_write(UC_ARM_REG_SP, STACK + 0x1FF00); uc.reg_write(UC_ARM_REG_LR, RET | 1); t = time.time(); uc.emu_start(sym[f] | 1, RET); out[f] = tot[0]; print(f"{f}: returned {uc.reg_read(UC_ARM_REG_R0)}, {tot[0] / 1e6:.2f} M cycles ({time.time() - t:.0f} s to emulate)", flush=True)
v = struct.unpack("<f", uc.mem_read(sym["o"], 4))[0]; net = out["score"] - out["feature"]; print(f"raw score {v:.3f}"); print("dsp smlad used:", b"" != b"" or any(i.mnemonic == "smlad" for a, s in cost for i in cs.disasm(bytes(uc.mem_read(a, s)), a)))
ram = sum(ms for va, off, fs, ms in segs if ms > fs)
FFT = 0.09e6          # 1024-point real FFT with window and power, CMSIS-DSP float on an M4F: about 90,000 cycles
for every in (16, 32):
    per_s = net * 31.25 / every + (out["feature"] + FFT) * 31.25; print(f"one score every {every * .032:.2f} s: {per_s / 1e6:.1f} M cycles a second: {per_s / 64e6:.0%} of an nRF52840 (64 MHz), {per_s / 128e6:.0%} of an nRF54L15 (128 MHz)")
