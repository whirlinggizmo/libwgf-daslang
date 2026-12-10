"""The daslang binding: libwgf's C API as a daslang module, `require wgf`, written into binding/
from binding/libwgf-api.json, the API a libwgf describes (<WGF_HOME>/libwgf-api.json). Standard library
only: it doesn't use clang or any of libwgf's tools.

    tools/dasbinding.py                 regenerate binding/ from binding/libwgf-api.json
    tools/dasbinding.py --from <path>   copy in a libwgf's libwgf-api.json (<path> is the libwgf, a
                                        WGF_HOME, or the file) and its docs/ guides, then regenerate: how
                                        the binding moves to a new libwgf
    tools/dasbinding.py --check         binding/ is what binding/libwgf-api.json makes, or exit 1

A daslang host compiles binding/module_wgf.cpp into itself, beside libwgf's
library, and pulls it in with NEED_MODULE(Module_Wgf) (README.md). The
module declares:
  - each exported call, under its C name, bound with addExtern. Its types cross as the
    header spells them where daslang has the same type: numbers, bool, strings
    (`const char *`), pointers to numbers or handles (an array or an out-parameter: a
    script passes `addr(...)`, which is unsafe);
  - each kind of handle (wgf_actor_t, ...), wgf_handle_t, and wgf_color_t as uint, 0 for none;
  - each enum as int: its values as constants under their C names (WGF_KEY_SPACE), and
    a call that accepts or returns one through a small wrapper that casts; flags (an enum
    libwgf-api.json marks "flags") as uint constants, which calls accept as unsigned int;
  - wgf_vec2_t, wgf_vec3_t, wgf_vec4_t and wgf_quat_t, which calls accept and return by value, as
    float2, float3, float4 and float4, through a wrapper;
  - each of libwgf-api.json's constants that is a number, or a call over constants (the stock
    colors: WGF_COLOR_RED), as a constant; one that is a call alone (WGF_RNG_GLOBAL) is its call.
A call it can't express (a callback, an untyped pointer) is in SKIPPED, with why, and a call
that accepts or returns a type in SKIPPED_TYPES is left out with the type's reason. A type it
doesn't know stops it, named.

binding/wgf_aot.h defines the wrappers, inline, and includes the public headers: AOT
C++ that daslang generates from a script includes it (the module's aotRequire), and calls each
call by its C name or the wrapper's. module_wgf.cpp names every call, so an executable that
links it links all of libwgf; a standalone context, which doesn't register the module, requires only
wgf_aot.h, and so links only the calls the script makes. The module sets daslang's registryFreeAtRuntime when the
daslang it is built against has the flag: it doesn't bind any handled types, so a standalone
context doesn't require a module registry for it.
"""
import json
from pathlib import Path

import llms

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'binding'
API = OUT / 'libwgf-api.json'  # the libwgf the binding is made from
WIDTH = 120  # tools/check_lines.py: at most 120 columns

# Exported calls the module doesn't bind, and why.
SKIPPED = {
    'wgf_app_run': 'the host runs the loop: it calls wgf_app_run with C callbacks that call the script',
}

# Types the module doesn't bind, and why: a call that accepts or returns one is skipped, listed in the README.
SKIPPED_TYPES = {
    'wgf_mat4_t': ('a matrix by value: daslang\'s float4x4 is a handled type, and a standalone context '
                   'that reaches one registers the math module, which a release otherwise leaves out'),
}

