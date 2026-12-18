"""zcc.py -- C for the Zeta: a subset of C compiled into a forge Program, beside the code the generators write.

The player, 2026-12-18: "or even have it in C, so it works towards implementing Zeta games in C". The machine is a
stack machine with a return stack and one memory, so C's expressions are its instructions almost word for word; what C
asks that it has not is a frame for locals, and a game of this machine has never had one -- every routine keeps its own
cells. So zcc does the same: a function's parameters and locals are cells of its own (no recursion; the call graph is
checked), its arguments come on the data stack, its value goes back on it.

    mod = zcc.Module(source, prefix="city", externs={"KEYS": 11708}, defines={"PX0": 30}, alloc=cart.var)
    mod.emit(p)              # every function's body, where the program does not run into it (after a halt, say)
    mod.call(p, "f", 3, 4)   # push the arguments (ints, or a callable(p) that pushes one) and call f

THE LANGUAGE. int (32 bits, two's complement, wrapping) is the only type; arrays of int; no pointers but the
intrinsics. Globals are cells the alloc gives (an initialised global is written by the module's own init function,
`{prefix}__init`, which the host calls once). `extern int NAME;` / `extern int NAME[];` name a cell or a table the host
already has (externs). Statements: blocks, declarations, if / else, while, do / while, for, break, continue, return,
switch-free. Operators: + - * & | ^ ~ ! unary -, comparisons, && || (short), ?:, = and op=, ++ / --; << and >> by a
constant (the machine shifts by an immediate); / and % by a constant power of two (C's truncation, exactly).
Intrinsics: __ldf(a) __stf(a, v) (the far memory, build 126), __peek(a) __poke(a, v) (data memory by address),
__abs(x), __min(x, K) __max(x, K) (K a constant), __mulq(a, b) (Q16.16), __object(mesh, x, y, z, angles, flags)
(the host's object list: needs `objects=(n_cell, ...)` -- see Module).
"""
from __future__ import annotations

import os
import subprocess
from pycparser import c_ast, c_parser

_MASK = 0xFFFFFFFF


class ZccError(SystemExit):
    pass


def _s32(v: int) -> int:
    v &= _MASK
    return v - (1 << 32) if v >> 31 else v


def preprocess(src: str, defines: dict) -> str:
    """#define and #include by the C preprocessor (cpp -P), the host's defines first"""
    head = "".join(f"#define {k} ({int(v)})\n" for k, v in defines.items())
    r = subprocess.run(["cpp", "-P", "-undef", "-nostdinc", "-"], input=head + src, capture_output=True, text=True)
    if r.returncode:
        raise ZccError(f"zcc: cpp: {r.stderr}")
    return r.stdout


class _Fn:
    def __init__(self, name, node):
        self.name, self.node = name, node
        self.params = [p.name for p in (node.decl.type.args.params if node.decl.type.args else [])
                       if not (isinstance(p, c_ast.Typename))]
        self.void = isinstance(node.decl.type.type, c_ast.TypeDecl) and \
            getattr(node.decl.type.type.type, "names", ["int"]) == ["void"]
        self.cells = {}
        self.label = None


