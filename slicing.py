from clang.cindex import Index, CursorKind, TokenKind

BLOCK_OWNERS = {
    CursorKind.FUNCTION_DECL,
    CursorKind.IF_STMT,
    CursorKind.FOR_STMT,
    CursorKind.WHILE_STMT,
    CursorKind.DO_STMT,
    CursorKind.SWITCH_STMT,
    # CursorKind.TRY_STMT,
    CursorKind.CXX_CATCH_STMT
}

CONTROL_STMTS = {
    CursorKind.IF_STMT,
    CursorKind.FOR_STMT,
    CursorKind.WHILE_STMT,
    CursorKind.DO_STMT,
    CursorKind.SWITCH_STMT,
}

def get_source_code(cursor):
    tu = cursor.translation_unit
    start = cursor.extent.start
    end = cursor.extent.end
    with open(tu.spelling, 'rb') as f:
        source = f.read()
    return source[start.offset:end.offset].decode('utf-8', errors='ignore')

def get_condition(cursor):
    for c in cursor.get_children():
        if c.kind == CursorKind.BINARY_OPERATOR \
           or c.kind == CursorKind.UNARY_OPERATOR \
           or c.kind == CursorKind.PAREN_EXPR \
           or c.kind == CursorKind.DECL_REF_EXPR \
           or c.kind == CursorKind.INTEGER_LITERAL:
            return get_source_code(c)
        elif c.kind != CursorKind.COMPOUND_STMT:
            # For debugging unhandled kinds
            print("  [-] Unhandled kind:", c.kind)
    return None

# Get variable list in condition
# def get_condition_variables(cursor):
#     variables = set()
#     for c in cursor.get_children():
#         if c.kind == CursorKind.BINARY_OPERATOR \
#            or c.kind == CursorKind.UNARY_OPERATOR \
#            or c.kind == CursorKind.PAREN_EXPR:
#             vars_in_child = extract_grouped_variables(c)
#             variables |= vars_in_child
#         elif c.kind == CursorKind.DECL_REF_EXPR:
#             variables.add(c.spelling)

#     return list(variables)

def make_block(kind, cursor, condition=None):
    tokens = [t.spelling for t in cursor.get_tokens()]
    # print(list(cursor.get_tokens()))
    return {
        "id": None,  # fill later if needed
        "kind": kind,  # if / for / while / scope / function
        "condition": condition,
        "span": {
            "start_line": cursor.extent.start.line,
            "end_line": cursor.extent.end.line,
        },
        "body": {
            "code": get_source_code(cursor),
            "tokens": tokens,
            "variables": [],
            "condition_vars": []
        },
        "children": []
    }

# For a cursor
def extract_grouped_variables(cursor):
    variables = set()
    
    for c in cursor.get_children():
        # Variable declaration
        if c.kind == CursorKind.VAR_DECL:
            # print("  [*] VAR_DECL:", c.spelling)
            variables.add(c.spelling)

        # Variable reference
        elif c.kind == CursorKind.DECL_REF_EXPR:
            # print("  [*] DECL_REF_EXPR:", c.spelling)
            # Exclude function names
            if c.referenced and c.referenced.kind != CursorKind.FUNCTION_DECL:
                # print("    [+] Variable used:", c.spelling)
                variables.add(c.spelling)

        # Struct / object member: obj.field → collect obj
        elif c.kind == CursorKind.MEMBER_REF_EXPR:
            base = next(c.get_children(), None)
            if base and base.spelling:
                variables.add(base.spelling)
            # continue

        # Recurse into expressions
        variables |= extract_grouped_variables(c)

    return variables

# For a code block
def extract_used_variables(cursor):
    """
    Extract variables USED directly in this cursor,
    skipping control / compound statements.
    Child variables are expected to be unioned separately.
    """
    # variables = set()
    variables = []

    for c in cursor.get_children():
        # 1. Skip nested blocks & control statements
        # if c.kind in CONTROL_STMTS or c.kind == CursorKind.COMPOUND_STMT:
        #     continue

        # 2. Skip error recovery nodes
        # if c.kind == CursorKind.RECOVERY_EXPR:
        #     continue

        # 3. Variable declaration
        # elif c.kind == CursorKind.VAR_DECL:
        #     var_used = extract_grouped_variables(c)
        #     var_used.add(c.spelling)
        #     vars.append(list(var_used))
        #     continue

        # https://libclang.readthedocs.io/en/latest/_modules/clang/cindex.html#CursorKind
        # 3. Variable reference (Expression Kinds)
        if (c.kind == CursorKind.DECL_REF_EXPR or
              c.kind == CursorKind.DECL_STMT or
              c.kind == CursorKind.UNEXPOSED_EXPR or
              c.kind == CursorKind.CALL_EXPR or
              c.kind == CursorKind.BINARY_OPERATOR or
              c.kind == CursorKind.COMPOUND_ASSIGNMENT_OPERATOR):
            var_used = extract_grouped_variables(c)
            if var_used != set():
                variables.append(list(var_used))        
            continue

        # 4. Struct / object member: obj.field → collect obj
        # elif c.kind == CursorKind.MEMBER_REF_EXPR:
        #     base = next(c.get_children(), None)
        #     if base and base.spelling:
        #         variables.add(base.spelling)
        #     continue

        # 5. Recurse into expressions
        # var = extract_used_variables(c)
        # if var:
        var_used = extract_used_variables(c)
        if var_used != []:
            variables.extend(list(var_used))

    return variables
 