# C spellings daslang accepts as they are (a new one stops the generator, named)
NUMBERS = {
    'void': 'void', 'bool': 'bool', '_Bool': 'bool', 'float': 'float', 'double': 'double',
    'int': 'int32_t', 'unsigned int': 'uint32_t', 'int32_t': 'int32_t', 'uint32_t': 'uint32_t',
    'int64_t': 'int64_t', 'uint64_t': 'uint64_t', 'int8_t': 'int8_t', 'uint8_t': 'uint8_t',
    'int16_t': 'int16_t', 'uint16_t': 'uint16_t', 'unsigned char': 'uint8_t', 'char': 'char',
}
# what a call returns or accepts by value that daslang holds as a vector: (daslang's C++ type, fields)
VECTORS = {
    'wgf_vec2_t': ('das::float2', 'xy'),
    'wgf_vec3_t': ('das::float3', 'xyz'),
    'wgf_vec4_t': ('das::float4', 'xyzw'),
    'wgf_quat_t': ('das::float4', 'xyzw'),
}
# names daslang reserves, which a parameter can't use
KEYWORDS = {
    'array', 'as', 'assume', 'bitfield', 'block', 'bool', 'break', 'capture', 'cast', 'class', 'const',
    'continue', 'def', 'delete', 'double', 'elif', 'else', 'enum', 'expect', 'explicit', 'false', 'finally',
    'float', 'for', 'function', 'generator', 'if', 'implicit', 'in', 'inscope', 'int', 'is', 'iterator',
    'label', 'lambda', 'let', 'module', 'new', 'null', 'operator', 'options', 'override', 'pass', 'private',
    'public', 'range', 'recover', 'reinterpret', 'require', 'return', 'sealed', 'shared', 'static',
    'string', 'struct', 'table', 'template', 'true', 'try', 'tuple', 'type', 'typedecl', 'typeinfo',
    'uint', 'unsafe', 'upcast', 'var', 'variant', 'void', 'while', 'with', 'yield',
}
WRAPPERS = 'wgf_das'  # the namespace of the wrappers (wgf_aot.h)


class DasError(Exception):
    pass


FORMAT = 3  # the libwgf-api.json format this reads (libwgf bumps it when the shape changes)


class Record:
    """An libwgf-api.json entry, its fields as attributes."""

    def __init__(self, **fields):
        self.__dict__.update(fields)


def load(path):
    """libwgf's libwgf-api.json as the model write() accepts: its exported calls. It lists a header's static
    inline functions too (marked), which a binding with the headers could declare; this one binds
    what libwgf.a exports."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('format') != FORMAT:
        raise DasError(f'{path}: libwgf-api.json format {data.get("format")}; this generator reads format {FORMAT}')
    functions = {}
    for fn in data['functions']:
        if not fn.get('exported', True) or fn.get('static', False):
            continue
        params = [Record(name=p['name'], type=p['type']) for p in fn['params']]
        functions[fn['name']] = Record(name=fn['name'], params=params, returns=fn['returns']['type'],
                                       header=fn['header'], variadic=fn['variadic'])
    return Record(
        path=Path(path), version=data['version'], digest=data['api_digest'],
        headers=[h['path'] for h in data['headers']],
        functions=functions,
        enums={e['name']: Record(values=[v['name'] for v in e['values']], flags=e.get('flags', False))
               for e in data['enums']},
        typedefs={t['name']: (t['type'], t['header']) for t in data['typedefs']},
        constants=[Record(name=c['name'], type=c['type'], header=c['header'], value=c.get('value'),
                          call=c.get('call'), args=c.get('args', [])) for c in data['constants']])


class Types:
    """How each C spelling crosses: as itself, or through a wrapper's cast."""

    def __init__(self, api):
        self.api = api
        self.uints = {'wgf_handle_t'}  # every typedef that ends at a 32-bit unsigned: handles, colors
        for name, (target, _) in api.typedefs.items():
            if target == 'wgf_handle_t' or target in ('uint32_t', 'unsigned int'):
                self.uints.add(name)

    def base(self, spelling):
        """(const, the type without const and stars, stars)"""
        text = spelling.strip()
        const = text.startswith('const ')
        if const:
            text = text[len('const '):]
        stars = text.count('*')
        return const, text.replace('*', '').strip(), stars

    def check(self, spelling, where):
        """A spelling the binding knows, or DasError naming it."""
        const, base, stars = self.base(spelling)
        if base in self.uints or base in NUMBERS or base in self.api.enums:
            if base == 'void' and stars:
                raise DasError(f'{where}: an untyped pointer (`{spelling}`): skip the call with a reason')
            return
        if base in VECTORS and not stars:
            return
        raise DasError(f"{where}: C type `{spelling}` doesn't have a daslang type")

    def is_enum(self, spelling):
        const, base, stars = self.base(spelling)
        return base in self.api.enums and not stars

    def is_vector(self, spelling):
        const, base, stars = self.base(spelling)
        return base in VECTORS and not stars

    def wrapped_param(self, spelling):
        """The wrapper's parameter type: int for an enum, daslang's vector for a vector, else the
        header's spelling."""
        if self.is_enum(spelling):
            return 'int32_t'
        if self.is_vector(spelling):
            return VECTORS[self.base(spelling)[1]][0]
        return spelling.strip()

    def wrapped_arg(self, spelling, name):
        """What the wrapper passes the C call for its parameter `name`."""
        if self.is_enum(spelling):
            return f'({spelling.strip()}){name}'
        if self.is_vector(spelling):
            base = self.base(spelling)[1]
            return f'{base}{{{", ".join(f"{name}.{c}" for c in VECTORS[base][1])}}}'
        return name

    def wrapped_return(self, spelling):
        if self.is_enum(spelling):
            return 'int32_t'
        if self.is_vector(spelling):
            return VECTORS[self.base(spelling)[1]][0]
        return spelling.strip()


