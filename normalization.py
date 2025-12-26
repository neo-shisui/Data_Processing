# Input: Preprocessed C/C++ source code
# Output: Normalized source code:
#   - Variables renamed to generic names along with their types (e.g var_int_1, var_int_2, var_float_1, etc.)
#   - Functions renamed to generic names along with their return types (e.g func_int_1, func_void_1, etc.)
#   - const strings replaced with value "const_string"

import os
import argparse
import clang.cindex as clang

var_map = {}
func_map = {}

var_counter = {}
func_counter = {}

def next_id(counter_dict, key):
    counter_dict[key] = counter_dict.get(key, 0) + 1
    return counter_dict[key]

def get_type_name(t):
    """
    - Get type name from clang Type object.
    - Replace spaces with underscores and '*' with 'ptr'.
    """
    s = t.spelling
    if not s:
        return "unknown"
    # Array case
    if t.kind == clang.TypeKind.CONSTANTARRAY:
        s = t.element_type.spelling + "_arr"
    # Pointer case
    if t.kind == clang.TypeKind.POINTER:
        s = s.replace(" ", "_").replace("*", "ptr")
    # print(" [+] Type:", s, "Kind:", t.kind)
    return s #.replace(" ", "_").replace("*", "ptr")

def analyze_type(t):
    """
    Extract:
    - base type
    - pointer depth
    - array dimensions
    - order of pointer/array encounters (outer → inner)
    """
    ptr_depth = 0
    arr_dim = 0
    order = []   # tracks sequence: ["arr", "ptr", "arr", ...]

    cur = t
    while True:
        if cur.kind == clang.TypeKind.POINTER:
            ptr_depth += 1
            order.append("ptr")
            cur = cur.get_pointee()

        elif cur.kind in (clang.TypeKind.CONSTANTARRAY, clang.TypeKind.INCOMPLETEARRAY):
            arr_dim += 1
            order.append("arr")
            cur = cur.element_type
        else:
            break

    # Get base type name (with spaces replaced by underscores)
    base = get_type_name(cur).replace(" ", "_")
    return base, ptr_depth, arr_dim, order

def rename_variable(cursor):
    """
    - Rename variables to generic names along with their types.
    - Format: var_<type>
    - E.g: var_int, var_float_ptr, etc.
    """
    base, ptr_depth, arr_dim, order = analyze_type(cursor.type)

    # Build combined type tag
    tag = base
    if ptr_depth > 0:
        tag += f"_ptr{ptr_depth}"
    if arr_dim > 0:
        tag += f"_arr{arr_dim}"

    idx = next_id(var_counter, tag)
    new_name = f"var_{tag}_{idx}"

    var_map[cursor.spelling] = new_name
    return new_name

def rename_function(cursor):
    """
    Rename functions to generic names along with their return types.
    Format: func_<return_type>_<idx>
    E.g: func_int_1, func_void_1, etc.
    """
    ret_type = get_type_name(cursor.result_type)
    idx = next_id(func_counter, ret_type)
    new_name = f"func_{ret_type}_{idx}"
    func_map[cursor.spelling] = new_name
    return new_name

def infer_return_type_from_context(call):
    parent = call.semantic_parent

    # foo() in:  Type var = foo();
    if parent.kind == CursorKind.VAR_DECL:
        return parent.type.spelling

    # foo() in assignment: lhs = foo();
    if parent.kind == CursorKind.BINARY_OPERATOR:
        children = list(parent.get_children())
        if len(children) == 2:
            lhs, rhs = children
            if rhs == call:  # foo() on RHS
                return lhs.type.spelling

    # foo() in: return foo();
    if parent.kind == CursorKind.RETURN_STMT:
        func = parent.semantic_parent
        if func and func.kind == CursorKind.FUNCTION_DECL:
            return func.result_type.spelling

    return None