def extract_blocks(tu_cursor):
    # blocks = []
    roots = []
    block_stack = []

    def visit(cursor, parent_kind=None, child_index=-1):
        nonlocal roots, block_stack

        # ================================
        # 1. FUNCTION LEVEL (LEVEL 0)
        # ================================
        if cursor.kind == CursorKind.FUNCTION_DECL and cursor.is_definition():
            func_block = make_block("function", cursor)
            roots.append(func_block)
            block_stack.append(func_block)

            for idx, c in enumerate(cursor.get_children()):
                visit(c, cursor.kind, idx)

            func_block = block_stack.pop()

            # Union used variables from children
            variables = []
            for idx, c in enumerate(cursor.get_children()):
                variables = extract_used_variables(c)
                
            for child in func_block["children"]:
                variables.append(child["body"]["variables"])
            # Create disjoint groups
            from utils import make_disjoint_groups
            variables = make_disjoint_groups(variables)
            # print(" Disjoint Vars:", variables)
            roots[-1]["body"]["variables"] = list(variables)
            return

        # ================================
        # 2. CONTROL BLOCK
        # ================================
        if cursor.kind in CONTROL_STMTS:
            block = make_block(
                kind=cursor.kind.name.lower(),
                cursor=cursor,
                condition=get_condition(cursor)
            )

            if block_stack:
                block_stack[-1]["children"].append(block)
            else:
                roots.append(block)

            block_stack.append(block)

            for idx, c in enumerate(cursor.get_children()):
                visit(c, cursor.kind, idx)

            scope_block = block_stack.pop()

            # Union used variables from children
            variables = extract_used_variables(cursor)
            variables = { v for group in variables for v in group if  v != ''}
            for child in scope_block["children"]:
                variables |= set(child["body"]["variables"])
            block_stack[-1]["children"][-1]["body"]["variables"] = list(variables)
            return

        # ================================
        # 3. EXPLICIT SCOPE BLOCK { ... }
        # ================================
        if cursor.kind == CursorKind.COMPOUND_STMT:
            # Function body
            if parent_kind == CursorKind.FUNCTION_DECL:
                for idx, c in enumerate(cursor.get_children()):
                    visit(c, cursor.kind, idx)
                return

            # Code blocks (branches, loops, blocks, etc.)
            else:                
                # Normal block
                if parent_kind == CursorKind.COMPOUND_STMT:
                    scope_block = make_block("block", cursor)

                    if block_stack:
                        block_stack[-1]["children"].append(scope_block)
                    else:
                        roots.append(scope_block)

                    block_stack.append(scope_block)

                    for idx, c in enumerate(cursor.get_children()):
                        visit(c, cursor.kind, idx)

                    scope_block = block_stack.pop()

                    # Union used variables from children
                    variables = extract_used_variables(cursor)
                    variables = { v for group in variables for v in group if  v != ''}
                    for child in scope_block["children"]:
                        variables |= set(child["body"]["variables"])
                    block_stack[-1]["children"][-1]["body"]["variables"] = list(variables)
                    return

                # Code block in control statement
                else:
                    is_control_body = parent_kind in CONTROL_STMTS and ((child_index == 1 and parent_kind != CursorKind.DO_STMT) or (child_index == 0 and parent_kind == CursorKind.DO_STMT))
                    if not is_control_body:
                        scope_block = make_block("block", cursor)

                        if block_stack:
                            block_stack[-1]["children"].append(scope_block)
                        else:
                            roots.append(scope_block)

                        block_stack.append(scope_block)

                        for idx, c in enumerate(cursor.get_children()):
                            visit(c, cursor.kind, idx)

                        scope_block = block_stack.pop()
                        # Union used variables from children
                        variables = extract_used_variables(cursor)
                        variables = { v for group in variables for v in group if  v != ''}
                        for child in scope_block["children"]:
                            variables |= set(child["body"]["variables"])
                        block_stack[-1]["children"][-1]["body"]["variables"] = list(variables)
                        return

        # ================================
        # DEFAULT TRAVERSAL
        # ================================
        for idx, c in enumerate(cursor.get_children()):
            visit(c, c.kind, idx)

    visit(tu_cursor)
    return roots

# Check 2 groups contain at least one common variable
def have_common_variable(group1, group2):
    set1 = set(group1)
    set2 = set(group2)
    return not set1.isdisjoint(set2)

# Slicing based group related variables
def slicing_function(cursor, max_depth=3):
    blocks = extract_blocks(cursor)

    # For grouping related variables
    grouped_vars = blocks[0]["body"]["variables"]
    print(" Disjoint variable groups:", grouped_vars)
    if grouped_vars:
        for idx, group in enumerate(grouped_vars):
            print(f"  Group {idx+1}: ", group)

    return blocks

index = Index.create()
tu = index.parse(
    "normalize.c",
    args=[
        "-I/usr/lib/llvm-18/include",
        "-D__attribute__(x)=",
    ]
)

blocks = extract_blocks(tu.cursor)

print("Extracted", len(blocks), "blocks.")

# for b in blocks:
#     print("===")
#     print("Kind:", b["kind"])
#     print("Span:", b["span"]["start_line"], "-", b["span"]["end_line"])
#     print("Code:", b["body"]["code"])
#     print("Children:", len(b["children"]))
#     for child in b["children"]:
#         print("  --- Child Kind:", child["kind"], "Lines:", child["span"]["start_line"], "-", child["span"]["end_line"])
#         print("  Code:", child["body"]["code"])
#         print(child["condition"])

import json
with open("codeblock.json", "w", encoding="utf-8") as f:
        json.dump(blocks, f, indent=4, ensure_ascii=False)

slicing_function(tu.cursor)