def param_name(name):
    return name + '_' if name in KEYWORDS else name


def wrap(head, items, tail, indent):
    """`head` + items joined by ', ' + `tail`, one item a line past WIDTH columns."""
    line = indent + head + ', '.join(items) + tail
    if len(line) <= WIDTH or not items:
        return line + '\n'
    inner = indent + '    '
    return indent + head + '\n' + ',\n'.join(inner + item for item in items) + tail + '\n'


def needs_wrapper(fn, types):
    return (types.is_enum(fn.returns) or types.is_vector(fn.returns)
            or any(types.is_enum(p.type) or types.is_vector(p.type) for p in fn.params))


def wrapper_text(fn, types):
    """The wrapper, inline in wgf_aot.h. It has the C call's name, in its own namespace, so
    it calls the C one as `::name`."""
    params = [f'{types.wrapped_param(p.type)} {param_name(p.name)}' for p in fn.params]
    args = [types.wrapped_arg(p.type, param_name(p.name)) for p in fn.params]
    returns = types.wrapped_return(fn.returns)
    if types.is_vector(fn.returns):
        fields = VECTORS[types.base(fn.returns)[1]][1]
        body = (wrap(f'const {fn.returns.strip()} v = ::{fn.name}(', args, ');', '    ') +
                f'    return {returns}({", ".join("v." + c for c in fields)});\n')
    elif types.is_enum(fn.returns):
        body = wrap(f'return (int32_t)::{fn.name}(', args, ');', '    ')
    elif fn.returns.strip() == 'void':
        body = wrap(f'::{fn.name}(', args, ');', '    ')
    else:
        body = wrap(f'return ::{fn.name}(', args, ');', '    ')
    return wrap(f'inline {returns} {fn.name}(', params, ') {', '') + body + '}\n'


DAS_NUMBERS = {  # NUMBERS' C++ spelling as daslang writes it in a script
    'void': 'void', 'bool': 'bool', 'float': 'float', 'double': 'double', 'int32_t': 'int', 'uint32_t': 'uint',
    'int64_t': 'int64', 'uint64_t': 'uint64', 'int8_t': 'int8', 'uint8_t': 'uint8', 'int16_t': 'int16',
    'uint16_t': 'uint16', 'char': 'int8',
}
DAS_VECTORS = {'wgf_vec2_t': 'float2', 'wgf_vec3_t': 'float3', 'wgf_vec4_t': 'float4', 'wgf_quat_t': 'float4'}


def das_type(spelling, types):
    """A C spelling as a script sees it: `const char *` is string, a pointer `T?`, a handle or a color
    uint, an enum int, each named type after it in a comment (`uint /*wgf_actor_t*/`)."""
    const, base, stars = types.base(spelling)
    if base == 'char' and stars == 1:
        return 'string'
    if base in DAS_VECTORS and not stars:
        return DAS_VECTORS[base]
    if base in types.api.enums:
        das, note = 'int', base
    elif base in types.uints:
        das, note = 'uint', base if base not in ('uint32_t', 'unsigned int') else ''
    else:
        das, note = DAS_NUMBERS[NUMBERS[base]], ''
    das += (' const' if const else '') + '?' * stars
    return f'{das} /*{note}*/' if note else das


