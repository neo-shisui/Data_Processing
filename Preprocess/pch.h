#if !defined(PCH_H)
#define PCH_H

/* =========================
 *  Platform detection
 * ========================= */
#if defined(_WIN32) || defined(_WIN64)
    #define OS_WINDOWS
#else
    #define OS_LINUX
#endif

/* =========================
 *  Common C headers
 * ========================= */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#include <stdint.h>

/* =========================
 *  Linux / POSIX
 * ========================= */
#ifdef OS_LINUX

    /* POSIX types */
    #include <sys/types.h>

    /* Socket */
    #include <sys/socket.h>
    #include <netinet/in.h>
    #include <arpa/inet.h>

    /* Unix APIs */
    #include <unistd.h>
    #include <errno.h>

#endif /* OS_LINUX */


/* =========================
 *  Windows
 * ========================= */
#ifdef OS_WINDOWS

    /* Reduce Windows header pollution */
    #ifndef WIN32_LEAN_AND_MEAN
    #define WIN32_LEAN_AND_MEAN
    #endif

    #ifndef NOMINMAX
    #define NOMINMAX
    #endif

    #include <windows.h>

    /* Winsock */
    #include <winsock2.h>
    #include <ws2tcpip.h>

    /* Compatibility typedefs */
    typedef int socklen_t;

    /* Map POSIX names to Winsock */
    #define close closesocket

#endif /* OS_WINDOWS */


/* =========================
 *  Fallback macros (for parsing only)
 * ========================= */
#ifndef SOCK_STREAM
    #define SOCK_STREAM 1
#endif

#ifndef SOCK_DGRAM
    #define SOCK_DGRAM 2
#endif

#ifndef IPPROTO_TCP
    #define IPPROTO_TCP 6
#endif

#ifndef IPPROTO_UDP
    #define IPPROTO_UDP 17
#endif

#endif /* PCH_H */