def traverse(cursor):
    """
    Traverse AST nodes recursively to find variable and function declarations.
    """
    # Process variable declarations
    if cursor.kind == clang.CursorKind.VAR_DECL:
        rename_variable(cursor)

    # Process parameter declarations
    elif cursor.kind == clang.CursorKind.PARM_DECL:
        rename_variable(cursor)

    # Process function declarations
    elif cursor.kind == clang.CursorKind.FUNCTION_DECL:
        rename_function(cursor)

    # Process function calls
    elif cursor.kind == clang.CursorKind.CALL_EXPR:
        if cursor.spelling not in func_map:
            # Try to resolve the direct function declaration
            called = cursor.referenced
            return_type = None

            print(" [*] Processing CALL_EXPR:", cursor.spelling)
            print("    [+] Returned type:", cursor.type.spelling)
            rename_function(called)
            # ret_type = called.result_type   # CXType
            # print("Return type:", ret_type.spelling)
        # print(" CALL_EXPR:", cursor.spelling, cursor.result_type)
        # if cursor.spelling not in func_map:
        #     rename_function(cursor)

    else:
        # pass
        print(" [-] Unhandled cursor kind:", cursor.kind, "Spelling:", cursor.spelling)

    for child in cursor.get_children():
        traverse(child)

def apply_replacements(code):
    """
    Apply renaming replacements to the source code text
    """
    tokens = code.split()
    output = []

    for tok in tokens:
        print(tok)
        # Replace string literals:
        if tok.startswith('"') and tok.endswith('"'):
            output.append('"CONST_STRING"')
            continue

        # Replace functions
        if tok in func_map:
            output.append(func_map[tok])
            continue

        # Replace variables
        if tok in var_map:
            output.append(var_map[tok])
            continue

        print(tok, "-> unchanged")
        output.append(tok)
    return " ".join(output)

def apply_replacements_with_clang(tu, code, var_map, func_map):
    output = []
    last_end = 0

    for tok in tu.get_tokens(extent=tu.cursor.extent):
        start = tok.extent.start.offset
        end   = tok.extent.end.offset

        # keep exact spacing
        output.append(code[last_end:start])

        spelling = tok.spelling

        # Replace string literals
        if tok.kind.name == "LITERAL" and spelling.startswith('"'):
            output.append('"CONST_STRING"')

        # Replace functions
        elif spelling in func_map:
            output.append(func_map[spelling])

        # Replace variables
        elif spelling in var_map:
            output.append(var_map[spelling])

        else:
            output.append(spelling)

        last_end = end

    # append remaining text
    output.append(code[last_end:])
    return "".join(output)

def normalize_source_code(input_file, output_file):
    print("[*] Normalizing source code...")
    print("  [+] Input File:", input_file)

    # Load file content
    with open(input_file, "r", encoding="utf8") as f:
        code = f.read()

    # Load libclang
    clang.Config.set_library_file("/usr/lib/llvm-18/lib/libclang.so.1")

    index = clang.Index.create()
    tu = index.parse(
        input_file,
        args=[
            "-include", "Preprocess/pch.h",
            "-IPreprocess/include/linux",
            "-IPreprocess/include/x86_64-linux-gnu",
            # "-I/usr/lib/llvm-18/include",
            "-D__attribute__(x)=",
        ]
    )

    # Traverse AST → build rename mappings
    traverse(tu.cursor)

    # Apply replacements to code text
    normalized = apply_replacements_with_clang(tu, code, var_map, func_map)

    # Write output
    with open(output_file, "w", encoding="utf8") as f:
        f.write(normalized)

    print("  [+] Output is saved to:", output_file)
    print("  [+] Variables renamed:", var_map)
    print("  [+] Functions renamed:", func_map)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Normalize C/C++ source files.")
    parser.add_argument("input_file", type=str, help="Path to the input preprocessed C/C++ source file.")
    parser.add_argument("output_file", type=str, help="Path to the output normalized file.")
    args = parser.parse_args()

    normalize_source_code(args.input_file, args.output_file)