def das_signature(fn, types):
    """A bound call as daslang declares it: `def wgf_actor_create() : uint /*wgf_actor_t*/`."""
    params = '; '.join(f'{param_name(p.name)} : {das_type(p.type, types)}' for p in fn.params)
    returns = das_type(fn.returns, types)
    return f'def {fn.name}({params})' + ('' if returns == 'void' else f' : {returns}')


def side_effects(fn, types):
    """A call that writes through a pointer it is given changes what the script passed."""
    if any('*' in p.type and not p.type.strip().startswith('const ') for p in fn.params):
        return 'SideEffects::modifyArgumentAndExternal'
    return 'SideEffects::modifyExternal'


def constants(api, types):
    """(name, C++ type, C++ expression) for each constant: a number as its value; a call over
    constant arguments (WGF_COLOR_RED, wgf_color_get(WGF_COLOR_STOCK_RED)) as that call, made once
    when the module is created. A call without arguments reads state the library has only once
    it starts (WGF_RNG_GLOBAL, wgf_rng_get_global(): 0 before), so it isn't a constant: a script
    makes the call, which is bound."""
    for c in api.constants:
        types.check(c.type, c.name)
        kind = 'uint32_t' if types.base(c.type)[1] in types.uints else NUMBERS[c.type]
        if c.call is None:
            yield c.name, kind, str(c.value)
        elif c.args:
            yield c.name, kind, f'{c.call}({", ".join(c.args)})'


def call_constants(api):
    """The constants a script reaches by their call: {name: call}."""
    return {c.name: c.call for c in api.constants if c.call is not None and not c.args}


