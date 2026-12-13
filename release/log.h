/* Local log per game launch. No remote reporting, Steam session or user IDs. */
#pragma once
#include <wchar.h>

static int open_session_log(void) {
    WCHAR dir[1024],path[1280];
    DWORD count=GetEnvironmentVariableW(L"LOCALAPPDATA",dir,960);
    if(!count || count>=960) return 0;
    wcscat(dir,L"\\GhostStageShuffle");
    if(!CreateDirectoryW(dir,NULL) && GetLastError()!=ERROR_ALREADY_EXISTS) return 0;
    wcscat(dir,L"\\Logs");
    if(!CreateDirectoryW(dir,NULL) && GetLastError()!=ERROR_ALREADY_EXISTS) return 0;
    SYSTEMTIME s;
    GetLocalTime(&s);
    for(unsigned i=0;i<100;i++) {
        int n=swprintf(path,1280,L"%ls\\%04u%02u%02u-%02u%02u%02u-%03u-%02u.jsonl",dir,
            s.wYear,s.wMonth,s.wDay,s.wHour,s.wMinute,s.wSecond,s.wMilliseconds,i);
        if(n<=0 || n>=1280) return 0;
        logFile=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
        if(logFile!=INVALID_HANDLE_VALUE) return 1;
        if(GetLastError()!=ERROR_FILE_EXISTS) break;
    }
    return 0;
}

static void event(const char *what,int current,int pending) {
    if(logFile==INVALID_HANDLE_VALUE)return;
    SYSTEMTIME t;
    GetSystemTime(&t);
    char row[384];
    DWORD written;
    int size=snprintf(row,sizeof row,
        "{\"utc\":\"%04u-%02u-%02uT%02u:%02u:%02u.%03uZ\",\"version\":\"" SG_VERSION "\","
        "\"target_build\":\"" SG_BUILD "\",\"event\":\"%s\",\"current\":%d,\"pending\":%d}\n",
        t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,t.wMilliseconds,what,current,pending);
    if(size>0 && size<(int)sizeof row) WriteFile(logFile,row,size,&written,NULL);
}
