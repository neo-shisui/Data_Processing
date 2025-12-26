from clang.cindex import CursorKind


# =========================
# Knowledge base
# =========================

WINDOWS_MACROS = {
    "_WIN32", "_WIN64", "_MSC_VER"
}

LINUX_MACROS = {
    "__linux__", "__unix__", "_POSIX_VERSION"
}

WINDOWS_HEADERS = {
    "windows.h", "winsock2.h", "ws2tcpip.h", "winbase.h"
}

LINUX_HEADERS = {
    "unistd.h", "sys/socket.h", "netinet/in.h",
    "arpa/inet.h", "sys/types.h"
}

WINDOWS_APIS = {
    "CreateFileA", "CreateFileW",
    "CloseHandle", "GetLastError",
    "WSAStartup", "WSACleanup",
    "closesocket"
}

LINUX_APIS = {
    "fork", "execve", "read", "write",
    "close", "socket"
}

WINDOWS_TYPES = {
    "HANDLE", "DWORD", "LPVOID", "SOCKET"
}

LINUX_TYPES = {
    "socklen_t", "pid_t", "size_t"
}


# =========================
# Detection helpers
# =========================

# def detect_by_macros(tu, score):
#     """
#     Detect OS from preprocessor macros
#     """
#     for e in tu.get_preprocessing_entities():
#         if e.kind.name != "MACRO_DEFINITION":
#             continue
#         name = e.spelling
#         if name in WINDOWS_MACROS:
#             score["windows"] += 3
#         if name in LINUX_MACROS:
#             score["linux"] += 3


def detect_by_includes(tu, score):
    """
    Detect OS from #include headers
    """
    for c in tu.cursor.walk_preorder():
        if c.kind == CursorKind.INCLUSION_DIRECTIVE:
            h = c.spelling.lower()
            print("[OS-DETECTOR] Included header:", h)
            if h in WINDOWS_HEADERS:
                score["windows"] += 2
            if h in LINUX_HEADERS:
                score["linux"] += 2


def detect_by_calls(cursor, score):
    """
    Detect OS from function calls
    (usable for function-only fragments)
    """
    for c in cursor.walk_preorder():
        if c.kind == CursorKind.CALL_EXPR:
            name = c.spelling
            if name in WINDOWS_APIS:
                score["windows"] += 2
            if name in LINUX_APIS:
                score["linux"] += 2


def detect_by_types(cursor, score):
    """
    Detect OS from type usage
    """
    for c in cursor.walk_preorder():
        if c.type.spelling:
            t = c.type.spelling
            if t in WINDOWS_TYPES:
                score["windows"] += 1
            if t in LINUX_TYPES:
                score["linux"] += 1


# =========================
# Main API
# =========================

def detect_os(tu, target_cursor=None, debug=False):
    """
    Parameters
    ----------
    tu : TranslationUnit
    target_cursor : Cursor (optional)
        If provided, analyze only this subtree (e.g., function)
    debug : bool

    Returns
    -------
    result : dict
        {
          "os": "WINDOWS | LINUX | CROSS | UNKNOWN",
          "score": {"windows": int, "linux": int}
        }
    """

    score = {
        "windows": 0,
        "linux": 0
    }

    # Whole-file evidence
    # detect_by_macros(tu, score)
    detect_by_includes(tu, score)

    # Function / fragment evidence
    root = target_cursor if target_cursor else tu.cursor
    detect_by_calls(root, score)
    detect_by_types(root, score)

    # Decision
    if score["windows"] > 0 and score["linux"] == 0:
        os_type = "WINDOWS"
    elif score["linux"] > 0 and score["windows"] == 0:
        os_type = "LINUX"
    elif score["linux"] > 0 and score["windows"] > 0:
        os_type = "CROSS_PLATFORM"
    else:
        os_type = "UNKNOWN"

    if debug:
        print("[OS-DETECTOR]", score, "=>", os_type)

    return {
        "os": os_type,
        "score": score
    }

if __name__ == "__main__":
    import os
    import argparse
    import clang.cindex as clang

    parser = argparse.ArgumentParser(description="Detect target OS of C/C++ source code.")
    parser.add_argument("input_file", type=str, help="Path to the input C/C++ source file.")
    args = parser.parse_args()

    index = clang.Index.create()
    tu = index.parse(
        args.input_file,
        args=[]
    )

    result = detect_os(tu, debug=True)
    print("Detected OS:", result["os"])