def write(api, mark):
    """{path: text} for binding/."""
    types = Types(api)
    calls = []
    skipped = dict(SKIPPED)
    for fn in api.functions.values():
        if fn.name in SKIPPED:
            continue
        named = [t for t in SKIPPED_TYPES
                 if types.base(fn.returns)[1] == t or any(types.base(p.type)[1] == t for p in fn.params)]
        if named:
            skipped[fn.name] = f'accepts or returns `{named[0]}`'
            continue
        if fn.variadic:
            raise DasError(f'{fn.name}: a variadic call: skip it with a reason')
        types.check(fn.returns, fn.name)
        for p in fn.params:
            types.check(p.type, f'{fn.name}({p.name})')
        calls.append(fn)
    missing = sorted(set(SKIPPED) - set(api.functions))
    if missing:
        raise DasError(f'SKIPPED names calls the headers don\'t export: {", ".join(missing)}')
    includes = ''.join(f'#include "{Path(h).name}"\n' for h in api.headers)

    aot = [f'// {mark}\n',
           '//\n',
           '// What daslang\'s AOT C++ requires to call the wgf module (tools/dasbinding.py says how it is\n',
           '// made): libwgf\'s headers, and the wrappers of the calls whose types daslang holds\n',
           '// otherwise (an enum as int, a vector given by value as float2/3/4), inline: an executable\n',
           '// links only the libwgf calls it makes.\n',
           '#pragma once\n\n',
           '#include "daScript/misc/platform.h"\n',
           '#include "daScript/simulate/simulate.h"\n\n',
           'extern "C" {\n', includes, '}\n\n',
           f'namespace {WRAPPERS} {{\n']
    aot.append('\n'.join(wrapper_text(fn, types) for fn in calls if needs_wrapper(fn, types)))
    aot.append(f'\n}} // namespace {WRAPPERS}\n')

    cpp = [f'// {mark}\n',
           '//\n',
           '// libwgf\'s C API as the daslang module `wgf` (tools/dasbinding.py says how each type\n',
           '// crosses). A host compiles this file and pulls it in with NEED_MODULE(Module_Wgf).\n\n',
           '#include "daScript/daScript.h"\n\n',
           '#include "wgf_aot.h"\n\n',
           'using namespace das;\n\n',
           'namespace {\n\n',
           '// registryFreeAtRuntime, where the daslang this is built against has it: the module doesn\'t\n',
           '// bind any handled types, so a standalone context doesn\'t require a module registry for it\n',
           'template <typename M>\n',
           'auto set_registry_free(M & m, int) -> decltype(m.registryFreeAtRuntime = true, void()) {\n',
           '    m.registryFreeAtRuntime = true;\n',
           '}\n',
           'template <typename M>\n',
           'void set_registry_free(M &, long) {}\n\n',
           '} // namespace\n\n',
           'class Module_Wgf : public Module {\n',
           'public:\n',
           '    ModuleAotType aotRequire(TextWriter & tw) const override {\n',
           '        tw << "#include \\"wgf_aot.h\\"\\n";\n',
           '        return ModuleAotType::cpp;\n',
           '    }\n\n',
           '    Module_Wgf() : Module("wgf") {\n',
           '        ModuleLibrary lib(this);\n',
           '        lib.addBuiltInModule();\n',
           '        set_registry_free(*this, 0);\n',
           '        constants();\n']
    by_header = {}
    for fn in calls:
        by_header.setdefault(fn.header, []).append(fn)
    parts = []
    for header in api.headers:
        if by_header.get(header):
            parts.append(Path(header).stem)
            cpp.append(f'        bind_{Path(header).stem}(lib);\n')
    cpp.append('    }\n\nprivate:\n')
    # constants: enum values, then libwgf-api.json's constants (numbers, calls over constants)
    cpp.append('    void constants() {\n')
    for name, enum in api.enums.items():
        # flags are uint, as the calls that accept or return them are (unsigned int), so they combine with |
        kind = 'uint32_t' if enum.flags else 'int32_t'
        cpp.append(f'        // {name}' + (': flags\n' if enum.flags else '\n'))
        for value in enum.values:
            cpp.append(f'        addConstant(*this, "{value}", {kind}({value}));\n')
    for name, kind, value in constants(api, types):
        cpp.append(f'        addConstant(*this, "{name}", {kind}({value}));\n')
    cpp.append('    }\n')
    for header in api.headers:
        fns = by_header.get(header)
        if not fns:
            continue
        cpp.append(f'\n    // {Path(header).name}\n')
        cpp.append(f'    void bind_{Path(header).stem}(ModuleLibrary & lib) {{\n')
        for fn in fns:
            wrapped = needs_wrapper(fn, types)
            cpp_name = f'{WRAPPERS}::{fn.name}' if wrapped else fn.name
            head = (f'        addExtern<DAS_BIND_FUN({cpp_name})>(*this, lib, "{fn.name}", '
                    f'{side_effects(fn, types)}, "{cpp_name}")')
            if len(head) > WIDTH:  # one argument a line
                head = (f'        addExtern<DAS_BIND_FUN({cpp_name})>(\n'
                        f'            *this, lib, "{fn.name}",\n'
                        f'            {side_effects(fn, types)},\n'
                        f'            "{cpp_name}")')
            if fn.params:
                names = [f'"{param_name(p.name)}"' for p in fn.params]
                cpp.append(head + '\n' + wrap('->args({', names, '});', '            '))
            else:
                cpp.append(head + ';\n')
        cpp.append('    }\n')
    cpp.append('};\n\nREGISTER_MODULE(Module_Wgf);\n')

    readme = [f'<!-- {mark} -->\n',
              '# libwgf for daslang\n\n',
              'libwgf\'s C API as a daslang module: a script writes `require wgf` and calls libwgf by its C names.\n',
              f'Written by `tools/dasbinding.py` from `libwgf-api.json`, libwgf {api.version} (API {api.digest});\n',
              'don\'t edit it. `../README.md` says how an app uses it.\n\n',
              '## A host of your own\n\n',
              'A daslang host compiles `module_wgf.cpp` into itself, with this folder and libwgf\'s\n',
              '`include/` (in `WGF_HOME`) on its include path, links libwgf, and pulls the module in before\n',
              '`Module::Initialize()`:\n\n',
              '```cpp\nNEED_ALL_DEFAULT_MODULES;\nNEED_MODULE(Module_Wgf);\nModule::Initialize();\n```\n\n',
              '## How the types cross\n\n',
              '- **Handles** (`wgf_actor_t`, ...), `wgf_handle_t` and `wgf_color_t`: `uint`, 0 for none.\n',
              '- **Enums:** `int`. Each value is a constant under its C name: `wgf_keyboard_is_pressed(WGF_KEY_SPACE)`.\n',
              '  Flags (an enum libwgf marks so) are `uint` constants, combined with `|`, as the calls accept them.\n',
              '- **`wgf_vec2_t`, `wgf_vec3_t`, `wgf_vec4_t`, `wgf_quat_t`** accepted or returned by value: `float2`,\n',
              '  `float3`, `float4`, and `float4` (x, y, z, w).\n',
              '- **Strings:** `string`. A string a call returns is libwgf\'s: copy it to keep it past the next call.\n',
              '- **Pointers** (arrays, out-parameters): `float?`, `int?`, `uint?`, `uint8?`; a script passes\n',
              '  `addr(...)`, which is unsafe.\n',
              '- **Constants:** each enum value, each numeric constant, and each stock color (`WGF_COLOR_RED`).\n',
              ''.join(f'  `{name}` is state the library has once it starts: a script calls `{call}()`.\n'
                      for name, call in call_constants(api).items()) + '\n',
              '## AOT and standalone contexts\n\n',
              '`wgf_aot.h` is what daslang\'s generated C++ includes to call the module (its `aotRequire`),\n',
              'with the wrappers inline. `module_wgf.cpp` names every call, so an executable that links it\n',
              'links all of libwgf; a standalone context requires only `wgf_aot.h`, and links only the calls it makes.\n',
              'The module doesn\'t bind any handled types; on a daslang with the `registryFreeAtRuntime` module\n',
              'flag it sets it, so a standalone context doesn\'t register any modules for it.\n\n',
              '## Not bound\n\n']
    readme += [f'- `{name}`: {why}.\n' for name, why in sorted(skipped.items())]
    readme += [f'\n`{t}`: {why}.\n' for t, why in sorted(SKIPPED_TYPES.items())
               if any(why_call == f'accepts or returns `{t}`' for why_call in skipped.values())]
    readme.append(f'\n{len(calls)} calls bound.\n')
    files = {
        OUT / 'module_wgf.cpp': ''.join(cpp),
        OUT / 'wgf_aot.h': ''.join(aot),
        OUT / 'README.md': ''.join(readme),
    }
    by_name = {fn.name: fn for fn in calls}
    files.update(llms.write(api.path, set(by_name), lambda f: das_signature(by_name[f['name']], types), mark))
    return files