class Module:
    """A C source compiled for one program. alloc(name, n) -> address gives the cells; objects=(n_cell, emit) lets
    __object reach the host's list: emit(p, n_cell, [six callables]) writes one entry (the forge's Program.object)."""

    def __init__(self, src, *, prefix, externs=None, defines=None, alloc=None, objects=None):
        self.prefix, self.externs = prefix, dict(externs or {})
        self.alloc = alloc
        self.objects = objects
        text = preprocess(src, defines or {})
        try:
            self.ast = c_parser.CParser().parse(text, filename=f"<{prefix}>")
        except Exception as e:                                       # (pycparser's own message: line and column)
            raise ZccError(f"zcc: {e}")
        self.globals, self.arrays, self.inits, self.fns = {}, {}, [], {}
        for ext in self.ast.ext:
            if isinstance(ext, c_ast.FuncDef):
                self.fns[ext.decl.name] = _Fn(ext.decl.name, ext)
            elif isinstance(ext, c_ast.Decl):
                self._global(ext)
            else:
                raise ZccError(f"zcc: {type(ext).__name__} at the top level")
        self._check_calls()
        self.words_emitted = 0

    # ---- cells ----------------------------------------------------------------------------------------------------
    def _cell(self, name, n=1):
        if self.alloc is None:
            raise ZccError("zcc: no alloc for cells")
        return int(self.alloc(f"{self.prefix}_{name}", n))

    def _global(self, d):
        if isinstance(d.type, c_ast.FuncDecl):
            return                                                    # (a prototype)
        extern = "extern" in (d.storage or [])
        if isinstance(d.type, c_ast.ArrayDecl):
            if extern:
                if d.name not in self.externs:
                    raise ZccError(f"zcc: extern {d.name}[] is not the host's")
                self.arrays[d.name] = self.externs[d.name]
                return
            n = self._const(d.type.dim) if d.type.dim is not None else len(d.init.exprs)
            a = self._cell(d.name, n)
            self.arrays[d.name] = a
            if d.init is not None:
                vals = [self._const(e) for e in d.init.exprs]
                self.inits += [(a + i, v) for i, v in enumerate(vals)]
            return
        if extern:
            if d.name not in self.externs:
                raise ZccError(f"zcc: extern {d.name} is not the host's")
            self.globals[d.name] = self.externs[d.name]
            return
        a = self._cell(d.name)
        self.globals[d.name] = a
        if d.init is not None:
            self.inits.append((a, self._const(d.init)))

    def _const(self, e):
        """a constant expression's value, or ZccError"""
        if isinstance(e, c_ast.Constant):
            v = e.value.rstrip("uUlL")
            if e.type == "char":
                return ord(v.strip("'"))
            return int(v, 0) if not (v.startswith("0") and len(v) > 1 and v[1] not in "xXbB") else int(v, 8)
        if isinstance(e, c_ast.UnaryOp) and e.op in ("-", "~", "+", "!"):
            v = self._const(e.expr)
            return {"-": -v, "~": ~v, "+": v, "!": int(not v)}[e.op]
        if isinstance(e, c_ast.BinaryOp):
            a, b = self._const(e.left), self._const(e.right)
            ops = {"+": a + b, "-": a - b, "*": a * b, "&": a & b, "|": a | b, "^": a ^ b,
                   "<<": a << b if b >= 0 else 0, ">>": a >> b if b >= 0 else 0,
                   "/": int(a / b) if b else 0, "%": a - int(a / b) * b if b else 0,
                   "<": int(a < b), ">": int(a > b), "<=": int(a <= b), ">=": int(a >= b), "==": int(a == b),
                   "!=": int(a != b), "&&": int(bool(a and b)), "||": int(bool(a or b))}
            if e.op not in ops or (e.op in "/%" and not b):
                raise ZccError(f"zcc: {e.op} in a constant")
            return _s32(ops[e.op])
        if isinstance(e, c_ast.TernaryOp):
            return self._const(e.iftrue) if self._const(e.cond) else self._const(e.iffalse)
        if isinstance(e, c_ast.Cast):
            return self._const(e.expr)
        raise ZccError(f"zcc: not a constant: {type(e).__name__} at {e.coord}")

    def _is_const(self, e):
        try:
            self._const(e)
            return True
        except ZccError:
            return False

    # ---- the call graph: no function may reach itself (its cells are its own, once) --------------------------------
    def _check_calls(self):
        calls = {n: set() for n in self.fns}

        class V(c_ast.NodeVisitor):
            def __init__(s, n):
                s.n = n

            def visit_FuncCall(s, node):
                if isinstance(node.name, c_ast.ID) and node.name.name in self.fns:
                    calls[s.n].add(node.name.name)
                s.generic_visit(node)
        for n, f in self.fns.items():
            V(n).visit(f.node.body)
        for n in calls:
            seen, stack = set(), list(calls[n])
            while stack:
                m = stack.pop()
                if m == n:
                    raise ZccError(f"zcc: {n} reaches itself -- a function's cells are its own, once")
                if m not in seen:
                    seen.add(m)
                    stack += calls[m]

    # ---- emitting ---------------------------------------------------------------------------------------------------
    def label(self, fn):
        f = self.fns[fn]
        if f.label is None:
            f.label = f"{self.prefix}__{fn}"
        return f.label

    def call(self, p, fn, *args):
        """push the arguments (an int, or a callable(p) that pushes one) and call fn; its value is left on the stack
        unless it is void"""
        f = self.fns[fn]
        if len(args) != len(f.params):
            raise ZccError(f"zcc: {fn} takes {len(f.params)} arguments")
        for a in args:
            a(p) if callable(a) else p.push32(int(a))
        p.emit(f"call {self.label(fn)}")

    def init(self, p):
        """the initialised globals' values, written (the host runs this once, before any function reads them)"""
        for a, v in self.inits:
            p.push32(v).store(a)

    def emit(self, p):
        """every function's body into p, each from its label to its ret -- where the program does not run into them"""
        n0 = len(p._out)
        for f in self.fns.values():
            self._function(p, f)
        self.words_emitted = sum(1 for ln in p._out[n0:] if not ln.endswith(":"))

    def _function(self, p, f):
        self.p, self.f = p, f
        self.loops = []
        p.mark(self.label(f.name))
        for prm in f.params:
            f.cells[prm] = self._cell(f"{f.name}_{prm}")
        for prm in reversed(f.params):                               # (the last argument is on top)
            p.store(f.cells[prm])
        self._stmt(f.node.body)
        if f.void:
            p.emit("ret")
        else:
            p.push(0).emit("ret")                                      # (falling off an int function: 0)

    def _lab(self, s):
        return self.p.label(f"{self.prefix}_{self.f.name}_{s}")

    # ---- statements ---------------------------------------------------------------------------------------------------
    def _stmt(self, s):
        p = self.p
        if s is None:
            return
        if isinstance(s, c_ast.Compound):
            for it in s.block_items or []:
                self._stmt(it)
        elif isinstance(s, c_ast.Decl):
            if isinstance(s.type, c_ast.ArrayDecl):
                raise ZccError(f"zcc: a local array ({s.name}) -- make it global")
            key = s.name
            if key not in self.f.cells:
                self.f.cells[key] = self._cell(f"{self.f.name}_{key}")
            if s.init is not None:
                self._expr(s.init)
                p.store(self.f.cells[key])
        elif isinstance(s, c_ast.DeclList):
            for d in s.decls:
                self._stmt(d)
        elif isinstance(s, c_ast.If):
            el, end = self._lab("else"), self._lab("fi")
            self._cond(s.cond, el)
            self._stmt(s.iftrue)
            if s.iffalse is not None:
                p.emit(f"jmp {end}")
                p.mark(el)
                self._stmt(s.iffalse)
                p.mark(end)
            else:
                p.mark(el)
        elif isinstance(s, c_ast.While):
            top, end = self._lab("wh"), self._lab("we")
            p.mark(top)
            self._cond(s.cond, end)
            self.loops.append((top, end))
            self._stmt(s.stmt)
            self.loops.pop()
            p.emit(f"jmp {top}")
            p.mark(end)
        elif isinstance(s, c_ast.DoWhile):
            top, nxt, end = self._lab("do"), self._lab("dn"), self._lab("de")
            p.mark(top)
            self.loops.append((nxt, end))
            self._stmt(s.stmt)
            self.loops.pop()
            p.mark(nxt)
            self._cond(s.cond, end)
            p.emit(f"jmp {top}")
            p.mark(end)
        elif isinstance(s, c_ast.For):
            top, nxt, end = self._lab("for"), self._lab("fn"), self._lab("fe")
            self._stmt(s.init) if isinstance(s.init, (c_ast.DeclList, c_ast.Decl)) else self._effect(s.init)
            p.mark(top)
            if s.cond is not None:
                self._cond(s.cond, end)
            self.loops.append((nxt, end))
            self._stmt(s.stmt)
            self.loops.pop()
            p.mark(nxt)
            self._effect(s.next)
            p.emit(f"jmp {top}")
            p.mark(end)
        elif isinstance(s, c_ast.Break):
            p.emit(f"jmp {self.loops[-1][1]}")
        elif isinstance(s, c_ast.Continue):
            p.emit(f"jmp {self.loops[-1][0]}")
        elif isinstance(s, c_ast.Return):
            if s.expr is not None:
                self._expr(s.expr)
            p.emit("ret")
        elif isinstance(s, c_ast.EmptyStatement):
            pass
        else:
            self._effect(s)

    def _effect(self, e):
        """an expression for what it does: nothing left on the stack"""
        if e is None:
            return
        if isinstance(e, c_ast.ExprList):
            for x in e.exprs:
                self._effect(x)
            return
        if isinstance(e, c_ast.Assignment):
            return self._assign(e, keep=False)
        if isinstance(e, c_ast.UnaryOp) and e.op in ("p++", "p--", "++", "--"):
            return self._incdec(e, keep=False)
        if isinstance(e, c_ast.FuncCall) and self._void_call(e):
            return self._expr(e)
        self._expr(e)
        self.p.emit("drop")

    def _void_call(self, e):
        n = e.name.name if isinstance(e.name, c_ast.ID) else None
        return n in ("__stf", "__poke", "__object") or (n in self.fns and self.fns[n].void)

    def _cond(self, e, false_lab):
        """to false_lab if e is 0"""
        self._expr(e)
        self.p.emit(f"jz {false_lab}")

    # ---- lvalues -----------------------------------------------------------------------------------------------------
    def _where(self, e):
        """(fixed address or None, callable that pushes the address) of an lvalue"""
        if isinstance(e, c_ast.ID):
            return self._addr_of(e.name), None
        if isinstance(e, c_ast.ArrayRef):
            base = self._array(e.name)
            if self._is_const(e.subscript):
                return base + self._const(e.subscript), None
            return None, lambda: (self._expr(e.subscript), self.p.push32(base), self.p.emit("add"))
        raise ZccError(f"zcc: not an lvalue: {type(e).__name__} at {e.coord}")

    def _addr_of(self, name):
        if name in self.f.cells:
            return self.f.cells[name]
        if name in self.globals:
            return self.globals[name]
        raise ZccError(f"zcc: {name}? (in {self.f.name})")

    def _array(self, e):
        if not isinstance(e, c_ast.ID) or e.name not in self.arrays:
            raise ZccError(f"zcc: {getattr(e, 'name', e)} is not an array")
        return self.arrays[e.name]

    def _store(self, fixed, adr):
        if fixed is not None:
            self.p.store(fixed)
        else:
            adr()
            self.p.emit("storei")

    def _fetch(self, fixed, adr):
        if fixed is not None:
            self.p.load(fixed)
        else:
            adr()
            self.p.emit("loadi")

    def _assign(self, e, keep):
        fixed, adr = self._where(e.lvalue)
        if e.op == "=":
            self._expr(e.rvalue)
        else:
            self._fetch(fixed, adr)
            self._binop(e.op[:-1], None, e.rvalue)
        if keep:
            self.p.emit("dup")
        self._store(fixed, adr)

    def _incdec(self, e, keep):
        fixed, adr = self._where(e.expr)
        d = 1 if "+" in e.op else -1
        self._fetch(fixed, adr)
        if keep and e.op.startswith("p"):                            # (x++: the old value is the value)
            self.p.emit("dup")
        self.p.push(d).emit("add")
        if keep and not e.op.startswith("p"):
            self.p.emit("dup")
        self._store(fixed, adr)

    # ---- expressions: each pushes one value ---------------------------------------------------------------------------
    def _expr(self, e):
        p = self.p
        if self._is_const(e) and not isinstance(e, c_ast.ID):
            p.push32(_s32(self._const(e)))
        elif isinstance(e, c_ast.ID):
            if e.name in self.arrays:
                p.push32(self.arrays[e.name])                         # (an array's name: its address)
            else:
                p.load(self._addr_of(e.name))
        elif isinstance(e, c_ast.ArrayRef):
            fixed, adr = self._where(e)
            self._fetch(fixed, adr)
        elif isinstance(e, c_ast.Assignment):
            self._assign(e, keep=True)
        elif isinstance(e, c_ast.UnaryOp):
            if e.op in ("p++", "p--", "++", "--"):
                return self._incdec(e, keep=True)
            self._expr(e.expr)
            if e.op == "-":
                p.emit("neg")
            elif e.op == "~":
                p.push(-1).emit("xor")
            elif e.op == "!":
                p.push(0).emit("eq")
            elif e.op != "+":
                raise ZccError(f"zcc: unary {e.op} at {e.coord}")
        elif isinstance(e, c_ast.BinaryOp):
            if e.op in ("&&", "||"):
                f_, end = self._lab("sc"), self._lab("se")
                self._expr(e.left)
                if e.op == "&&":
                    p.emit(f"jz {f_}")
                    self._expr(e.right)
                    p.emit(f"jz {f_}").push(1).emit(f"jmp {end}")
                    p.mark(f_)
                    p.push(0)
                else:
                    t_ = self._lab("st")
                    p.emit(f"jz {f_}").push(1).emit(f"jmp {end}")
                    p.mark(f_)
                    self._expr(e.right)
                    p.push(0).emit("eq", "push 1", "xor")
                p.mark(end)
                return
            self._expr(e.left)
            self._binop(e.op, None, e.right)
        elif isinstance(e, c_ast.TernaryOp):
            el, end = self._lab("te"), self._lab("tf")
            self._cond(e.cond, el)
            self._expr(e.iftrue)
            p.emit(f"jmp {end}")
            p.mark(el)
            self._expr(e.iffalse)
            p.mark(end)
        elif isinstance(e, c_ast.Cast):
            self._expr(e.expr)
        elif isinstance(e, c_ast.FuncCall):
            self._call(e)
        else:
            raise ZccError(f"zcc: {type(e).__name__} at {e.coord}")

    def _binop(self, op, _unused, right):
        """the left is on the stack; right is an expression"""
        p = self.p
        if op in ("<<", ">>"):
            if not self._is_const(right):
                raise ZccError(f"zcc: {op} by a variable -- the machine shifts by a constant ({right.coord})")
            k = self._const(right)
            if not 0 <= k < 32:
                raise ZccError(f"zcc: a shift of {k}")
            if k:
                p.emit(f"{'shl' if op == '<<' else 'shr'} {k}")
            return
        if op in ("/", "%"):
            if not self._is_const(right) or self._const(right) <= 0 or self._const(right) & (self._const(right) - 1):
                raise ZccError(f"zcc: {op} by other than a constant power of two ({right.coord})")
            k = self._const(right).bit_length() - 1
            if op == "/":                                             # (C truncates toward zero: a negative is biased)
                if k:
                    p.emit("dup", "shr 31").push32((1 << k) - 1).emit("and", "add", f"shr {k}")
            else:                                                     # (x - (x / 2^k) * 2^k)
                p.emit("dup")
                if k:
                    p.emit("dup", "shr 31").push32((1 << k) - 1).emit("and", "add", f"shr {k}", f"shl {k}")
                p.emit("sub")
            return
        self._expr(right)
        simple = {"+": "add", "-": "sub", "*": "mul", "&": "and", "|": "or", "^": "xor", "<": "lt", "==": "eq"}
        if op in simple:
            p.emit(simple[op])
        elif op == ">":
            p.emit("swap", "lt")
        elif op == "<=":
            p.emit("swap", "lt", "push 1", "xor")
        elif op == ">=":
            p.emit("lt", "push 1", "xor")
        elif op == "!=":
            p.emit("eq", "push 1", "xor")
        else:
            raise ZccError(f"zcc: {op}")

    def _call(self, e):
        p = self.p
        n = e.name.name
        args = e.args.exprs if e.args else []
        if n == "__ldf":
            self._expr(args[0])
            p.emit("ldf")
        elif n == "__stf":                                            # (__stf(a, v): the value first, then the address)
            self._expr(args[1])
            self._expr(args[0])
            p.emit("stf")
        elif n == "__peek":
            self._expr(args[0])
            p.emit("loadi")
        elif n == "__poke":
            self._expr(args[1])
            self._expr(args[0])
            p.emit("storei")
        elif n == "__abs":
            self._expr(args[0])
            p.emit("abs")
        elif n in ("__min", "__max"):
            self._expr(args[0])
            p.emit(f"{'mini' if n == '__min' else 'maxi'} {self._const(args[1])}")
        elif n == "__mulq":
            self._expr(args[0])
            self._expr(args[1])
            p.emit("mulq")
        elif n == "__object":
            if self.objects is None:
                raise ZccError("zcc: __object without the host's list")
            n_cell, emit = self.objects
            emit(p, n_cell, [(lambda g_, a_=a: self._expr(a_)) for a in args])
        elif n in self.fns:
            f = self.fns[n]
            if len(args) != len(f.params):
                raise ZccError(f"zcc: {n} takes {len(f.params)} arguments ({e.coord})")
            for a in args:
                self._expr(a)
            p.emit(f"call {self.label(n)}")
        else:
            raise ZccError(f"zcc: {n}? ({e.coord})")