def mark(api):
    return (f'Generated by tools/dasbinding.py from binding/libwgf-api.json (libwgf {api.version}, '
            f'API {api.digest}): edit the generator, not this.')


def main():
    import argparse
    import shutil
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--from', dest='source', metavar='PATH',
                    help='a libwgf (a WGF_HOME), or its libwgf-api.json, to copy in before regenerating')
    ap.add_argument('--check', action='store_true', help="check binding/ against binding/libwgf-api.json; don't write anything")
    args = ap.parse_args()
    try:
        if args.source:
            source = Path(args.source)
            if source.is_dir():
                source = source / 'libwgf-api.json'
            load(source)  # refuse a format this can't read before replacing anything
            if args.check:
                raise DasError('--from and --check: check binding/libwgf-api.json, or copy in a new one')
            shutil.copyfile(source, API)
            # libwgf's language-neutral guides, staged beside it, for the guides file (tools/llms.py)
            docs = source.parent / 'docs'
            for file, _, _ in llms.LIBWGF_GUIDES:
                if (docs / file).exists():
                    llms.LIBWGF_DOCS.mkdir(exist_ok=True)
                    shutil.copyfile(docs / file, llms.LIBWGF_DOCS / file)
        api = load(API)
        files = write(api, mark(api))
    except (DasError, OSError, KeyError, ValueError) as e:
        raise SystemExit(f'dasbinding.py: {e}')
    stale = [path for path, text in files.items() if not path.exists() or path.read_text(encoding='utf-8') != text]
    if args.check:
        for path in stale:
            print(f'dasbinding.py: {path.relative_to(ROOT)} is stale: run tools/dasbinding.py')
        print(f'dasbinding.py: {len(files) - len(stale)} of {len(files)} file(s) up to date '
              f'(libwgf {api.version}, API {api.digest})')
        return 1 if stale else 0
    for path in stale:
        path.write_text(files[path], encoding='utf-8', newline='')
    print(f'dasbinding.py: libwgf {api.version} (API {api.digest}): {len(stale)} file(s) written')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
